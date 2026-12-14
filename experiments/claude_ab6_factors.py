"""AB6: separate CPU contention, Python build and hash ordering on AA2's X127 inputs, with deterministic work recorded.

AA2: on this host the six renamed X127 transforms (H2 / H3, k = 3, n = 32, transforms 0-2) time out under v7j's 10 s
clock (route CPU ~11 s) while the reviewer's host (macOS arm64, Python 3.14.5) certified them in 5.3-6.1 s; hash seed and
load did not change the clocked verdict. Here every factor that can be changed on this host is changed one at a time,
with the clock lifted (v7j worker code unchanged, LIMIT = 60 via AB5's wrapper), so that the deterministic work (route,
certificate SHA-256 and size) is seen next to CPU:
  base      CPython 3.15.1 (the venv interpreter, networkx and z3 installed), PYTHONHASHSEED = 0, no extra load; 3 repeats
  build     CPython 3.13.16 and 3.12.15 (same host, same seed, no load), 3 repeats each. Pure-Python networkx is shared
            from the scratch venv; z3 (a compiled extension, not available for those builds) is replaced by a stub that
            logs 'Z3STUB' and raises if it is ever used. Stub control: CPython 3.15.1 with the same stub, 1 repeat
  hash      CPython 3.15.1, PYTHONHASHSEED = 1, 2 (1 repeat each)
  load      CPython 3.15.1, seed 0, with 10 and with 20 CPU-bound spinner processes running (host: 10 physical / 20
            logical cores): contention as the available proxy for CPU speed (2 repeats at 10, 1 at 20)
Not separable here: CPU architecture (this host is x86_64 only) - so the reviewer's host differs from this one in
architecture, OS build and interpreter at once; the build factor measured here bounds the interpreter's share.
Cache control (matched, new): X152's class-proof transport. The base sibling's class proofs (H2 / H3 base bytes, solved
once without the clock) are transported to the six renamed transforms and the certificate is verified by v4 on each
transform's bytes; reported per transform: verified, stage CPU, total vs the v7j route's CPU.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ab6_factors X127PANEL WORK
Written by Opus (Claude Opus 5.5) for todo.md task AB6.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/ab6-factors')
IDS = ['H2_k3_n32_unsat_0', 'H2_k3_n32_unsat_1', 'H2_k3_n32_unsat_2', 'H2_k3_n32_unsat_base',
       'H3_k3_n32_unsat_0', 'H3_k3_n32_unsat_1', 'H3_k3_n32_unsat_2', 'H3_k3_n32_unsat_base']
PY = {'3.15': sys.executable,                             # the scratch venv on CPython 3.15.1 (networkx, z3)
       '3.13': '/usr/local/bin/python3.13', '3.12': '/usr/local/bin/python3.12'}
STUB = "import sys\n\ndef __getattr__(name):\n    sys.stderr.write('Z3STUB used ' + name + '\\n')\n    raise RuntimeError('z3 stub: ' + name)\n"


def run_one(py, extra_path, cnf, d, name, seed):
    for p in Path(d).glob(f'{name}.*'):
        p.unlink()
    e = dict(os.environ, PYTHONHASHSEED=str(seed), PYTHONPATH=os.pathsep.join([os.getcwd()] + extra_path))
    t0 = time.time()
    pr = subprocess.run([py, '-W', 'ignore', '-m', 'experiments.claude_ab5_source_02582', 'uncapped', 'experiments.claude_x125_policy_v7i',
                         str(cnf), 'None', str(d), name], capture_output=True, text=True, env=e)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((x for x in ev if 'final' in x), None)
    r = dict(result=fin['final'] if fin else 'error', route=fin.get('route') if fin else None, cpu=fin['cpu'] if fin else None,
             wall=round(time.time() - t0, 2), stub_used='Z3STUB' in pr.stderr, load=round(os.getloadavg()[0], 2),
             stages=[(x.get('attempt'), x.get('result'), x.get('route_cpu')) for x in ev if 'attempt' in x],
             err=None if fin else pr.stderr[-200:])
    c = Path(d) / f'{name}.cert.json'
    if c.exists():
        r['cert_sha256'] = hashlib.sha256(c.read_bytes()).hexdigest()
        r['cert_bytes'] = c.stat().st_size
    return r


def spinners(k):
    return [subprocess.Popen([sys.executable, '-c', 'while True: pass']) for _ in range(k)]


def main(panel, work):
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    stub = work / 'stub'
    stub.mkdir(exist_ok=True)
    (stub / 'z3.py').write_text(STUB)
    pure = work / 'pure'
    pure.mkdir(exist_ok=True)
    nx = Path(subprocess.run([PY['3.15'], '-c', 'import networkx, os; print(os.path.dirname(networkx.__file__))'], capture_output=True, text=True).stdout.strip())
    if not (pure / 'networkx').exists():
        (pure / 'networkx').symlink_to(nx)
    ledger = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/x127-third-holdout/run.jsonl')}
    conds = [('base', '3.15', [], 0, 0, 3), ('build', '3.13', [str(pure), str(stub)], 0, 0, 3), ('build', '3.12', [str(pure), str(stub)], 0, 0, 3),
             ('stub_control', '3.15', [str(stub)], 0, 0, 1), ('hash', '3.15', [], 1, 0, 1), ('hash', '3.15', [], 2, 0, 1),
             ('load', '3.15', [], 0, 10, 2), ('load', '3.15', [], 0, 20, 1)]
    vers = {k: subprocess.run([v, '-c', 'import sys, platform; print(sys.version.split()[0], platform.python_build()[1])'], capture_output=True, text=True).stdout.strip() for k, v in PY.items()}
    rows = []
    for factor, ver, extra, seed, load, reps in conds:
        sp = spinners(load) if load else []
        try:
            time.sleep(2 if load else 0)
            for rep in range(reps):
                for sid in IDS:
                    p = Path(panel) / 'src' / f'{sid}.cnf'
                    assert hashlib.sha256(p.read_bytes()).hexdigest() == ledger[sid]['sha256'], sid
                    r = dict(id=sid, factor=factor, python=ver, seed=seed, spinners=load, rep=rep,
                             **run_one(PY[ver], extra, p, certs, f'{sid}_{factor}_{ver}_{seed}_{load}_{rep}', seed))
                    rows.append(r)
                    print(json.dumps({k: v for k, v in r.items() if k != 'stages'}), flush=True)
        finally:
            for s in sp:
                s.kill()
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    # cache control: X152 base -> transport
    import experiments.claude_x152_class_proof_transport as X152
    tr = []
    for H in ('H2', 'H3'):
        bj = work / f'{H}_base.json'
        pr = subprocess.run([PY['3.15'], '-W', 'ignore', '-m', 'experiments.claude_x152_class_proof_transport', 'base',
                             str(Path(panel) / 'src' / f'{H}_k3_n32_unsat_base.cnf'), str(bj)], capture_output=True, text=True)
        b = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        store = json.loads(bj.read_text()) if bj.exists() else {'classes': {}}
        for i in range(3):
            pr = subprocess.run([PY['3.15'], '-W', 'ignore', '-m', 'experiments.claude_x152_class_proof_transport', 'transport',
                                 str(Path(panel) / 'src' / f'{H}_k3_n32_unsat_{i}.cnf'), str(bj), str(certs)], capture_output=True, text=True)
            ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
            tr.append(dict(id=f'{H}_k3_n32_unsat_{i}', base=b[-1] if b else None, base_class_cdcl_trim=[(c['cdcl_cpu'], c['trim_cpu']) for c in store['classes'].values()],
                           **(ev[-1] if ev else dict(result='error', stderr=pr.stderr[-200:]))))
            print(json.dumps(tr[-1]), flush=True)
    (OUT / 'cache_control.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in tr))
    summ = {}
    for factor, ver, extra, seed, load, reps in conds:
        key = f'{factor}:{ver}:seed{seed}:spin{load}'
        rs = [r for r in rows if r['factor'] == factor and r['python'] == ver and r['seed'] == seed and r['spinners'] == load]
        summ[key] = {sid: dict(results=sorted({r['result'] for r in rs if r['id'] == sid}), routes=sorted({str(r['route']) for r in rs if r['id'] == sid}),
                               cpu=[r['cpu'] for r in rs if r['id'] == sid], certs=sorted({(r.get('cert_sha256') or '')[:12] for r in rs if r['id'] == sid}),
                               stub_used=any(r['stub_used'] for r in rs if r['id'] == sid)) for sid in IDS}
    base_cert = {sid: summ['base:3.15:seed0:spin0'][sid]['certs'] for sid in IDS}
    same_cert = {k: all(v[sid]['certs'] == base_cert[sid] for sid in IDS) for k, v in summ.items()}
    med = lambda xs: sorted(x for x in xs if x is not None)[len([x for x in xs if x is not None]) // 2] if any(x is not None for x in xs) else None
    ratio = {k: {sid: (round(med(v[sid]['cpu']) / med(summ['base:3.15:seed0:spin0'][sid]['cpu']), 3) if med(v[sid]['cpu']) else None) for sid in IDS} for k, v in summ.items()}
    (OUT / 'run.json').write_text(json.dumps(dict(interpreters=vers, conditions=summ, same_certificate_as_base=same_cert, cpu_ratio_to_base=ratio,
                                                  cache_control=tr), indent=1))
    print(json.dumps(dict(same_cert=same_cert, ratio=ratio), indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:3])
