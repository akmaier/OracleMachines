"""Y20-11: do Golomb m = 12, L = 84's capped sparse depth-10 cases (W20-09: 13 capped -- 2 with 2 marks, all 11 with 0-1
marks) refute after a second split on positions 11-16? SAMPLED (full: 13 x 64 sub-cases at up to 600 s each).
Cases: from W20-09's cases.jsonl, the capped ones; chosen in a fixed way: the 0-mark case, the first two 1-mark cases
and the first 2-mark case in file order (4 parents). Per parent: the 64 sub-cases sigma + tau (tau over the marks at
positions 11..16, sep variables p + 1), 16 of them drawn with random.Random('y20-11:' + parent index); V89 on
AL4.golomb(12, 84) + all units, 600 s cap, own process, three at a time.
Reported per parent: refuted / capped among the 16, CPU distribution; projection to the 64 sub-cases and to the 13
parents (stated as an estimate from the sample).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_y20_11_golomb12_split2
Written by Opus (Claude Opus 5.5) for todo.md task Y20-11.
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

OUT = Path('experiments/results/y20-11-golomb12-split2')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in open('experiments/results/w20-09-golomb12-sparse/cases.jsonl')]
    capped = [r for r in rows if r['result'] == 'capped']
    by = {}
    for r in capped:
        by.setdefault(r['marks'], []).append(r)
    parents = by.get(0, [])[:1] + by.get(1, [])[:2] + by.get(2, [])[:1]
    sep2 = [p + 1 for p in range(11, 17)]
    jobs = []
    for pi, par in enumerate(parents):
        subs = [[v if b else -v for v, b in zip(sep2, bits)] for bits in product((0, 1), repeat=6)]
        for tau in random.Random(f'y20-11:{pi}').sample(subs, 16):
            jobs.append((pi, par['sigma'] + tau))

    def one(job):
        pi, sigma = job
        pr = subprocess.run([sys.executable, '-m', 'experiments.claude_v20_09_golomb12_sample', 'child', json.dumps(sigma)], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        row = dict(parent=pi, parent_marks=parents[pi]['marks'], sigma=sigma, load=round(os.getloadavg()[0], 1), **(ev[-1] if ev else dict(result='error', err=pr.stderr[-200:])))
        print(json.dumps(row), flush=True)
        return row
    with ThreadPoolExecutor(3) as ex:
        out = list(ex.map(one, jobs))
    summ = []
    for pi, par in enumerate(parents):
        rs = [r for r in out if r['parent'] == pi]
        cpus = [r['cpu'] for r in rs if r.get('cpu') is not None]
        summ.append(dict(parent=pi, marks=par['marks'], sigma=par['sigma'], results=dict(Counter(r['result'] for r in rs)),
                         cpu_median=round(statistics.median(cpus), 1), cpu_max=max(cpus), refuted_cpu_mean=round(statistics.mean([r['cpu'] for r in rs if r['result'] == 'UNSAT']), 1) if any(r['result'] == 'UNSAT' for r in rs) else None))
    (OUT / 'run.json').write_text(json.dumps(dict(capped_parents=len(capped), parents=summ, load_end=os.getloadavg(), rows=out), indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
