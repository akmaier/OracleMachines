"""Q24-05: the manifest dependency of K20-21's six model rows.
Inputs (read only): at da8e5cc9f (K20-21's result commit) the producer, R19-08's manifest and the log (asserted equal to
HEAD); I22-05's index for deposit locations; the deposited model and cnf bytes (E21-01 / D21-01 archives, via N23-01's
Store); the unchanged verifier/verify_model.py.
  resolve    how the producer resolves each name at that revision: manifest entry by name, file SCRATCH/r1908/src/<name>.cnf,
             `assert sha256(file) == m['sha256']` before the call; the worker then hashes the bytes it reads itself and
             writes that digest into the model; the log keeps name, run and witness_sha256 (no input digest);
  routes     three independent ways from a log row to an input digest:
               manifest  name -> manifest entry -> sha256;
               prefix    the name equals the first 16 hex digits of the digest (a 64-bit prefix; candidates among the
                         deposited sources in I22-05);
               model     witness_sha256 -> the archived model bytes -> its cnf_sha256 field;
             and an independent check now: verify_model on the deposited cnf and model in a temporary directory;
  copies     on in-memory copies of the manifest: removed, two entries' digests swapped, one digest altered, two names
             swapped; per copy and row, what each route yields and whether they conflict; the producer's behaviour on
             each copy is stated from its code (it is not run).
No solver or producer is run.
Output: experiments/results/q24-05-k2021-manifest/manifest_dependency.json
Run from the repository root: python3 -m experiments.claude_q24_05_k2021_manifest
Written by Opus (Claude Opus 5.5) for todo.md task Q24-05.
"""
from collections import Counter
import copy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from experiments import claude_n23_01_digest_validation as valid
from experiments.claude_o23_01_proof_binding import ROOT

R = Path('experiments/results')
OUT = Path('experiments/results/q24-05-k2021-manifest')
REV = 'da8e5cc9f'
PRODUCER = 'experiments/claude_k20_21_r1908_fresh.py'
SNIPPETS = [
    "man = json.loads(Path('experiments/results/r19-08-skyscrapers9/manifest.json').read_text())",
    "src = S / 'r1908' / 'src' / f\"{m['name']}.cnf\"",
    "assert hashlib.sha256(src.read_bytes()).hexdigest() == m['sha256'], m['name']",
    "r = K22.call('experiments.claude_x257_cdcl_first', src, work, tag)",
    "h = hashlib.sha256(wit.read_bytes()).hexdigest()",
    "r['witness_sha256'] = h",
    "rows.append(dict(name=m['name'], kind=m.get('kind'), truth=m.get('truth'), run=j, **r,",
]
WORKER = [('experiments/claude_x1_one_clock.py', "h = hashlib.sha256(raw_bytes).hexdigest()"),
          ('experiments/claude_x1_one_clock.py', "p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=true)))"),
          ('experiments/claude_x201_v7k12.py', "raw = Path(cnf_path).read_bytes()\n    h = hashlib.sha256(raw).hexdigest()"),
          ('experiments/claude_x125_policy_v7i.py', "raw = Path(cnf_path).read_bytes()\n    h = hashlib.sha256(raw).hexdigest()"),
          ('experiments/claude_ae6_v7k25a.py', "for q in Path(d).glob(f'{name}.*'):\n        q.unlink()")]
MANIFEST = 'r19-08-skyscrapers9/manifest.json'
LOG = 'k20-21-r1908-fresh/run.json'


def git(*a, text=True):
    return subprocess.run(['git', *a], capture_output=True, text=text, check=True).stdout


def routes(row, man, sources, model_cnf):
    ent = [m for m in (man or []) if m['name'] == row['name']]
    a = [m['sha256'] for m in ent]
    b = sorted(s for s in sources if s[:16] == row['name'])
    c = model_cnf.get(row['witness_sha256'])
    vals = {x for x in (a + b + ([c] if c else []))}
    return dict(manifest=a, prefix=b, model=c, agree=len(vals) == 1 and len(a) == 1,
                conflict=len(vals) > 1, prefix_consistent=all(d[:16] == row['name'] for d in a))


