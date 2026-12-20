"""W20-09: Golomb m = 12, L = 84's 56 sparse depth-10 cases (at most 2 marks among positions 1..10; V20-09: 2-mark
median 320 s, 0-1 marks unsampled) -- refuted within 600 s, or capped (then needing a second split)?
(V20-09's module with the case selection changed from a seeded sample of 64 to all cases with <= 2 marks; the rest as
V20-09.)
Source: AL4.golomb(12, 84). Split as AR9: the marks at positions 1..10 (sep = [p + 1 for p in 1..10], 1,024 cases);
the cases shuffled with random.Random('v20-09') and the first 64 run, each by V89 on source + the case's units under a
600 s CPU slice (V93.run_slice) in its own process, three processes at a time. Reported: refuted / capped / SAT counts,
CPU distribution (median, max, under 1 s, over 60 s), and projections to all 1,024 cases: capped fraction, mean CPU,
and -- using U19-05's m = 11 ratios (1,014 / 10 refuted / capped at depth 10, then 639 / 1 at depth 16, 64 / 0 at depth
22; build 5.5 CPU h, 2.0M lines) -- whether a tree of comparable shape is plausible. Compared with AR9 (m = 11, L = 71:
median 0.19 s, 923 cases under 1 s, 10 capped).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_w20_09_golomb12_sparse
Written by Opus (Claude Opus 5.5) for todo.md task W20-09 (from V20-09's module).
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
import time

OUT = Path('experiments/results/w20-09-golomb12-sparse')
CAP, SAMPLE = 600.0, 64


def child(sigma):
    import experiments.claude_al4_golomb as AL4
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    sigma = json.loads(sigma)
    cnf = AL4.golomb(12, 84)
    t = time.process_time()
    try:
        r = V93.run_slice(lambda: V89.cdcl([list(c) for c in cnf] + [[l] for l in sigma], Counter()), CAP)
    except V93.Slice:
        r = None
    print(json.dumps(dict(result=r[0] if r else 'capped', cpu=round(time.process_time() - t, 2), lines=r and r[0] == 'UNSAT' and len(r[1]))), flush=True)


def main():
    import experiments.claude_al4_golomb as AL4
    OUT.mkdir(parents=True, exist_ok=True)
    cnf = AL4.golomb(12, 84)
    sep = [p + 1 for p in range(1, 11)]
    cases = [[v if b else -v for v, b in zip(sep, bits)] for bits in product((0, 1), repeat=len(sep))]
    cases = [c for c in cases if sum(l > 0 for l in c) <= 2]
    log = (OUT / 'cases.jsonl').open('w')

    def one(sigma):
        pr = subprocess.run([sys.executable, '-m', 'experiments.claude_w20_09_golomb12_sparse', 'child', json.dumps(sigma)], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        row = dict(sigma=sigma, marks=sum(l > 0 for l in sigma), load=round(os.getloadavg()[0], 1), **(ev[-1] if ev else dict(result='error', cpu=None, err=pr.stderr[-200:])))
        log.write(json.dumps(row) + '\n')
        log.flush()
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one, cases))
    cpus = [r['cpu'] for r in rows if r['cpu'] is not None]
    res = Counter(r['result'] for r in rows)
    s = dict(clauses=len(cnf), sample=len(rows), results=dict(res), median=round(statistics.median(cpus), 2), mean=round(statistics.mean(cpus), 1),
             max=max(cpus), under_1s=sum(c < 1 for c in cpus), over_60s=sum(c > 60 for c in cpus),
             capped_by_marks=dict(Counter(r['marks'] for r in rows if r['result'] == 'capped')),
             projected_capped=round(res.get('capped', 0) / len(rows) * 1024), projected_cpu_lower_bound=round(statistics.mean(cpus) * 1024),
             ar9_m11=dict(median=0.19, under_1s_share=round(923 / 1024, 3), capped=10), load=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1:2] == ['child']:
        child(sys.argv[2])
    else:
        main()
