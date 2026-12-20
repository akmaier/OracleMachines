"""W20-10: why is 02401's hall_csp decision unstable at low load (R19-02: v7k23 1 / 4 at load 6.7-7.5)?
Finding (from reading the code, before this run): v7k23's hall route is X247's v7k21b portfolio -- X230.solve for 2.5 s,
then X241.solve_wdeg until 6.5 s after the route started -- and both share ONE random.Random seeded by the source hash
(X236). X230's search is deterministic for a fixed seed (W20-10 probe: same nodes / restarts under PYTHONHASHSEED 1, 2,
3; its node count only scales with CPU speed), so the number of rng.shuffle calls it makes before its 2.5 s slice ends
-- and therefore the rng state solve_wdeg starts from -- depends on CPU speed. solve_wdeg's search path, and whether
it finds a model before 6.5 s, varies from run to run.
Measured here, on W6's 02401 (R19-02's bytes), each in its own process:
  shared   the portfolio as in v7k23 (shared rng), 5 runs: X230's nodes at the handoff, rng state hash at the handoff,
           solve_wdeg's result / CPU
  fixed    the same portfolio with solve_wdeg given its own fresh random.Random(f'x241:{h}') (deterministic), 5 runs
  worker   v7k23's full worker (claude_x257_cdcl_first) with the fixed portfolio patched in, 5 calls (AE6-style 10 s
           clock), verdict / route / CPU, models checked by verify_model
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_w20_10_hallcsp_rng CNF WORK
Written by Opus (Claude Opus 5.5) for todo.md task W20-10.
"""
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import time

OUT = Path('experiments/results/w20-10-hallcsp-rng')


def portfolio_child(path, mode):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_x151_matching_search as X151
    import experiments.claude_x230_hall_csp as X230
    import experiments.claude_x241_csp_wdeg as X241
    raw = Path(path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    edge, noise, n = X151.recognize(cnf)
    rng = random.Random(f'x236:{h}')
    t0 = time.process_time()
    D, st = X230.solve(edge, noise, n, rng, t0 + 2.5)
    out = dict(mode=mode, x230=('model' if D not in (None, 'UNSAT') else str(D)), x230_nodes=st['nodes'],
               rng_state=hashlib.sha256(repr(rng.getstate()).encode()).hexdigest()[:12])
    if D is None:
        r2 = rng if mode == 'shared' else random.Random(f'x241:{h}')
        t1 = time.process_time()
        D2, st2 = X241.solve_wdeg(edge, noise, n, r2, t0 + 6.5)
        out.update(wdeg=('model' if D2 not in (None, 'UNSAT') else str(D2)), wdeg_cpu=round(time.process_time() - t1, 2), wdeg_nodes=st2['nodes'])
    out['cpu'] = round(time.process_time() - t0, 2)
    print(json.dumps(out), flush=True)


def worker_fixed(cnf_path, truth, outdir, name):
    """v7k23's worker with the hall portfolio's second solver on its own rng."""
    import experiments.claude_x230_hall_csp as X230
    import experiments.claude_x241_csp_wdeg as X241
    import experiments.claude_x247_v7k21 as X247
    orig = X241.solve_wdeg
    h = hashlib.sha256(Path(cnf_path).read_bytes()).hexdigest()
    X241.solve_wdeg = lambda edge, noise, n, rng, deadline: orig(edge, noise, n, random.Random(f'x241:{h}'), deadline)
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def main(cnf, work):
    sys.path.insert(0, 'verifier')
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    res = dict(load_start=os.getloadavg(), shared=[], fixed=[], worker=[])
    for mode in ('shared', 'fixed'):
        for _ in range(5):
            pr = subprocess.run([sys.executable, '-m', 'experiments.claude_w20_10_hallcsp_rng', 'child', cnf, mode], capture_output=True, text=True)
            ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
            res[mode].append(ev[-1] if ev else dict(error=pr.stderr[-200:]))
            print(json.dumps(res[mode][-1]), flush=True)
    for j in range(5):
        tag = f'w{j}'
        r = AE6.call('experiments.claude_w20_10_hallcsp_rng', Path(cnf), work, tag)
        r.pop('pre_cpu', None)
        if r['result'] == 'certified':
            r['replay'] = R.replay(work, tag, verifier='verifier/verify_certificate_v11.py')
        r['load'] = round(os.getloadavg()[0], 2)
        res['worker'].append(r)
        print(json.dumps(r), flush=True)
    res['load_end'] = os.getloadavg()
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'child':
        portfolio_child(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'one':
        sys.path.insert(0, 'verifier')
        worker_fixed(*sys.argv[2:6])
    else:
        main(sys.argv[1], sys.argv[2])