def main():
    for p in (MANIFEST, LOG):
        assert git('show', f'{REV}:{R}/{p}', text=False) == (R / p).read_bytes(), p
    prod = git('show', f'{REV}:{PRODUCER}')
    for s in SNIPPETS:
        assert s in prod, s
    for f, s in WORKER:
        assert s in git('show', f'{REV}:{f}'), (f, s)
    man = json.loads((R / MANIFEST).read_bytes())
    log = json.loads((R / LOG).read_bytes())['rows']
    models = [(i, r) for i, r in enumerate(log) if r.get('replay') == 'model:ok']
    assert len(models) == 6 and {r['name'] for _, r in models} == {'4779d39ea2f2b052', 'abd18d3ca409479a'}
    assert all(m['name'] == m['sha256'][:16] for m in man)
    # deposits
    i05 = json.loads((R / 'i22-05-aggregate-index/index.json').read_bytes())['rows']
    sources = {r['source'] for r in i05}
    locs = {}
    for r in i05:
        for x in r['refs']:
            for role, d in x['roles'].items():
                locs.setdefault(d, set()).update(x['deposits'].get(role, []))
    store = valid.Store()

    def fetch(d):
        for loc in sorted(locs.get(d, ())):
            b = store.get(loc)
            if b is not None and sha256(b).hexdigest() == d:
                return b, loc, len(locs[d])
        return None, None, len(locs.get(d, ()))
    model_cnf, per_row = {}, []
    for i, r in models:
        w = r['witness_sha256']
        mb, mloc, mn = fetch(w)
        mj = json.loads(mb)
        model_cnf[w] = mj['cnf_sha256']
        ent = next(m for m in man if m['name'] == r['name'])
        cb, cloc, cn = fetch(ent['sha256'])
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'w.cnf').write_bytes(cb)
            (Path(tmp) / 'w.model.json').write_bytes(mb)
            p = subprocess.run([sys.executable, '-I', str(ROOT / 'verifier' / 'verify_model.py'), 'w.model.json'], cwd=tmp,
                               capture_output=True, text=True, timeout=600)
        first = json.loads(p.stdout.splitlines()[0])
        per_row.append(dict(at=f'{LOG} $.rows[{i}]', name=r['name'], run=r['run'], truth=r['truth'],
                            log_fields=dict(input_digest=None, name=r['name'], witness_sha256=w),
                            manifest_entry=dict(sha256=ent['sha256'], kind=ent.get('kind'), truth=ent.get('truth')),
                            producer_resolution=f"SCRATCH/r1908/src/{r['name']}.cnf, asserted sha256 == manifest before the call",
                            model=dict(location=mloc, locations=mn, format=mj['format'], cnf_sha256=mj['cnf_sha256'],
                                       equals_manifest=mj['cnf_sha256'] == ent['sha256']),
                            cnf=dict(location=cloc, locations=cn, size=len(cb)),
                            verify_model=dict(exit=p.returncode, verified=first['verified'], reason=first['reason']),
                            routes=routes(r, man, sources, model_cnf)))
    assert all(x['model']['equals_manifest'] and x['verify_model']['verified'] for x in per_row)
    # copies of the manifest
    a, b = man.index(next(m for m in man if m['name'] == 'abd18d3ca409479a')), man.index(next(m for m in man if m['name'] == '4779d39ea2f2b052'))
    def swapped_digests(m2):
        m2[a]['sha256'], m2[b]['sha256'] = m2[b]['sha256'], m2[a]['sha256']
    def altered_digest(m2):
        m2[a]['sha256'] = sha256(b'q24-05 altered').hexdigest()
    def swapped_names(m2):
        m2[a]['name'], m2[b]['name'] = m2[b]['name'], m2[a]['name']
    copies = {'original': man, 'manifest removed': None}
    for label, fn in (('digests of abd18d3c and 4779d39e swapped', swapped_digests),
                      ('digest of abd18d3c altered', altered_digest), ('names of abd18d3c and 4779d39e swapped', swapped_names)):
        m2 = copy.deepcopy(man)
        fn(m2)
        copies[label] = m2
    producer_on_copy = {
        'original': 'runs; each call preceded by the asserted digest check',
        'manifest removed': 'FileNotFoundError at the manifest read, before any call: no rows',
        'digests of abd18d3c and 4779d39e swapped': 'AssertionError at the first call of either name (file digest != manifest): no row for it',
        'digest of abd18d3c altered': 'AssertionError at the first abd18d3c call: no row for it',
        'names of abd18d3c and 4779d39e swapped': 'AssertionError: the file named <name>.cnf has the other entry\'s digest'}
    res = {}
    for label, m2 in copies.items():
        rs = [routes(log[int(x['at'].split('[')[1][:-1])], m2, sources, model_cnf) for x in per_row]
        res[label] = dict(
            producer=producer_on_copy[label],
            rows_manifest_resolves=sum(len(x['manifest']) == 1 for x in rs),
            rows_prefix_unique=sum(len(x['prefix']) == 1 for x in rs),
            rows_model_resolves=sum(x['model'] is not None for x in rs),
            rows_all_agree=sum(x['agree'] for x in rs),
            rows_conflict=sum(x['conflict'] for x in rs),
            rows_manifest_prefix_inconsistent=sum(not x['prefix_consistent'] for x in rs),
            rows_without_manifest_but_identified=sum(not x['manifest'] and x['model'] is not None and x['prefix'] == [x['model']] for x in rs),
            per_row=[dict(at=p['at'], manifest=[d[:16] for d in x['manifest']], prefix=[d[:16] for d in x['prefix']],
                          model=x['model'][:16], conflict=x['conflict']) for p, x in zip(per_row, rs)])
    assert res['original']['rows_all_agree'] == 6 and res['manifest removed']['rows_without_manifest_but_identified'] == 6
    summary = dict(
        revision=REV, rows=len(per_row), originals=sorted({x['name'] for x in per_row}),
        model_cnf_equals_manifest=sum(x['model']['equals_manifest'] for x in per_row),
        verify_model_accepts=sum(x['verify_model']['verified'] for x in per_row),
        distinct_models=len({x['log_fields']['witness_sha256'] for x in per_row}),
        prefix_candidates_among_deposited_sources={x['name']: len(x['routes']['prefix']) for x in per_row},
        copies={k: {kk: vv for kk, vv in v.items() if kk != 'per_row'} for k, v in res.items()},
        establishes={
            'log': 'name, run, outcome, CPU and the full digest of the model bytes; no input digest (the name is a 64-bit '
                   'prefix of it by the generator convention)',
            'model': 'the full digest of the bytes the worker read during the call (cnf_sha256, written by the worker), '
                     'pinned by the log through witness_sha256; with the deposited cnf it is checked now (verify_model)',
            'manifest': 'the intended name -> digest mapping, committed before the run (dca91604d) and unchanged since; '
                        'the producer asserted the file digest against it before every call'})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'manifest_dependency.json').write_text(json.dumps(dict(summary=summary, rows=per_row, copies=res), indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
