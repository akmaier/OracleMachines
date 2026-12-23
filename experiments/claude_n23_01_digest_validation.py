"""N23-01: digest validation on the original M23-01 records, in a separate audit.
M23-01 credits a ref on its result, protocol, status and copies, but never opens a file: a null, empty or unrelated
witness digest still earns credit (afternoon review). Here every ref of I22-05 and every Dec 14 trial (K22-04) is
resolved to bytes before a file is called verified:
  digest     each role digest must be a 64-hex string;
  bytes      each role has at least one recorded deposit location, every location resolves (tar member, plain or gzip
             file), and every resolved location hashes to the role digest (a location with other bytes is a conflict);
  source     the cnf role equals the original's digest;
  binding    the witness (model.json / cert.json) is JSON whose cnf_sha256 equals the original's digest;
  sidecar    a witness whose 'proof' is a file name requires a rup role whose bytes resolve; a rup role without such a
             witness (check_rup / check_saved refs) is bound to its source by the record alone, kept as its own outcome.
Dec 14 trials: the member named by the trial must hash to witness_sha256, '<id>.cnf' in the same archive to the
original digest, and the witness's cnf_sha256 must match.
Credit: M23-01's per-ref rule (classify, imported unchanged, plus its copy-contradiction rule) AND a verified file.
Producer-only credit ('recorded success' and Dec 14 trials) stays a separate category. Per original: verdict as in
M23-01; completed / inclusive as in M23-01 but over gated refs. Changes against M23-01 are listed by original and verdict.
Controls on disposable copies of the three abd18d3c refs (the afternoon review's four) plus: a cross-input
substitution (another SAT input's valid model digest and deposit location), the same digest without its location, a
deposit location whose bytes differ, a cnf role replaced by another input's valid source, and a cert ref without its
rup sidecar. No checker or solver is run; bytes and digests only.
Output: experiments/results/n23-01-digest-validation/validation.json.
Run from the repository root: python3 -m experiments.claude_n23_01_digest_validation
Written by Opus (Claude Opus 5.5) for todo.md task N23-01.
"""
from collections import Counter, defaultdict
import copy
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tarfile

from experiments.claude_m23_01_acceptance import SKY, classify, rows_strict, tally
from experiments.claude_l22_04_selection_reconcile import WITNESS, jl

R = Path('experiments/results')
OUT = R / 'n23-01-digest-validation'
DEC14 = 'experiments/results/cnf-opus-dec14-review/source-witnesses.tar.gz'
HEX = re.compile(r'[0-9a-f]{64}')


class Store:
    """bytes by location; tar members are read once per archive and kept by name"""
    def __init__(self):
        self.tars = {}

    def get(self, loc):
        f, sep, m = loc.partition('!')
        f = f.split(' (')[0]
        if not Path(f).is_file():
            return None
        if sep:
            if f not in self.tars:
                with tarfile.open(f) as t:
                    self.tars[f] = {x.name: t.extractfile(x).read() for x in t if x.isfile()}
            return self.tars[f].get(m)
        raw = Path(f).read_bytes()
        return gzip.decompress(raw) if f.endswith('.gz') else raw


def validate_ref(x, src, store):
    roles = x.get('roles') if isinstance(x.get('roles'), dict) else {}
    deps = x.get('deposits') if isinstance(x.get('deposits'), dict) else {}
    wit = [r for r in roles if r in ('model.json', 'cert.json')]
    if set(roles) == {'cnf'}:
        return 'no witness role', {}
    body = {}
    for role, d in sorted(roles.items()):
        if not isinstance(d, str) or not HEX.fullmatch(d):
            return f'{role}: digest invalid', {}
        locs = deps.get(role) or []
        if not locs:
            return f'{role}: no deposit location', {}
        got = [store.get(l) for l in locs]
        if any(b is None for b in got):
            return f'{role}: location unresolved', {}
        hs = {sha256(b).hexdigest() for b in got}
        if hs != {d}:
            return (f'{role}: bytes do not match digest' if d not in hs else f'{role}: conflicting locations'), {}
        body[role] = got[0]
    if roles['cnf'] != src:
        return 'cnf role is not the original', {}
    if not wit:
        return ('verified file, proof bound by record only' if 'rup' in roles else 'no witness role'), body
    try:
        w = json.loads(body[wit[0]])
    except ValueError:
        return f'{wit[0]}: not JSON', {}
    if not isinstance(w, dict) or w.get('cnf_sha256') != src:
        return f'{wit[0]}: cnf_sha256 differs', {}
    proof = w.get('proof')
    if isinstance(proof, str) and 'rup' not in roles:
        return 'required rup sidecar absent', {}
    return 'verified file', body


