"""X247: v7k21 = v7k20 with X241's dom/wdeg CSP in the hall route.

X241: solve_wdeg (X230's CSP with failure-weighted noise clauses for branching) models all 22 rate-2 residual / fresh
sources within 10 s in some seed (X230's solve: 16). v7k21's worker: X230.solve replaced by X241.solve_wdeg, then
v7k20's worker; X236's hall_worker (which calls X230.solve: 4 s, then X212's full 5 s probSAT) and X212's gate are
unchanged, so v7k21 and v7k20 run identical code wherever the gate does not fire.
`run`: X236's pairing (W6's 24 gate sources x 3 runs, the panels' shaped-Hall sources, replays for changed verdicts),
with the arms v7k21 / v7k20 and results in experiments/results/x247-v7k21/.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x247_v7k21 run W6DIR WORK x195-heldout2=DIR ...
  python3 -m experiments.claude_x247_v7k21 one CNF TRUTH OUTDIR NAME   (v7k21 worker)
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


def run(*args):
    src = Path('experiments/claude_x236_hall_csp_route.py').read_text()
    for o, n in (("OUT = Path('experiments/results/x236-hall-csp-route')", "OUT = Path('experiments/results/x247-v7k21')"),
                 ("ARMS = {'v7k17h': 'experiments.claude_x236_hall_csp_route', 'v7k16': 'experiments.claude_x227_v7k16'}",
                  "ARMS = {'v7k21': 'experiments.claude_x247_v7k21', 'v7k20': 'experiments.claude_x243_v7k20'}")):
        assert o in src, o
        src = src.replace(o, n)
    src = src.replace("'v7k17h'", "'v7k21'").replace("'v7k16'", "'v7k20'")
    g = {'__name__': 'x236_for_x247'}
    exec(compile(src, 'x236_for_x247', 'exec'), g)
    g['run'](*args)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(*sys.argv[2:])
    else:
        worker(*sys.argv[2:6])
