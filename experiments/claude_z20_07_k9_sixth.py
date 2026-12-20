"""Z20-07: does a sixth fixed label shrink K9's five-label leaves (Y20-15: mean 13.8 s / 6,226 lines per leaf, 6,048
leaves)? FROZEN HERE BEFORE ANY RUN.
Sub-split of a five-label leaf (i, j, k, lab, k2, lab2) by a sixth label lab3: one sub-leaf per vertex k3 not in
{i, j, k, k2} with the unit x(k3, lab3), plus one sub-leaf 'lab3 unused' with the units -x(v, lab3) for every vertex v --
an exhaustive case split (labels of a graceful labelling are distinct, so at most one vertex carries lab3), N - 4 + 1 = 6
sub-leaves. Two variants of lab3, mirrored by the complement symmetry l -> q - l between the two branches:
  A: lab3 = 2 (branch lab = 1) / q - 2 (branch lab = q - 1)      B: lab3 = 3 / q - 3.
Sample: the first 10 leaves of Y20-15's seeded 30-leaf sample (random.Random('y20-15')). Each sub-leaf: V89 on
AM10.graceful_graph(K9) + its units, 300 s cap, own process, three at a time. Per leaf: Y20-15's recorded CPU / lines vs
the sum over its sub-leaves, per variant. Projection: mean sum x 6,048 leaves.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_z20_07_k9_sixth
Written by Opus (Claude Opus 5.5) for todo.md task Z20-07.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/z20-07-k9-sixth')
N, CAP = 9, 300.0


def child(spec):
    import experiments.claude_am10_graceful_complete as AM10
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    nv, E = AM10.complete(N)
    cnf, x, y = AM10.graceful_graph(nv, E)
    units = [[x(v, l)] if pos else [-x(v, l)] for v, l, pos in json.loads(spec)]
    t = time.process_time()
    try:
        r = V93.run_slice(lambda: V89.cdcl([list(c) for c in cnf] + units, Counter()), CAP)
    except V93.Slice:
        r = None
    print(json.dumps(dict(result=r[0] if r else 'capped', cpu=round(time.process_time() - t, 2), lines=r and r[0] == 'UNSAT' and len(r[1]))), flush=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    q = N * (N - 1) // 2
    y15 = json.loads(Path('experiments/results/y20-15-k9-sample/run.json').read_text())['rows'][:10]
    jobs = []
    for li, r in enumerate(y15):
        i, j, k, lab, k2, lab2 = r['leaf']
        base = [(i, 0, True), (j, q, True), (k, lab, True), (k2, lab2, True)]
        for var, l3 in (('A', 2 if lab == 1 else q - 2), ('B', 3 if lab == 1 else q - 3)):
            rest = [v for v in range(N) if v not in (i, j, k, k2)]
            for k3 in rest:
                jobs.append((li, var, f'k3={k3}', base + [(k3, l3, True)]))
            jobs.append((li, var, 'unused', base + [(v, l3, False) for v in range(N)]))

    def one(job):
        li, var, case, units = job
        pr = subprocess.run([sys.executable, '-m', 'experiments.claude_z20_07_k9_sixth', 'child', json.dumps(units)], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        row = dict(leaf=li, variant=var, case=case, load=round(os.getloadavg()[0], 1), **(ev[-1] if ev else dict(result='error', err=pr.stderr[-200:])))
        print(json.dumps(row), flush=True)
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one, jobs))
    per = []
    for li, r in enumerate(y15):
        e = dict(leaf=r['leaf'], y20_15=dict(cpu=r['cpu'], lines=r['lines']))
        for var in 'AB':
            sub = [x for x in rows if x['leaf'] == li and x['variant'] == var]
            e[var] = dict(results=dict(Counter(x['result'] for x in sub)), cpu=round(sum(x['cpu'] for x in sub), 2),
                          lines=sum(x['lines'] or 0 for x in sub), max_sub_cpu=max(x['cpu'] for x in sub))
        per.append(e)
    s = dict(leaves=len(per), y20_15_cpu=round(sum(e['y20_15']['cpu'] for e in per), 2), y20_15_lines=sum(e['y20_15']['lines'] for e in per))
    for var in 'AB':
        s[var] = dict(cpu=round(sum(e[var]['cpu'] for e in per), 2), lines=sum(e[var]['lines'] for e in per),
                      all_unsat=all(set(e[var]['results']) == {'UNSAT'} for e in per),
                      projected_cpu=round(sum(e[var]['cpu'] for e in per) / len(per) * 6048), projected_lines=round(sum(e[var]['lines'] for e in per) / len(per) * 6048))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, per_leaf=per, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1:2] == ['child']:
        child(sys.argv[2])
    else:
        main()