def validate_trial(t, store):
    if not t['completed']:
        return 'not completed'
    if not t['witness_sha256'] or not t['member']:
        return 'no witness'
    w = store.get(f"{DEC14}!{t['member']}")
    c = store.get(f"{DEC14}!{t['id']}.cnf")
    if w is None or c is None:
        return 'member unresolved'
    if sha256(w).hexdigest() != t['witness_sha256'] or sha256(c).hexdigest() != t['original_sha256']:
        return 'bytes do not match digest'
    if json.loads(w).get('cnf_sha256') != t['original_sha256']:
        return 'witness cnf_sha256 differs'
    return 'verified file'


def gated(i05, k04, store):
    """M23-01's per-ref credit, recomputed with its own classify and copy rule, then gated by validation"""
    base = {r['source']: r for r in rows_strict(i05, k04)}
    cls, per_witness = {}, defaultdict(set)
    for r in i05:
        for i, x in enumerate(r['refs']):
            c = cls[(r['source'], i)] = classify(x)
            for w in c['witness']:
                per_witness[w].add(c['result'])
    contra = {w for w, s in per_witness.items() if 'accept' in s and s & {'reject', 'contradictory'}}
    by = defaultdict(lambda: dict(refs=[], trials=[]))
    for r in i05:
        by[r['source']]['refs'] += [(i, x) for i, x in enumerate(r['refs'])]
    for t in k04:
        by[t['original_sha256']]['trials'].append(t)
    rows, refs_out = [], Counter()
    for src in sorted(by):
        credit = dict(producer=set(), later=set())
        unverified = Counter()
        for i, x in by[src]['refs']:
            c = cls[(src, i)]
            m23 = (c['result'] == 'accept' and c['role'] == 'ok' and c['status'] in ('completed', 'historical', 'timeout')
                   and not set(c['witness']) & contra)
            v, _ = validate_ref(x, src, store)
            ok = m23 and v.startswith('verified file')
            refs_out[(('M23-01 credit' if m23 else 'M23-01 no credit'), v)] += 1
            if m23 and not ok:
                unverified[v] += 1
            if ok:
                credit[c['origin']].add((x.get('run'), x.get('call'), c['status'] == 'timeout'))
        for t in by[src]['trials']:
            if t['completed'] and t['witness_sha256'] and t['result'] == 'certified':
                v = validate_trial(t, store)
                refs_out[('M23-01 credit (Dec 14 trial)', v)] += 1
                if v == 'verified file':
                    credit['producer'].add(('Dec 14', f"{t['id']}__{t['arm']}", False))
                else:
                    unverified['Dec 14: ' + v] += 1
        verdict = base[src]['verdict']
        comp = any(not tmo for v in credit.values() for _, _, tmo in v)
        incl = any(credit.values())
        rows.append(dict(source=src, verdict=verdict,
                         credit=('later and producer' if credit['later'] and credit['producer'] else 'later only' if credit['later']
                                 else 'producer only' if credit['producer'] else 'none'),
                         credited_refs_without_verified_file=dict(unverified),
                         in_completed=verdict is not None and comp, in_inclusive=verdict is not None and incl,
                         m23_01=dict(credit=base[src]['credit'], in_completed=base[src]['in_completed'], in_inclusive=base[src]['in_inclusive'])))
    return rows, refs_out


