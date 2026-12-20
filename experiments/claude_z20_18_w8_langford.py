"""Z20-18: does the union's w8 route scale linearly on Langford UNSAT (Y20-12: V89 refutes none of n = 33-38 in 60 s;
V20-21: w8 decides n = 33 in 4.66 s under v7k23)?
w8 alone (experiments.claude_w8_blind_modular.route, as X1.decide calls it), 60 s CPU slice, each source in its own
process, on the frozen blinded UNSAT Langford sources n = 25, 26, 29, 30 (U19-17's manifest / bytes) and n = 33, 34, 37,
38 (V20-20's). Reported: verdict, the step w8 used, CPU, clauses; a linear fit of CPU against clauses.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_z20_18_w8_langford SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task Z20-18.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/z20-18-w8-langford')


def child(path):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_w8_blind_modular as W8
    cnf = [tuple(c) for c in VM.read_dimacs(Path(path).read_bytes())]
    from collections import Counter
    work = Counter()
    t = time.process_time()
    try:
        ans, model = V93.run_slice(lambda: W8.route(cnf, work), 60.0)
    except V93.Slice:
        ans = 'timeout'
    step = next((k[8:] for k in work if k.startswith('step_w8_')), None)
    print(json.dumps(dict(answer=str(ans), step=step, cpu=round(time.process_time() - t, 2))), flush=True)


def main(scratch):
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for res, d in (('u19-17-langford', 'u1917'), ('v20-20-langford', 'v2020')):
        for m in json.loads(Path(f'experiments/results/{res}/manifest.json').read_text()):
            if m['truth']:
                continue
            p = Path(scratch) / d / 'src' / f"{m['name']}.cnf"
            pr = subprocess.run([sys.executable, '-m', 'experiments.claude_z20_18_w8_langford', 'child', str(p)], capture_output=True, text=True)
            ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
            rows.append(dict(n=m['n'], clauses=m['n_clauses'], load=round(os.getloadavg()[0], 1), **(ev[-1] if ev else dict(error=pr.stderr[-300:]))))
            print(json.dumps(rows[-1]), flush=True)
    rows.sort(key=lambda r: r['n'])
    pts = [(r['clauses'], r['cpu']) for r in rows if r.get('cpu') is not None and r.get('answer') not in ('timeout', 'None')]
    fit = None
    if len(pts) >= 2:
        mx = sum(x for x, _ in pts) / len(pts)
        my = sum(y for _, y in pts) / len(pts)
        b = sum((x - mx) * (y - my) for x, y in pts) / sum((x - mx) ** 2 for x, _ in pts)
        fit = dict(seconds_per_100k_clauses=round(b * 1e5, 3), intercept=round(my - b * mx, 3))
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, fit=fit, load_end=os.getloadavg()), indent=1))
    print(json.dumps(dict(fit=fit), indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'child':
        child(sys.argv[2])
    else:
        main(sys.argv[1])
