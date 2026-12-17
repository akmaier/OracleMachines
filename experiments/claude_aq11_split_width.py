"""AQ11: AP2 follow-up -- the per-case CPU distribution of Golomb m = 10 / L = 54 under the x_1..x_6 split (from AP2's run)
and the same with 8 split variables (x_1..x_8, 256 cases; solve only, V89 per case, 3,600 s budget for all cases): does
the wider split lower the total?
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aq11_split_width
Written by Opus (Claude Opus 5.5) for todo.md task AQ11.
"""
from collections import Counter
from itertools import product
import json
import os
from pathlib import Path
import statistics
import time

OUT = Path('experiments/results/aq11-split-width')
BUDGET = 3600.0


def summary(cpus):
    cpus = sorted(cpus)
    return dict(cases=len(cpus), total=round(sum(cpus), 1), max=max(cpus), median=round(statistics.median(cpus), 2),
                top5=cpus[-5:], over_10s=sum(c > 10 for c in cpus), under_1s=sum(c < 1 for c in cpus))


def main():
    import experiments.claude_al4_golomb as AL4
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    ap2 = json.loads(Path('experiments/results/ap2-golomb-split/run.json').read_text())
    six = summary([c['cpu'] for c in ap2['cases']])
    cnf = AL4.golomb(10, 54)
    sep = [p + 1 for p in range(1, 9)]
    rows, t_all = [], time.process_time()
    for bits in product((0, 1), repeat=len(sep)):
        sigma = [v if b else -v for v, b in zip(sep, bits)]
        left = BUDGET - (time.process_time() - t_all)
        if left <= 1:
            break
        t = time.process_time()
        try:
            r = V93.run_slice(lambda: V89.cdcl([list(c) for c in cnf] + [[l] for l in sigma], Counter()), left)
        except V93.Slice:
            r = None
        rows.append(dict(sigma=sigma, result=r[0] if r else 'timeout', cpu=round(time.process_time() - t, 2)))
        if not r or r[0] != 'UNSAT':
            break
    eight = summary([r['cpu'] for r in rows])
    eight['complete'] = len(rows) == 256 and all(r['result'] == 'UNSAT' for r in rows)
    out = dict(six=six, eight=eight, load=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(dict(out, eight_cases=rows), indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