def controls(i05, k04, store, base):
    i_sky = next(i for i, r in enumerate(i05) if r['source'] == SKY)
    other = next(r for r in i05 if r['source'] != SKY and r['label'] == 'SAT'
                 and any('model.json' in x['roles'] for x in r['refs']))
    oref = next(x for x in other['refs'] if 'model.json' in x['roles'])
    ocert = next(r for r in i05 if any('rup' in x['roles'] and 'cert.json' in x['roles'] for x in r['refs']))

    def on_sky(f):
        def g(c):
            for x in c[i_sky]['refs']:
                f(x)
        return g

    def set_model(v, loc=None):
        def f(x):
            x['roles']['model.json'] = v
            if loc is not None:
                x['deposits']['model.json'] = loc
        return f

    def drop_rup(c):
        r = next(r for r in c if r['source'] == ocert['source'])
        for x in r['refs']:
            if 'rup' in x['roles']:
                del x['roles']['rup']
                x['deposits'].pop('rup', None)

    def wrong_bytes(x):
        x['deposits']['model.json'] = x['deposits']['model.json'] + [oref['deposits']['model.json'][-1]]

    def swap_cnf(x):
        x['roles']['cnf'] = other['source']
        x['deposits']['cnf'] = oref['deposits']['cnf']

    fx = [('explicit rejection', on_sky(lambda x: x.__setitem__('result', 'REJECT: control')), SKY),
          ('null model digest', on_sky(set_model(None)), SKY),
          ('empty model digest', on_sky(set_model('')), SKY),
          ('unrelated model digest', on_sky(set_model('f' * 64)), SKY),
          ('cross-input substitution: valid model digest and location of another SAT input',
           on_sky(set_model(oref['roles']['model.json'], oref['deposits']['model.json'])), SKY),
          ('cross-input digest without its location', on_sky(set_model(oref['roles']['model.json'])), SKY),
          ('extra deposit location with other bytes', on_sky(wrong_bytes), SKY),
          ('cnf role replaced by another valid source', on_sky(swap_cnf), SKY),
          ('cert refs without their rup sidecar', drop_rup, ocert['source'])]
    out = []
    for name, f, target in fx:
        c = copy.deepcopy(i05)
        f(c)
        m23 = {r['source']: r for r in rows_strict(c, k04)}[target]
        g = {r['source']: r for r in gated(c, k04, store)[0]}[target]
        refs = next(r for r in c if r['source'] == target)['refs']
        out.append(dict(control=name, target=target[:16], m23_01_in_inclusive=m23['in_inclusive'],
                        gated_in_inclusive=g['in_inclusive'], gated_in_completed=g['in_completed'],
                        validation=sorted({validate_ref(x, target, store)[0] for x in refs}),
                        ok=not g['in_inclusive'] and base[target]['in_inclusive']))
    return out


def main():
    i05 = jl('i22-05-aggregate-index/index.json')['rows']
    k04 = jl('k22-04-dec14-index/index.json')['trials']
    store = Store()
    rows, refs_out = gated(i05, k04, store)
    base = {r['source']: r for r in rows}
    changed = [dict(source=r['source'], verdict=r['verdict'], m23_01=r['m23_01'], gated=dict(credit=r['credit'], in_completed=r['in_completed'], in_inclusive=r['in_inclusive']),
                    credited_refs_without_verified_file=r['credited_refs_without_verified_file'])
               for r in rows if (r['in_completed'], r['in_inclusive']) != (r['m23_01']['in_completed'], r['m23_01']['in_inclusive'])]
    fx = controls(i05, k04, store, base)
    files = sorted({l.split('!')[0].split(' (')[0] for r in i05 for x in r['refs'] for L in x['deposits'].values() for l in L} | {DEC14})
    pin = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    summ = dict(
        pin=pin, originals=len(rows), refs=sum(len(r['refs']) for r in i05), dec14_trials_completed=sum(t['completed'] for t in k04),
        deposit_files=len(files),
        ref_outcomes={f'{a} / {b}': n for (a, b), n in sorted(refs_out.items())},
        gated=tally(rows), m23_01=tally([dict(verdict=r['verdict'], **r['m23_01']) for r in rows]),
        credit=dict(Counter(r['credit'] for r in rows)),
        producer_only=[dict(source=r['source'][:16], verdict=r['verdict'], in_completed=r['in_completed']) for r in rows if r['credit'] == 'producer only'],
        changed_originals=len(changed), changed_by_verdict=dict(Counter(c['verdict'] for c in changed)),
        controls_ok=sum(f['ok'] for f in fx), controls=len(fx))
    assert all(f['ok'] for f in fx), [f for f in fx if not f['ok']]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'validation.json').write_text(json.dumps(dict(summary=summ, changed=changed, controls=fx, deposit_files=files, rows=rows), indent=1) + '\n')
    print(json.dumps(summ, indent=1))
    for f in fx:
        print(f['ok'], f['control'], f['m23_01_in_inclusive'], f['gated_in_inclusive'], f['validation'])


if __name__ == '__main__':
    main()
