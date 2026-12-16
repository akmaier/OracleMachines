"""AJ3: random_250_1 (W6 02188), the last offline-only UNSAT label without a checked proof -- V89 on six further seeded
renamings (seeds 2 .. 7) and V36 on the clauses as parsed with a 3,600 s cap; 1,200 s per V89 configuration.

AI3's child is reused unchanged (same renaming scheme 'ai3:<id>:v89_shuffle:<seed>', same checks: reference check_rup and
AG4's array checker on the original clauses, proof gzip'd); only the CPU caps differ (RLIMIT raised for V36 here).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aj3_random_250_1 W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task AJ3.
"""
import json
from multiprocessing import Pool
import os
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/aj3-random-250-1')
CONFIGS = [f'v89_shuffle:{s}' for s in range(2, 8)] + ['v36']


def child(path, config):
    import resource
    import experiments.claude_ai3_offline_refutations as AI3
    AI3.OUT = OUT
    cap = 3600 if config == 'v36' else 1200
    orig = resource.setrlimit
    resource.setrlimit = lambda what, lim: orig(what, (cap, cap + 1))
    AI3.child(path, '02188', config)


def one(config):
    path = sys.argv[1]
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_aj3_random_250_1', 'child', str(Path(path) / 'src' / '02188.cnf'), config],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    return ev[-1] if ev else dict(id='02188', config=config, result='timeout' if pr.returncode in (-24, -9, 152, 137) else f'error {pr.stderr[-160:]}')


if __name__ == '__main__':
    if sys.argv[1] == 'child':
        child(sys.argv[2], sys.argv[3])
    else:
        OUT.mkdir(parents=True, exist_ok=True)
        load0 = os.getloadavg()
        with Pool(3) as pool:
            rows = pool.map(one, CONFIGS)
        (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
        (OUT / 'run.json').write_text(json.dumps(dict(load=[load0, os.getloadavg()], rows=rows), indent=1))
        for r in rows:
            print(json.dumps(r))
