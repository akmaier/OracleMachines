"""F61: how sensitive is the ten-second CPU budget to machine load?

F55's 12 g = 8 split refutations are timed through F59's frozen route
(claude_f59_union.route, via trial() with the production budget) at three
load levels: alone, with 4 busy-loop processes and with 12 (each a
`python3 -c "while True: pass"` subprocess, started before and killed after
the level). Each input runs once per level per repetition (3 repetitions).
Recorded: process time per run, verdict status, and os.getloadavg() before
each level. process_time counts only this process's CPU, so any change
comes from shared cores (SMT siblings, caches, frequency), not from waiting.

Run from the repository root: python3 -m experiments.claude_f61_load_sensitivity
Written by Opus (Claude Opus 5.5) for todo.md task F61.
"""
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

import experiments.claude_f55_eight_in_dispatcher as F55
import experiments.claude_f59_union as F59
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f61-load-sensitivity')
LEVELS = (0, 4, 12)
REPS = 3


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    f55 = [json.loads(l) for l in (F55.OUT / 'run.jsonl').read_text().splitlines()]
    names = {r['name'] for r in f55 if r['panel'] == 'eight_groups' and r['new_step'] == 'f16_split'}
    assert len(names) == 12
    xs = [x for x in F55.eight_group_inputs() if x['name'] in names]
    rows, levels = [], {}
    for busy in LEVELS:
        procs = [subprocess.Popen([sys.executable, '-c', 'while True: pass']) for _ in range(busy)]
        try:
            time.sleep(20 if busy else 0)
            levels[busy] = dict(load_before=os.getloadavg())
            for rep in range(REPS):
                for x in xs:
                    t = trial(x['raw'], False, F59.route, cutoff=True)
                    rows.append(dict(busy=busy, rep=rep, name=x['name'], status=t['status'],
                                     cpu=round(t['cpu_seconds'], 3)))
                    print(json.dumps(rows[-1]), flush=True)
            levels[busy]['load_after'] = os.getloadavg()
        finally:
            for p in procs:
                p.kill()
            for p in procs:
                p.wait()
    summary = {}
    for busy in LEVELS:
        c = [r['cpu'] for r in rows if r['busy'] == busy]
        summary[str(busy)] = dict(runs=len(c), decided=sum(r['status'] == 'decided' for r in rows if r['busy'] == busy),
                                  min=min(c), median=statistics.median(c), max=max(c),
                                  over_10s=sum(x > 10 for x in c), **levels[busy])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
