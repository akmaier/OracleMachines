"""L20-18: a second edge level for K9 (Z20-24: splitting the five-label leaves on difference q - 4 gives 8,997 lines /
22.4 s on 10 leaves): every q - 4 sub-leaf (a, a + q - 4) is split again on difference q - 5 (one sub-sub-leaf per pair
(b, b + q - 5), b = 0..5, both labels used). FROZEN HERE BEFORE THE RUN.
Same 10 leaves as Z20-24 / Z20-07 (the first 10 of Y20-15's sample); V89 per sub-sub-leaf (Z20-07's child with the 'used'
clause lists), own process, 300 s cap, three at a time. Totals compared with Z20-24's one-level split and Y20-15.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_l20_18_k9_edge2
Written by Opus (Claude Opus 5.5) for todo.md task L20-18 (from Z20-24's module).
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/l20-18-k9-edge2')
N, CAP = 9, 300.0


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
    y15 = json.loads(Path('experiments/results/y20-15-k9-sample/run.json').read_text())['rows'][:10]
    jobs = []
    for li, r in enumerate(y15):
        i, j, k, lab, k2, lab2 = r['leaf']
        base = [(i, 0), (j, q), (k, lab), (k2, lab2)]
        d1, d2 = q - 4, q - 5
        for a in range(0, q - d1 + 1):
            for b2 in range(0, q - d2 + 1):
                jobs.append((li, 'A', f'a={a},b={b2}', dict(units=base, used=[a, a + d1, b2, b2 + d2])))

    def one(job):
        li, var, case, units = job
        pr = subprocess.run([sys.executable, '-m', 'experiments.claude_l20_18_k9_edge2', 'child', json.dumps(units)], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        row = dict(leaf=li, variant=var, case=case, load=round(os.getloadavg()[0], 1), **(ev[-1] if ev else dict(result='error', err=pr.stderr[-200:])))
        print(json.dumps(row), flush=True)
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one, jobs))
    per = []
    for li, r in enumerate(y15):
        e = dict(leaf=r['leaf'], y20_15=dict(cpu=r['cpu'], lines=r['lines']))
        for var in 'A':
            sub = [x for x in rows if x['leaf'] == li and x['variant'] == var]
            e[var] = dict(results=dict(Counter(x['result'] for x in sub)), cpu=round(sum(x['cpu'] for x in sub), 2),
                          lines=sum(x['lines'] or 0 for x in sub), max_sub_cpu=max(x['cpu'] for x in sub))
        per.append(e)
    s = dict(leaves=len(per), y20_15_cpu=round(sum(e['y20_15']['cpu'] for e in per), 2), y20_15_lines=sum(e['y20_15']['lines'] for e in per))
    for var in 'A':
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
