"""Y20-15: how far does the five-label split (AO2 K6, T19-02 K7, U19-20 K8) scale? Graceful K9 (q = 36) projected from a
seeded sample of leaf cases.
T19-02's case structure (N = 9): leaves (i, j, k, lab, k2) with i != j the vertices labelled 0 and q, k (not i, j)
labelled lab in {1, q - 1}, k2 (not i, j, k) labelled lab2 = q - 2 (lab = 1) or 2 (lab = q - 1); leaf count
N (N-1) (N-2) * 2 * (N-3) = 6,048. A seeded sample (random.Random('y20-15')) of 30 leaves, each V89 on
AM10.graceful_graph(K9) + the four units, 300 s cap, three processes at a time. Reported: per-leaf verdict / CPU /
proof lines, and the projection (mean x leaves; lemma / cover lines as T19-02's formula) next to K6 (AO2), K7 (T19-02)
and K8 (U19-20's build so far).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_y20_15_k9_sample
Written by Opus (Claude Opus 5.5) for todo.md task Y20-15.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import sys
import time

OUT = Path('experiments/results/y20-15-k9-sample')
N, CAP, SAMPLE = 9, 300.0, 30


def child(units):
    import experiments.claude_am10_graceful_complete as AM10
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    nv, E = AM10.complete(N)
    cnf, x, y = AM10.graceful_graph(nv, E)
    q = len(E)
    i, j, k, lab, k2, lab2 = json.loads(units)
    us = [[x(i, 0)], [x(j, q)], [x(k, lab)], [x(k2, lab2)]]
    t = time.process_time()
    try:
        r = V93.run_slice(lambda: V89.cdcl([list(c) for c in cnf] + us, Counter()), CAP)
    except V93.Slice:
        r = None
    print(json.dumps(dict(result=r[0] if r else 'capped', cpu=round(time.process_time() - t, 2), lines=r and r[0] == 'UNSAT' and len(r[1]), clauses=len(cnf))), flush=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    q = N * (N - 1) // 2
    leaves = [(i, j, k, lab, k2, lab2) for i in range(N) for j in range(N) if i != j for k in range(N) if k not in (i, j)
              for lab, lab2 in ((1, q - 2), (q - 1, 2)) for k2 in range(N) if k2 not in (i, j, k)]
    rng = random.Random('y20-15')
    sample = rng.sample(leaves, SAMPLE)

    def one(lf):
        pr = subprocess.run([sys.executable, '-m', 'experiments.claude_y20_15_k9_sample', 'child', json.dumps(lf)], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        row = dict(leaf=lf, load=round(os.getloadavg()[0], 1), **(ev[-1] if ev else dict(result='error', err=pr.stderr[-200:])))
        print(json.dumps(row), flush=True)
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one, sample))
    cpus = [r['cpu'] for r in rows if r.get('cpu') is not None]
    lines = [r['lines'] for r in rows if r.get('lines')]
    s = dict(N=N, q=q, leaves=len(leaves), sample=len(rows), results=dict(Counter(r['result'] for r in rows)),
             cpu_median=round(statistics.median(cpus), 2), cpu_mean=round(statistics.mean(cpus), 2), cpu_max=max(cpus),
             lines_mean=round(statistics.mean(lines), 1) if lines else None, lines_max=max(lines) if lines else None,
             projected_case_cpu=round(statistics.mean(cpus) * len(leaves)), projected_case_lines=round(statistics.mean(lines) * len(leaves)) if lines else None,
             load_end=os.getloadavg(), rows=rows)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    if sys.argv[1:2] == ['child']:
        child(sys.argv[2])
    else:
        main()
