"""Q24-01: locate retained evidence for the twelve intended T19-15 inputs (AS9's manifest).
Inputs (read only): at ad0395385 the AS9 manifest, T19-15's log and producer (each asserted equal to HEAD); the AS9,
AT1 and T19-15 deposits; the ten named indexes searched by P24-03; the worker modules at ad0395385 (snippets asserted);
and, separately, the producers' own scratch paths on this host (never deposited, listed by exact name only).
  calls      the 72 log positions mapped to manifest entries (size, index, clue kind, truth; then manifest order, pair
             and arm order) and to the names the producer used: the scratch input SCRATCH/as9/src/<name>.cnf and the
             call tag <name>_<pair>_<arm>, whose witness files the worker writes as WORK/certs/<tag>.*;
  references every occurrence of an entry's full digest, canonical digest, 16-hex name or any of its seven producer
             tags (AS9's evaluation tag = name, T19-15's six) in the named indexes and the three deposits, by JSON path;
  stored     bytes reachable from those references (deposit locations), kept apart from the references themselves;
  scratch    the exact producer paths on this host: per entry the scratch input, AS9's witness files and T19-15's per-tag
             witness files (and every proof file a certificate names), with size, sha256, mtime and the digest that the
             worker wrote into the witness. The worker computes that digest from the bytes it read during the call, and
             AE6.call deletes <tag>.* before each call, so a present file was written by the call with that tag; nothing
             but the filename and the mtime ties it to a log position.
No checker, producer or solver is run; nothing is copied or regenerated.
Output: experiments/results/q24-01-as9-trace/trace.json
Run from the repository root: python3 -m experiments.claude_q24_01_as9_trace [SCRATCH]
Written by Opus (Claude Opus 5.5) for todo.md task Q24-01.
"""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

R = Path('experiments/results')
OUT = Path('experiments/results/q24-01-as9-trace')
REV = 'ad0395385'
SCRATCH = Path('/private/tmp/claude-501/-Users-maier-Documents-code/d6e9f62c-1863-48a0-8d53-b7c9d8b37a0d/scratchpad')
PINNED = ['as9-futoshiki-large/manifest.json', 't19-15-23/run.json']
DEPOSITS = {'AS9': ['as9-futoshiki-large/manifest.json', 'as9-futoshiki-large/eval.json', 'as9-futoshiki-large/eval.jsonl'],
            'AT1': ['at1-latin-complete/run.json'], 'T19-15': ['t19-15-23/run.json']}
INDEXES = ['i22-05-aggregate-index/index.json', 'd20-05-replay-index/index.json', 'd20-01-inventory/inventory.json',
           'd21-01-deposit/manifest.json', 'd21-05-y2018-deposit/index.json', 'e21-01-timer-deposit/index.json',
           'k22-04-dec14-index/index.json', 'k22-07-deposit-audit/audit.json', 'l22-10-deposit-reconcile/reconcile.json',
           'm23-03-historical-ledger/ledger.json']
ARMS = ('v7k27', 'v7k23', 'v7k23', 'v7k27', 'v7k27', 'v7k23')
SNIPPETS = [  # (path at REV, text)
    ('experiments/claude_t19_15_23.py', "p = scratch / 'as9' / 'src' / f\"{m['name']}.cnf\""),
    ('experiments/claude_t19_15_23.py', "certs = work / 'certs'"),
    ('experiments/claude_t19_15_23.py', "call(p, a, certs, f\"{m['name']}_{j}_{a}\")"),
    ('experiments/claude_ae6_v7k25a.py', "for q in Path(d).glob(f'{name}.*'):\n        q.unlink()"),
    ('experiments/claude_aq4_skyscrapers.py', "r = AE6.call('experiments.claude_x257_cdcl_first', p, certs, p.stem)"),
    ('experiments/claude_as9_futoshiki_large.py', "(d / f'{h[:16]}.cnf').write_bytes(raw)"),
    ('experiments/claude_at1_latin_complete.py', "for p in sorted(Path(work, 'src').glob('*.cnf')):"),
    ('experiments/claude_x1_one_clock.py', "h = hashlib.sha256(raw_bytes).hexdigest()"),
    ('experiments/claude_x201_v7k12.py', "raw = Path(cnf_path).read_bytes()\n    h = hashlib.sha256(raw).hexdigest()"),
    ('experiments/claude_ar10_up_front.py', "h = hashlib.sha256(raw).hexdigest()"),
    ('experiments/claude_x125_policy_v7i.py', "h = hashlib.sha256(raw).hexdigest()"),
]


def git(*a, text=True):
    return subprocess.run(['git', *a], capture_output=True, text=text, check=True).stdout


