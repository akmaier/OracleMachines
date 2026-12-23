"""N23-02: the 18 model references with a certificate verifier label, split into the original call's own check and
the later model replay, in a separate audit.
Per reference (I22-05 refs with a model.json role whose verifier label names no verify_model):
  label      where the label comes from: E21-06's VERIFIER table (per run, not per witness kind), read at this pin;
  original   the producer row in the run's own log (D17-02 runs.jsonl, S19-02 runs.jsonl), matched by id and arm: its
             result, its 'replay' field and timing; the replay protocol is read from the code that wrote it (D17-02's
             replay() calls X207's replay(), which checks a .model.json with verify_model and prefixes 'model:');
  unit       the D20-05 index unit with the same run and tag, whose cnf and model digests must equal the ref's roles;
  replay     E21-11 replays each distinct (role, digest) key once, through E21-03's replay_unit, and copies the outcome
             to every unit with that key; the key, the first unit in index order (the one actually executed) and all
             units sharing it are recorded. The same replay_unit (unchanged) is run here once per distinct key, in a
             temporary directory, on bytes taken from the ref's deposit locations.
Rules compared on the 312 originals (M23-01's rows_strict, imported unchanged, on copies of I22-05):
  named      as M23-01 (label decides the protocol);
  split      the label is replaced by the traced protocols: credit when the original row is certified with
             'model:ok' (producer) and / or a matching unit replayed 'accepted' (later);
  no later   split without the later replay (original check only);
  no check   split with neither (no protocol for these refs).
Controls on copies of one traced reference: a wrong source (cnf role of another input), a wrong call (call of
another input in the same run) and a copied success suffix (the 'accepted (E21-11 fresh)' result on a ref whose
run / call has no unit), each must lose the split credit.
Output: experiments/results/n23-02-label-split/split.json.
Run from the repository root: python3 -m experiments.claude_n23_02_label_split
Written by Opus (Claude Opus 5.5) for todo.md task N23-02.
"""
from collections import Counter, defaultdict
import ast
import copy
from hashlib import sha256
import io
import contextlib
import json
from pathlib import Path
import subprocess
import tempfile

from experiments.claude_m23_01_acceptance import rows_strict, tally
from experiments.claude_l22_04_selection_reconcile import jl
from experiments.claude_n23_01_digest_validation import Store

R = Path('experiments/results')
OUT = R / 'n23-02-label-split'
LOGS = {'D17-02': R / 'd17-02-budget/runs.jsonl', 'S19-02': R / 's19-02-quiet/runs.jsonl'}
SPLIT = 'verify_model (original replay model:ok; E21-11 unit replay)'


def label_source():
    tree = ast.parse(Path('experiments/claude_e21_06_evidence_ledger.py').read_text())
    for n in ast.walk(tree):
        if isinstance(n, ast.Assign) and any(getattr(t, 'id', None) == 'VERIFIER' for t in n.targets):
            return ast.literal_eval(n.value)


def protocol_source():
    """the model branch of X207's replay(), as called by D17-02's replay()"""
    d17 = Path('experiments/claude_d17_02_budget.py').read_text()
    x207 = Path('experiments/claude_x207_replay_v8.py').read_text()
    assert "R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')" in d17
    assert "import experiments.claude_x207_replay_v8 as R" in d17
    assert "import verify_model as VM" in x207 and "return 'model:' + ('ok' if pr.returncode == 0" in x207
    return dict(d17_02='replay(): X207.replay(certs, tag, verifier=v11)',
                x207='model.json -> verify_model in a subprocess, result "model:ok" on exit 0; cert.json -> the given verifier, "cert:ok"')


def originals():
    rows = {}
    for run, p in LOGS.items():
        for i, line in enumerate(p.read_text().splitlines(), 1):
            r = json.loads(line)
            key = (run, f"{r['id']}__{r['arm']}")
            assert key not in rows
            rows[key] = dict(file=str(p), line=i, id=r['id'], result=r['result'], replay=r.get('replay'), worker_cpu=r.get('worker_cpu'),
                             checker_cpu=r.get('checker_cpu'), total_cpu=r.get('total_cpu'), fits_10s=r.get('fits_10s'))
    return rows


def ukey(u):
    return tuple(sorted((r, f['sha256']) for r, f in u['files'].items())) + ((u['source_tracked']['sha256'],) if u.get('source_tracked') else ())


def trace(x, src, wid, orig, units):
    o = orig.get((x.get('run'), x.get('call')))
    u = units.get((x.get('run'), x.get('call')))
    roles = x.get('roles') or {}
    unit_match = bool(u) and {r: f['sha256'] for r, f in u['files'].items()} == roles and roles.get('cnf') == src
    return dict(original=o, original_ok=bool(o) and o['id'] == wid and o['result'] == 'certified' and o['replay'] == 'model:ok' and roles.get('cnf') == src,
                unit=dict(run=u['run'], tag=u['tag']) if u else None, unit_matches_roles=unit_match, key=ukey(u) if u else None)


def split_copy(i05, refs, later_ok, producer=True, later=True):
    c = copy.deepcopy(i05)
    for r in c:
        new = []
        for x in r['refs']:
            t = refs.get((r['source'], x['run'], x['call'], x['roles'].get('model.json')))
            if t is None:
                new.append(x)
                continue
            p, l = producer and t['original_ok'], later and t['unit_matches_roles'] and later_ok.get(t['key']) == 'accepted'
            # the original check and the later replay become two refs, so producer and later credit stay apart
            for ok, result in ((p, 'recorded success'), (l, 'accepted (E21-11 fresh)')):
                if ok:
                    new.append(dict(x, verifier=SPLIT, result=result))
            if not (p or l):
                new.append(dict(x, verifier='none (no traced check)'))
        r['refs'] = new
    return c


