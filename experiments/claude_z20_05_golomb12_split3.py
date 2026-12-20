"""Z20-05: do Y20-11's capped depth-16 Golomb m = 12, L = 84 sub-cases refute after a third split on positions 17-22?
SAMPLED. FROZEN HERE BEFORE ANY RUN.
Cases: every sub-case Y20-11 recorded as capped (experiments/results/y20-11-golomb12-split2/run.json rows with result
'capped': 3 -- two under the 0-mark parent, one under a 1-mark parent). Per capped case: the 64 sub-cases sigma + tau
(tau over the marks at positions 17..22, sep variables p + 1), 12 of them drawn with random.Random('z20-05:' + index);
V89 on AL4.golomb(12, 84) + all units (V20-09's child, 600 s cap), own process, three at a time.
Reported per capped case: refuted / capped among the 12, CPU / lines; projection to its 64 sub-cases; and an updated
projection of the full certificate combining W20-09 (depth 10), Y20-11 (depth 16) and this sample (stated as an
estimate from samples).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_z20_05_golomb12_split3
Written by Opus (Claude Opus 5.5) for todo.md task Z20-05.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import sys

OUT = Path('experiments/results/z20-05-golomb12-split3')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    y11 = json.loads(Path('experiments/results/y20-11-golomb12-split2/run.json').read_text())['rows']
    capped = [r for r in y11 if r['result'] == 'capped']
    sep3 = [p + 1 for p in range(17, 23)]
    jobs = []
    for ci, c in enumerate(capped):
        subs = [[v if b else -v for v, b in zip(sep3, bits)] for bits in product((0, 1), repeat=6)]
        for tau in random.Random(f'z20-05:{ci}').sample(subs, 12):
            jobs.append((ci, c['sigma'] + tau))

    def one(job):
        ci, sigma = job
        pr = subprocess.run([sys.executable, '-m', 'experiments.claude_v20_09_golomb12_sample', 'child', json.dumps(sigma)], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        row = dict(case=ci, sigma=sigma, load=round(os.getloadavg()[0], 1), **(ev[-1] if ev else dict(result='error', err=pr.stderr[-200:])))
        print(json.dumps(row), flush=True)
        return row
    with ThreadPoolExecutor(3) as ex:
        out = list(ex.map(one, jobs))
    summ = []
    for ci, c in enumerate(capped):
        rs = [r for r in out if r['case'] == ci]
        un = [r for r in rs if r['result'] == 'UNSAT']
        summ.append(dict(case=ci, parent=c['parent'], sigma=c['sigma'], results=dict(Counter(r['result'] for r in rs)),
                         cpu_median=round(statistics.median([r['cpu'] for r in rs]), 1), cpu_max=max(r['cpu'] for r in rs),
                         refuted_cpu_mean=round(statistics.mean([r['cpu'] for r in un]), 1) if un else None,
                         refuted_lines_mean=round(statistics.mean([r['lines'] for r in un])) if un else None,
                         projected_64=dict(cpu=round(statistics.mean([r['cpu'] for r in rs]) * 64), lines=round(statistics.mean([r['lines'] or 0 for r in un]) * 64) if un else None)))
    (OUT / 'run.json').write_text(json.dumps(dict(capped_cases=len(capped), cases=summ, load_end=os.getloadavg(), rows=out), indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
