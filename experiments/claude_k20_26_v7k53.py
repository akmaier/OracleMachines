"""v7k53 (follow-up of K20-16): a linear_modq front route for one-hot Z3 Tseitin inputs in front of v7k52. PROTOCOL FROZEN
HERE BEFORE ANY RUN. K20-16: the union's transcript route on Z3 Tseitin costs 7.4 s at 1,280 vertices and its gate
declines above a size cap, so the clock edge is 1,440 vertices; Z20-20 / K20-17: V110.find builds a linear_modq
certificate in 4.5 s at 1,440 vertices and v26 checks it in 1.3 s.
Front route (before v7k52's whole chain): parse the source once; recognise one-hot groups of size 3 (a 3-clause with its
three pairwise exclusions present) -- if fewer than 10, or if they cover less than 90 % of the variables, decline at
once; else V110.find(cnf, 3) in a 6 s slice; a certificate is written as oracle-cert-26 kind linear_modq and checked
in-process by verifier v26's check_linear_modq; on acceptance 'certified' (route 'linear_modq3', answer False) is
reported; otherwise v7k52 runs unchanged.
Smoke before the freeze: Tseitin 1,440 / 1,600 certified at 6.43 / 7.08 s (route linear_modq3); 02399 gate 'none' in
0.004 s (the front's own parse adds one parse to every input).
Panel: Z20-11's six sources (800-1,600 vertices) and Y20-10's ten (40-640), one call each paired with v7k52 (order
alternating), replay by K20-22's helper with verifier v26 (which delegates other formats down to v1 / v11-era kinds);
AQ6's 134 (AR6 protocol) paired with v7k52 as the no-loss check.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_k20_26_v7k53 run SCRATCH WORK AQ6_WORK
  python3 -m experiments.claude_k20_26_v7k53 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) as a follow-up of todo.md task K20-16.
"""
from itertools import combinations
import hashlib
import json
import os
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/k20-26-v7k53')
ARMS = {'v7k53': 'experiments.claude_k20_26_v7k53', 'v7k52': 'experiments.claude_k20_25_v7k52'}


def front(cnf_path, outdir, name):
    import verify_model as VM
    import verify_certificate_v26 as V26
    import experiments.claude_v110_random_3lin as V110
    import experiments.claude_v93_cdcl_slice as V93
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    t0 = time.process_time()
    cset = {frozenset(c) for c in cnf}
    oh = [c for c in cnf if len(c) == 3 and len({abs(l) for l in c}) == 3 and all(frozenset((-a, -b)) in cset for a, b in combinations(c, 2))]
    nv = len({abs(l) for c in cnf for l in c})
    cov = len({abs(l) for c in oh for l in c})
    if len(oh) < 10 or cov < 0.9 * nv:
        say(attempt='linear_modq3_gate', result='none', route_cpu=round(time.process_time() - t0, 3))
        return False
    try:
        c = V93.run_slice(lambda: V110.find(cnf, 3), 6.0)
    except V93.Slice:
        c = None
    if not c:
        say(attempt='linear_modq3', result='declined', route_cpu=round(time.process_time() - t0, 3))
        return False
    gi = {tuple(g): i for i, g in enumerate(c['groups'])}
    cert = dict(format='oracle-cert-26', kind='linear_modq', cnf_sha256=hashlib.sha256(raw).hexdigest(), q=3, groups=c['groups'],
                vertices=[[[gi[tuple(g)] for g in gs], local] for gs, local in c['vertices']], terms=c['terms'])
    out = Path(outdir)
    (out / f'{name}.cnf').write_bytes(raw)
    (out / f'{name}.cert.json').write_text(json.dumps(cert))
    ok, why = V26.verify(out / f'{name}.cert.json')
    say(attempt='linear_modq3', result='certified' if ok else 'rejected', reason=why, route_cpu=round(time.process_time() - t0, 3))
    if ok:
        say(final='certified', route='linear_modq3', answer=False, sha256=cert['cnf_sha256'])
        return True
    for q in out.glob(f'{name}.*'):
        q.unlink()
    return False


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    if front(cnf_path, outdir, name):
        return
    import experiments.claude_k20_25_v7k52 as K25
    K25.worker(cnf_path, truth, outdir, name)


def run(scratch, work, aq6_work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_k20_22_replay_cpu as K22
    S = Path(scratch)
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    srcs = [(f"tseitin3_{r['n']}", S / 'z2011' / 'src' / f"{r['name']}.cnf") for r in json.loads(Path('experiments/results/z20-11-tseitin3-large/run.json').read_text())['rows']]
    srcs += [(f"tseitin3_{m['n']}_{m['seed']}", S / 'y2010' / 'certs' / f"{m['name']}.cnf") for m in json.loads(Path('experiments/results/y20-10-tseitin3-family/manifest.json').read_text())]
    rows = []
    for k, (nm, p) in enumerate(srcs):
        row = dict(name=nm)
        for a in (('v7k53', 'v7k52') if k % 2 == 0 else ('v7k52', 'v7k53')):
            tag = f'{nm}__{a}'
            r = AE6.call(ARMS[a], p, certs, tag)
            r.pop('pre_cpu', None)
            if r['result'] == 'certified':
                r['replay'], r['checker_cpu'], _ = K22.replay(certs, tag, verifier='verifier/verify_certificate_v26.py')
            row[a] = dict(load=round(os.getloadavg()[0], 1), **r)
        rows.append(row)
        print(json.dumps(row), flush=True)
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    (OUT / 'targets.json').write_text(json.dumps(dict(decided={a: sum(ok(r[a]) for r in rows) for a in ARMS}, rows=rows), indent=1))
    src = Path('experiments/claude_ar6_v7k24.py').read_text()
    src = src.replace("'v7k24'", "'v7k53'").replace("experiments/results/ar6-v7k24", "experiments/results/k20-26-v7k53/aq6")
    src = src.replace("ARMS = {'v7k53': 'experiments.claude_ar6_v7k24'", "ARMS = {'v7k53': 'experiments.claude_k20_26_v7k53'")
    src = src.replace("'v7k23': 'experiments.claude_x257_cdcl_first'", "'v7k52': 'experiments.claude_k20_25_v7k52'").replace("'v7k23'", "'v7k52'")
    src = src.replace("verifier/verify_certificate_v11.py", "verifier/verify_certificate_v26.py")
    g = {'__name__': 'ar6_for_k2026'}
    exec(compile(src, 'ar6_for_k2026', 'exec'), g)
    assert g['ARMS'] == {'v7k53': 'experiments.claude_k20_26_v7k53', 'v7k52': 'experiments.claude_k20_25_v7k52'}, g['ARMS']
    Path('experiments/results/k20-26-v7k53/aq6').mkdir(parents=True, exist_ok=True)
    g['run'](aq6_work)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        sys.path.insert(0, 'verifier')
        run(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        worker(*sys.argv[2:6])
