"""AR9: Golomb m = 11, L = 71 (AO7: monolithic V89 > 3,600 s) split on the marks at positions 1..10 (1,024 cases), solve
only: V89 per case (source + the case's units) with a 600 s cap per case and a 4 h CPU budget for the whole run; cases
in a seeded order (random.Random('ar9')) so that an interrupted run samples the whole split evenly. Reported: per-case
CPU distribution, refuted / capped / unreached cases, and the total extrapolated from the sample if the budget ends
first (mean case CPU x 1,024, capped cases counted at their cap as a lower bound).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ar9_golomb11_split
Written by Opus (Claude Opus 5.5) for todo.md task AR9.
"""
from collections import Counter
from itertools import product
import json
import os
from pathlib import Path
import random
import statistics
import time

OUT = Path('experiments/results/ar9-golomb11-split')
CAP, BUDGET = 600.0, 4 * 3600.0


def main():
    import experiments.claude_al4_golomb as AL4
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    cnf = AL4.golomb(11, 71)
    sep = [p + 1 for p in range(1, 11)]
    cases = [[v if b else -v for v, b in zip(sep, bits)] for bits in product((0, 1), repeat=len(sep))]
    random.Random('ar9').shuffle(cases)
    rows, t_all = [], time.process_time()
    log = (OUT / 'cases.jsonl').open('w')
    for sigma in cases:
        left = BUDGET - (time.process_time() - t_all)
        if left <= 1:
            break
        t = time.process_time()
        try:
            r = V93.run_slice(lambda: V89.cdcl([list(c) for c in cnf] + [[l] for l in sigma], Counter()), min(CAP, left))
        except V93.Slice:
            r = None
        row = dict(sigma=sigma, result=r[0] if r else 'capped', cpu=round(time.process_time() - t, 2))
        rows.append(row)
        log.write(json.dumps(row) + '\n')
        log.flush()
        if r and r[0] == 'SAT':
            break
    cpus = [r['cpu'] for r in rows]
    done = Counter(r['result'] for r in rows)
    s = dict(clauses=len(cnf), cases_total=len(cases), cases_run=len(rows), results=dict(done),
             total_cpu=round(sum(cpus), 1), median=round(statistics.median(cpus), 2) if cpus else None, max=max(cpus, default=None),
             over_60s=sum(c > 60 for c in cpus), under_1s=sum(c < 1 for c in cpus),
             extrapolated_total_lower_bound=round(statistics.mean(cpus) * len(cases), 0) if cpus else None, load=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
