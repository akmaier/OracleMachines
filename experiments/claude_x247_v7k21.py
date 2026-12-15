"""X247: v7k21 = v7k20 with X241's dom/wdeg CSP in the hall route.

X241: solve_wdeg (X230's CSP with failure-weighted noise clauses for branching) models all 22 rate-2 residual / fresh
sources within 10 s in some seed (X230's solve: 16). v7k21's worker: X230.solve replaced by X241.solve_wdeg, then
v7k20's worker; X236's hall_worker (which calls X230.solve: 4 s, then X212's full 5 s probSAT) and X212's gate are
unchanged, so v7k21 and v7k20 run identical code wherever the gate does not fire.
`run`: X236's pairing (W6's 24 gate sources x 3 runs, the panels' shaped-Hall sources, replays for changed verdicts),
with the arms v7k21 / v7k20 and results in experiments/results/x247-v7k21/.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x247_v7k21 run W6DIR WORK x195-heldout2=DIR ...
  python3 -m experiments.claude_x247_v7k21 runb W6DIR WORK x195-heldout2=DIR ...   (v7k21b vs v7k20, results in b/)
  python3 -m experiments.claude_x247_v7k21 one CNF TRUTH OUTDIR NAME   (v7k21 worker)
  python3 -m experiments.claude_x247_v7k21b one CNF TRUTH OUTDIR NAME  (v7k21b worker)
Written by Opus (Claude Opus 5.5) for todo.md task X247.
"""
from pathlib import Path
import sys


def worker(cnf_path, truth, outdir, name):
    import experiments.claude_x230_hall_csp as X230
    import experiments.claude_x241_csp_wdeg as X241
    X230.solve = X241.solve_wdeg
    import experiments.claude_x243_v7k20 as X243
    X243.worker(cnf_path, truth, outdir, name)


def worker_b(cnf_path, truth, outdir, name):
    """v7k21b: in the hall route, X230's solve for 2.5 s, then X241's solve_wdeg until 6.5 s after the route started (X236's CSP
    slice raised from 4 s to 6.5 s), then X212's probSAT for 2.5 s (was 5 s; it certified 2 of v7k20's panel runs here)."""
    import time
    import experiments.claude_x212_tight_gate as X212
    import experiments.claude_x230_hall_csp as X230
    import experiments.claude_x236_hall_csp_route as X236
    import experiments.claude_x241_csp_wdeg as X241
    base = X230.solve

    def portfolio(edge, noise, n, rng, deadline):
        t0 = time.process_time()
        D, st = base(edge, noise, n, rng, min(deadline, t0 + 2.5))
        if D is not None:
            return D, st
        return X241.solve_wdeg(edge, noise, n, rng, deadline)
    X230.solve = portfolio
    X236.CSP = 6.5
    X212.SLOT = 2.5
    import experiments.claude_x243_v7k20 as X243
    X243.worker(cnf_path, truth, outdir, name)


def run(*args, b=False):
    src = Path('experiments/claude_x236_hall_csp_route.py').read_text()
    for o, n in (("OUT = Path('experiments/results/x236-hall-csp-route')", "OUT = Path('experiments/results/x247-v7k21')"),
                 ("ARMS = {'v7k17h': 'experiments.claude_x236_hall_csp_route', 'v7k16': 'experiments.claude_x227_v7k16'}",
                  "ARMS = {'v7k21': 'experiments.claude_x247_v7k21%s', 'v7k20': 'experiments.claude_x243_v7k20'}" % ('b' if b else ''))):
        assert o in src, o
        src = src.replace(o, n)
    src = src.replace("'v7k17h'", "'v7k21'").replace("'v7k16'", "'v7k20'")
    if b:
        src = src.replace("OUT = Path('experiments/results/x247-v7k21')", "OUT = Path('experiments/results/x247-v7k21/b')")
    g = {'__name__': 'x236_for_x247'}
    exec(compile(src, 'x236_for_x247', 'exec'), g)
    g['run'](*args)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(*sys.argv[2:])
    elif sys.argv[1] == 'runb':
        run(*sys.argv[2:], b=True)
    else:
        worker(*sys.argv[2:6])