def main():
    i05 = jl('i22-05-aggregate-index/index.json')['rows']
    k04 = jl('k22-04-dec14-index/index.json')['trials']
    idx = jl('d20-05-replay-index/index.json')['units']
    labels = label_source()
    proto = protocol_source()
    orig = originals()
    units = {(u['run'], u['tag']): u for u in idx}
    first, sharing = {}, defaultdict(list)
    for u in idx:
        first.setdefault(ukey(u), u)
        sharing[ukey(u)].append(f"{u['run']}/{u['tag']}")
    mis = [(r['source'], r['w6_id'], x) for r in i05 for x in r['refs'] if 'model.json' in x['roles'] and 'verify_model' not in x['verifier']]
    assert len(mis) == 18
    store = Store()
    traced = {}
    for src, wid, x in mis:
        t = trace(x, src, wid, orig, units)
        t.update(w6_id=wid, run=x['run'], call=x['call'], label=x['verifier'], label_from_e21_06=labels.get(x['run']), result=x['result'],
                 model=x['roles']['model.json'], deposits=x['deposits'])
        traced[(src, x['run'], x['call'], x['roles']['model.json'])] = t
    # one replay per distinct key, as E21-11 does, through E21-03's replay_unit (unchanged)
    import experiments.claude_e21_03_replay_wrapper as E03
    replays = {}
    for key in sorted({t['key'] for t in traced.values()}):
        t = next(t for t in traced.values() if t['key'] == key)
        u = first[key]
        with tempfile.TemporaryDirectory() as tmp:
            objs = Path(tmp) / 'objects'
            objs.mkdir()
            for role, locs in t['deposits'].items():
                b = store.get(locs[-1])
                (objs / sha256(b).hexdigest()).write_bytes(b)
            d = Path(tmp) / 'u'
            d.mkdir()
            with contextlib.redirect_stdout(io.StringIO()):
                outcome, detail = E03.replay_unit(u, objs, d)
        replays[key] = dict(executed_unit=f"{u['run']}/{u['tag']}", units_sharing=sharing[key], outcome=outcome, detail=str(detail)[:120])
    later_ok = {k: v['outcome'] for k, v in replays.items()}
    rules = {}
    for name, kw in (('named (M23-01)', None), ('split', dict()), ('split, no later replay', dict(later=False)),
                     ('split, no original check', dict(producer=False)), ('split, neither', dict(producer=False, later=False))):
        c = i05 if kw is None else split_copy(i05, traced, later_ok, **kw)
        rows = {r['source']: r for r in rows_strict(c, k04)}
        rules[name] = dict(selections=tally(rows.values()),
                           mislabeled_inputs={wid: dict(credit=rows[s]['credit'], in_completed=rows[s]['in_completed'], in_inclusive=rows[s]['in_inclusive'])
                                              for s, wid in sorted({(s, w) for s, w, _ in mis}, key=lambda a: a[1])})
    # controls on copies of one 03446 ref
    def control(name, f):
        k, t = next((k, t) for k, t in traced.items() if t['w6_id'] == '03446')
        x = copy.deepcopy(next(x for s, w, x in mis if (s, x['run'], x['call'], x['roles']['model.json']) == k))
        f(x)
        src = k[0]
        tt = trace(x, src, '03446', orig, units)
        granted = (tt['original_ok'], tt['unit_matches_roles'] and later_ok.get(tt['key']) == 'accepted')
        return dict(control=name, call=x['call'], original_credit=granted[0], later_credit=granted[1], ok=not any(granted))
    other_src = next(s for s, w, _ in mis if w == '02583')
    other_call = next(t['call'] for t in traced.values() if t['w6_id'] == '02583' and t['run'] == 'S19-02')
    def wrong_source(x):
        x['roles']['cnf'] = other_src
    def wrong_call(x):
        x['call'] = other_call
    def copied_suffix(x):
        x['run'], x['call'] = 'S19-02', '03446__v7k99'
    controls = [control('wrong source', wrong_source), control('wrong call', wrong_call), control('copied success suffix', copied_suffix)]
    assert all(c['ok'] for c in controls), controls
    pin = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    refs = [dict({k: v for k, v in t.items() if k not in ('deposits', 'key')}, key=[list(a) if isinstance(a, tuple) else a for a in t['key']],
                 replay=replays[t['key']]) for t in traced.values()]
    summ = dict(pin=pin, references=len(refs), inputs=len({r['w6_id'] for r in refs}), distinct_models=len({r['model'] for r in refs}),
                distinct_replay_keys=len(replays), replay_outcomes=dict(Counter(v['outcome'] for v in replays.values())),
                labels=dict(Counter(r['label'] for r in refs)), label_equals_e21_06_table=all(r['label'] == r['label_from_e21_06'] for r in refs),
                original_rows_certified_model_ok=sum(r['original_ok'] for r in refs), units_matching_roles=sum(r['unit_matches_roles'] for r in refs),
                protocol=proto, rules=rules, controls_ok=sum(c['ok'] for c in controls), controls=len(controls))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'split.json').write_text(json.dumps(dict(summary=summ, references=refs, replays=[dict(key=[list(a) if isinstance(a, tuple) else a for a in k], **v) for k, v in replays.items()],
                                                    controls=controls), indent=1, sort_keys=False) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