def load(path):
    b = (R / path).read_bytes()
    if path.endswith('.jsonl'):
        return [json.loads(x) for x in b.splitlines()]
    return json.loads(b)


def walk(o, path='$'):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk(k, f'{path}.<key>')
            yield from walk(v, f'{path}.{k}')
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, f'{path}[{i}]')
    elif isinstance(o, str):
        yield path, o


def stat(p):
    if not p.is_file():
        return None
    b = p.read_bytes()
    t = datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    e = dict(size=len(b), sha256=sha256(b).hexdigest(), mtime=t)
    if p.suffix == '.json':
        j = json.loads(b)
        e.update(format=j.get('format'), witness_cnf_sha256=j.get('cnf_sha256'), names_proof=j.get('proof'))
    return e


def main(scratch=SCRATCH):
    scratch = Path(scratch)
    for p in PINNED:
        assert git('show', f'{REV}:{R}/{p}', text=False) == (R / p).read_bytes(), p
    for f, s in SNIPPETS:
        assert s in git('show', f'{REV}:{f}'), (f, s)
    man = load(PINNED[0])
    log = load(PINNED[1])['T19-15']
    assert len(man) == 12 and len(log) == 72
    key = lambda r: (r['n'], r['k'], r['kind'], r['truth'])
    lookup = {key(m): m for m in man}
    assert len(lookup) == 12
    # calls
    calls = []
    for i, row in enumerate(log):
        m = lookup[key(row)]
        assert m is man[i // 6] and row['pair'] == (i % 6) // 2 and row['arm'] == ARMS[i % 6]
        assert not ({'sha256', 'witness_sha256'} & set(row)) and m['sha256'] not in json.dumps(row)
        tag = f"{m['name']}_{row['pair']}_{row['arm']}"
        calls.append(dict(at=f'{R}/t19-15-23/run.json $.T19-15[{i}]', name=m['name'], tag=tag, result=row['result'],
                          replay=row.get('replay'), scratch_input=f"SCRATCH/as9/src/{m['name']}.cnf",
                          witness_prefix=f'WORK/certs/{tag}.'))
    # references
    files = [(g, p) for g, ps in DEPOSITS.items() for p in ps] + [('named index', p) for p in INDEXES]
    needles = {}
    for m in man:
        tags = sorted({c['tag'] for c in calls if c['name'] == m['name']})
        needles[m['sha256']] = dict(full_digest=m['sha256'], canonical_digest=m['canonical_sha256'],
                                    name=m['name'], tags=tags)
    refs = {m['sha256']: [] for m in man}
    searched = {}
    for g, p in files:
        data = load(p)
        n = 0
        for path, s in walk(data):
            n += 1
            for d, nd in needles.items():
                hit = [k for k in ('full_digest', 'canonical_digest') if nd[k] in s]
                hit += ['tag ' + t for t in nd['tags'] if t in s]
                if not hit and nd['name'] in s:
                    hit = ['name']
                if hit:
                    refs[d].append(dict(deposit=g, file=p, path=path, matched=hit, value=s if len(s) <= 120 else s[:117] + '...'))
        searched[p] = dict(group=g, strings=n, sha256=sha256((R / p).read_bytes()).hexdigest()[:16])
    # AT1 rows carry no name or digest: they are joined by (n, k, kind, truth) only
    at1 = [r for r in load('at1-latin-complete/run.json')['rows'] if r['set'] == 'as9-futoshiki-large']
    assert len(at1) == 12 and {key(r) for r in at1} == set(lookup)
    at1_by = {lookup[key(r)]['sha256']: dict(verdict=r['verdict'], cpu=r['cpu'], nodes=r['nodes']) for r in at1}
    as9_eval = {r['name']: r for r in load('as9-futoshiki-large/eval.jsonl')}
    assert set(as9_eval) == {m['name'] for m in man}
    # stored bytes reachable from references: only references in a role/deposit structure point at bytes
    stored = {d: [r for r in rs if r['deposit'] == 'named index'] for d, rs in refs.items()}
    # scratch: exact producer paths only
    t1915 = scratch / 't1915' / 'certs'
    as9 = scratch / 'as9'
    entries = []
    for m in man:
        d = m['sha256']
        cs = [c for c in calls if c['name'] == m['name']]
        inp = stat(as9 / 'src' / f"{m['name']}.cnf")
        as9_w = {s: stat(as9 / 'certs' / f"{m['name']}.{s}") for s in ('model.json', 'cert.json', 'rup', 'cnf')}
        per_call = []
        for c in cs:
            w = {s: stat(t1915 / f"{c['tag']}.{s}") for s in ('model.json', 'cert.json', 'rup', 'cnf')}
            proof = next((x['names_proof'] for x in w.values() if x and x.get('names_proof')), None)
            if proof:
                w['named proof ' + proof] = stat(t1915 / proof)
            present = {s: x for s, x in w.items() if x}
            binds = sorted({x['witness_cnf_sha256'] for x in present.values() if x.get('witness_cnf_sha256')})
            per_call.append(dict(at=c['at'], tag=c['tag'], result=c['result'], replay=c['replay'],
                                 present=present, absent=sorted(s for s, x in w.items() if not x),
                                 witness_digest_equals_manifest=(binds == [d]) if binds else None))
        entries.append(dict(
            full_digest=d, name=m['name'], canonical_digest=m['canonical_sha256'], n=m['n'], k=m['k'], kind=m['kind'],
            truth=m['truth'], t19_15=dict(Counter(c['result'] for c in cs)),
            references=refs[d], reference_files=sorted({r['file'] for r in refs[d]}),
            named_index_refs=len(stored[d]),
            as9_eval=dict(result=as9_eval[m['name']]['result'], replay=as9_eval[m['name']].get('replay'), tag=m['name']),
            at1=at1_by[d], as3=m.get('as3'),
            scratch=dict(input=inp, as9_witness={s: x for s, x in as9_w.items() if x},
                         as9_witness_absent=sorted(s for s, x in as9_w.items() if not x), t19_15_calls=per_call)))
    # summary
    def calls_with(pred):
        return sum(1 for e in entries for c in e['scratch']['t19_15_calls'] if pred(e, c))
    succ = lambda e, c: c['result'] == 'certified'
    summary = dict(
        revision=REV, calls=len(calls), entries=len(man),
        t19_15_results=dict(Counter(c['result'] for c in calls)),
        entries_by_t19_15=dict(Counter(json.dumps(e['t19_15'], sort_keys=True) for e in entries)),
        references=dict(
            by_file={p: sum(r['file'] == p for e in entries for r in e['references']) for p in searched},
            named_index_refs=sum(e['named_index_refs'] for e in entries),
            tag_refs=sum(any(x.startswith('tag ') for x in r['matched']) for e in entries for r in e['references']),
            at1='joined by (n, k, kind, truth) only; no name, digest or tag in the rows'),
        stored_bytes_in_deposits=sum(e['named_index_refs'] for e in entries),
        scratch=dict(
            root='SCRATCH = ' + str(scratch), deposited=False,
            inputs_present=sum(e['scratch']['input'] is not None for e in entries),
            as9_witness_files=sum(len(e['scratch']['as9_witness']) for e in entries),
            t19_15_successful_calls=calls_with(succ),
            t19_15_successful_with_witness_json=calls_with(lambda e, c: succ(e, c) and any(
                s in c['present'] for s in ('model.json', 'cert.json'))),
            t19_15_witness_digest_equals_manifest=calls_with(lambda e, c: c['witness_digest_equals_manifest'] is True),
            t19_15_witness_digest_differs=calls_with(lambda e, c: c['witness_digest_equals_manifest'] is False),
            t19_15_certificates=calls_with(lambda e, c: 'cert.json' in c['present']),
            t19_15_named_proofs_present=calls_with(lambda e, c: any(s.startswith('named proof') for s in c['present'])),
            t19_15_timeouts_with_any_file=calls_with(lambda e, c: c['result'] != 'certified' and c['present']),
            t19_15_witness_by_role=dict(Counter(s for e in entries for c in e['scratch']['t19_15_calls'] for s in c['present'])),
            t19_15_identical_witness_across_six=sum(
                len({c['present'][s]['sha256'] for c in e['scratch']['t19_15_calls'] for s in ('model.json', 'cert.json')
                     if s in c['present']}) == 1 and len(e['scratch']['t19_15_calls']) == 6 for e in entries
                if all(succ(e, c) for c in e['scratch']['t19_15_calls'])),
            mtime_nondecreasing_in_log_order=(lambda ts: ts == sorted(ts))(
                [x['mtime'] for c in sorted((c for e in entries for c in e['scratch']['t19_15_calls']),
                                            key=lambda c: int(c['at'].split('[')[-1][:-1]))
                 for x in c['present'].values()]),
            mtime_range=[min(x['mtime'] for e in entries for c in e['scratch']['t19_15_calls'] for x in c['present'].values()),
                         max(x['mtime'] for e in entries for c in e['scratch']['t19_15_calls'] for x in c['present'].values())]),
        searched=searched)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'trace.json').write_text(json.dumps(dict(summary=summary, entries=entries, calls=calls), indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main(*sys.argv[1:])
