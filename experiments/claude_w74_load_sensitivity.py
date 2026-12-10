"""W74: load sensitivity of budget-edge decisions (negative control).

Inputs (seed 74074, from W34's frozen run): 60 rows W34 decided with
recorded CPU in [7, 10] s ('edge') and 60 rows decided in under 2 s
('fast'). Each is run through W34's frozen route (manifest hashes checked)
under trial() at 10 CPU s, in-process, 3 repeats, at three load levels:
1, 6 and 12 concurrent jobs = the measured process plus 0, 5 or 11
synthetic CPU-burning processes (busy loops) started before and stopped
after the level. The machine has 10 physical / 20 logical cores and an
outside load of about 5 (other sessions), recorded with each level.
Reported per load level and group: decided, decision flips against W34's
recorded decision and between repeats, CPU inflation (median ratio of
trial CPU to W34's recorded CPU), wall / CPU.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_w74_load_sensitivity
Written by Opus (Claude Opus 5.5) for todo.md task W74.
"""
from collections import Counter
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import sys
import time

OUT = Path('experiments/results/w74-load-sensitivity')
LEVELS = (1, 6, 12)
REPEATS = 3


def main():
    import experiments.claude_u1_union as U
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_w34_freeze as W34
    man = json.loads(W34.MANIFEST.read_text())
    for f, h in man['route_files'].items():
        assert U.file_hash(f) == h, f'{f} changed after freezing'
    OUT.mkdir(parents=True, exist_ok=True)
    rec = [json.loads(l) for l in open('experiments/results/w34-freeze/run.jsonl')]
    rng = random.Random(74074)
    edge = rng.sample([i for i, r in enumerate(rec) if r['w34'] and 7 <= r['w34_cpu'] <= 10], 60)
    fast = rng.sample([i for i, r in enumerate(rec) if r['w34'] and r['w34_cpu'] < 2], 60)
    want = {i: 'edge' for i in edge} | {i: 'fast' for i in fast}
    items = {}
    for i, (s, p, n, raw, t) in enumerate(W34.items()):
        if i in want:
            assert (s, n) == (rec[i]['source'], rec[i]['name'])
            items[i] = ([tuple(c) for c in raw], t)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for level in LEVELS:
            burners = [subprocess.Popen([sys.executable, '-c', 'while True: pass']) for _ in range(level - 1)]
            time.sleep(2)
            outside = os.getloadavg()[0]
            try:
                for rep in range(REPEATS):
                    for i in sorted(want):
                        cnf, truth = items[i]
                        w0 = time.time()
                        try:
                            t = V89.safe_trial(cnf, truth if truth is not None else False, W34.route)
                        except V93.Slice:
                            t = dict(answer=None, status='race', cpu_seconds=10.0)
                        row = dict(level=level, repeat=rep, index=i, group=want[i], name=rec[i]['name'],
                                   decided=t['answer'] is not None, status=t['status'], cpu=round(t['cpu_seconds'], 3),
                                   wall=round(time.time() - w0, 3), recorded_cpu=rec[i]['w34_cpu'], loadavg=round(outside, 2))
                        rows.append(row)
                        log.write(json.dumps(row) + '\n')
                        log.flush()
            finally:
                for b in burners:
                    b.kill()
                for b in burners:
                    b.wait()
            print(json.dumps(dict(level=level, done=sum(r['level'] == level for r in rows), loadavg=outside)), flush=True)
    s = {}
    for level in LEVELS:
        for g in ('edge', 'fast'):
            rs = [r for r in rows if r['level'] == level and r['group'] == g]
            by = {}
            for r in rs:
                by.setdefault(r['index'], []).append(r['decided'])
            s[f'{g}|{level}'] = dict(runs=len(rs), decided=sum(r['decided'] for r in rs),
                                     undecided_vs_recorded=sum(not r['decided'] for r in rs),
                                     inputs_with_flip_between_repeats=sum(len(set(v)) > 1 for v in by.values()),
                                     inputs_never_decided=sum(not any(v) for v in by.values()),
                                     cpu_inflation_median=round(statistics.median(r['cpu'] / max(r['recorded_cpu'], 1e-3) for r in rs if r['decided']), 3)
                                     if any(r['decided'] for r in rs) else None,
                                     wall_over_cpu_median=round(statistics.median(r['wall'] / max(r['cpu'], 1e-3) for r in rs), 3),
                                     loadavg=rs[0]['loadavg'] if rs else None)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
