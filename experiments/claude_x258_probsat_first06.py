"""X258: probSAT-first at 0.6 s instead of 0.3 s (v7k23p), against v7k23.

X252: the one SAT source of the random residual (X243 random3__190_14) needs 0.5 s of probSAT; X220's probSAT-first step
has 0.3 s and X233 dropped the later 2 s step. (X257's run certified it once in v7k23's plan.)
v7k23p = v7k23 (X257's worker) with X1.worker wrapped innermost: every ('probsat', 0.3) step of the plan it is about to run
becomes ('probsat', 0.6). Only random-gate plans contain such a step; everything else is v7k23's code.
Measured with X257's pairing (the panels' random3 sources X225-X250 and W6's 859 random-gate sources; replays for
changed verdicts; v11 replay), results in experiments/results/x258-probsat-first06/.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x258_probsat_first06 run W6DIR WORK x225-heldout6=DIR ...
  python3 -m experiments.claude_x258_probsat_first06 one CNF TRUTH OUTDIR NAME   (v7k23p worker)
Written by Opus (Claude Opus 5.5) for todo.md task X258.
"""
from pathlib import Path
import sys

FIRST = 0.6


def worker(cnf_path, truth, outdir, name):
    import experiments.claude_x1_one_clock as X1
    base = X1.worker

    def inner(policy, *a, **kw):
        plan = X1.PLANS.get(policy)
        if plan:
            X1.PLANS[policy] = [(r, FIRST if (r == 'probsat' and s == 0.3) else s) for r, s in plan]
        return base(policy, *a, **kw)
    X1.worker = inner
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def run(*args):
    src = Path('experiments/claude_x257_cdcl_first.py').read_text()
    a = src.index('def run(')
    b = src.index("if __name__ == '__main__':")
    code = src[a:b]
    code = code.replace("'v7k22c'", "'v7k23p'").replace("'v7k22'", "'v7k23'")
    g = {'Path': Path, 'json': __import__('json'), 'hashlib': __import__('hashlib'), 'Counter': __import__('collections').Counter,
         'ThreadPoolExecutor': __import__('concurrent.futures').futures.ThreadPoolExecutor,
         'OUT': Path('experiments/results/x258-probsat-first06'),
         'ARMS': {'v7k23p': 'experiments.claude_x258_probsat_first06', 'v7k23': 'experiments.claude_x257_cdcl_first'}}
    exec(compile(code, 'x257_run_for_x258', 'exec'), g)
    g['run'](*args)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3], *sys.argv[4:])
    else:
        worker(*sys.argv[2:6])
