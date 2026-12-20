"""Y20-12: is the Langford UNSAT miss also a clock margin (V20-21: w8 decides n = 33 in 4.66 s, n = 34, 37, 38 time out
under v7k23)? V89 alone, 60 s CPU slice, on V20-20's frozen blinded n = 33, 34, 37, 38 sources (manifest
experiments/results/v20-20-langford/manifest.json, bytes in WORK/src), each in its own process; UNSAT proofs checked by
verify_rup_array on the bytes. (W20-12's module with the n set, OUT and the UNSAT check changed.)
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_y20_12_langford_unsat V2020_WORK
Written by Opus (Claude Opus 5.5) for todo.md task Y20-12 (from W20-12's module).
"""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/y20-12-langford-unsat')


def child(path):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    raw = Path(path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    t = time.process_time()
    try:
        r = V93.run_slice(lambda: V89.cdcl([list(c) for c in cnf], Counter()), 60.0)
    except V93.Slice:
        r = None
    out = dict(v89=r[0] if r else 'timeout', cpu=round(time.process_time() - t, 2))
    if r and r[0] == 'UNSAT':
        import verify_rup_array as VRA
        proof = [list(c) for c in r[1]]
        t = time.process_time()
        ok, why, _ = VRA.check_rup(cnf, proof if proof and proof[-1] == [] else proof + [[]])
        out.update(lines=len(proof), rup_ok=bool(ok), rup_reason=why, check_cpu=round(time.process_time() - t, 2))
    if r and r[0] == 'SAT':
        model = dict(r[1]) if not isinstance(r[1], dict) else r[1]
        val = {abs(l): (l > 0) for l in model} if not isinstance(model, dict) else model
        out['model_ok'] = all(any(val.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
    print(json.dumps(out), flush=True)


def main(work):
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for m in json.loads(Path('experiments/results/v20-20-langford/manifest.json').read_text()):
        if m['n'] not in (33, 34, 37, 38):
            continue
        p = Path(work) / 'src' / f"{m['name']}.cnf"
        assert hashlib.sha256(p.read_bytes()).hexdigest() == m['sha256']
        pr = subprocess.run([sys.executable, '-m', 'experiments.claude_y20_12_langford_unsat', 'child', str(p)], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        rows.append(dict(n=m['n'], truth=m['truth'], clauses=m['n_clauses'], load=round(os.getloadavg()[0], 1), **(ev[-1] if ev else dict(error=pr.stderr[-300:]))))
        print(json.dumps(rows[-1]), flush=True)
    (OUT / 'run.json').write_text(json.dumps(rows, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'child':
        child(sys.argv[2])
    else:
        main(sys.argv[1])
