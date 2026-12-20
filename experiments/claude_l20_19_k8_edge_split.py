"""L20-19: does Z20-24's edge-label split (difference q - 4: one sub-leaf per pair (a, a + d), OR_v x(v, a) and
OR_v x(v, a + d) added) also shrink K8's five-label leaves (U19-20: 1.93M lines over 3,360 cases)? FROZEN HERE BEFORE THE RUN.
Leaves: T19-02's case structure with N = 8 (q = 28): (i, j, k, lab, k2, lab2), 3,360 leaves; a seeded sample of 10
(random.Random('l20-19')). Per leaf: the five-label leaf alone (V89, own process, 300 s cap) and its edge split d = q - 4
(5 sub-leaves, same solver); lines / CPU per leaf and in total; projection to 3,360 leaves.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_l20_19_k8_edge_split
Written by Opus (Claude Opus 5.5) for todo.md task L20-19.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import time

OUT = Path('experiments/results/l20-19-k8-edge-split')
N, CAP = 8, 300.0


def child(spec):
    import experiments.claude_am10_graceful_complete as AM10
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    nv, E = AM10.complete(N)
    cnf, x, y = AM10.graceful_graph(nv, E)
    sp = json.loads(spec)
    units = [[x(v, l)] for v, l in sp['units']] + [[x(v, l) for v in range(N)] for l in sp['used']]
    t = time.process_time()
    try:
        r = V93.run_slice(lambda: V89.cdcl([list(c) for c in cnf] + units, Counter()), CAP)
    except V93.Slice:
        r = None
    print(json.dumps(dict(result=r[0] if r else 'capped', cpu=round(time.process_time() - t, 2), lines=r and r[0] == 'UNSAT' and len(r[1]))), flush=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    q = N * (N - 1) // 2
    leaves = [(i, j, k, lab, k2, lab2) for i in range(N) for j in range(N) if i != j for k in range(N) if k not in (i, j)
              for lab, lab2 in ((1, q - 2), (q - 1, 2)) for k2 in range(N) if k2 not in (i, j, k)]
    sample = random.Random('l20-19').sample(leaves, 10)
    jobs = []
    for li, (i, j, k, lab, k2, lab2) in enumerate(sample):
        base = [(i, 0), (j, q), (k, lab), (k2, lab2)]
        jobs.append((li, 'five', 'leaf', dict(units=base, used=[])))
        d = q - 4
        for a in range(0, q - d + 1):
            jobs.append((li, 'edge', f'a={a}', dict(units=base, used=[a, a + d])))

    def one(job):
        li, var, case, spec = job
        pr = subprocess.run([sys.executable, '-m', 'experiments.claude_l20_19_k8_edge_split', 'child', json.dumps(spec)], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        row = dict(leaf=li, variant=var, case=case, load=round(os.getloadavg()[0], 1), **(ev[-1] if ev else dict(result='error', err=pr.stderr[-200:])))
        print(json.dumps(row), flush=True)
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one, jobs))
    s = {}
    for var in ('five', 'edge'):
        rs = [r for r in rows if r['variant'] == var]
        s[var] = dict(results=dict(Counter(r['result'] for r in rs)), cpu=round(sum(r['cpu'] for r in rs), 2), lines=sum(r['lines'] or 0 for r in rs),
                      projected_lines=round(sum(r['lines'] or 0 for r in rs) / 10 * len(leaves)), projected_cpu=round(sum(r['cpu'] for r in rs) / 10 * len(leaves)))
    (OUT / 'run.json').write_text(json.dumps(dict(leaves=len(leaves), sample=[list(x) for x in sample], summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1:2] == ['child']:
        child(sys.argv[2])
    else:
        main()
