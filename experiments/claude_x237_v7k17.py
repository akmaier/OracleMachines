"""X237: the consolidated candidate v7k17 (its eighth untouched panel: experiments/claude_x237_heldout8.py).

v7k17 = v7k16 (X227) plus the parts that settled with no loss since:
  X236  the hall SAT route v7k17h2: where X212's (unchanged) tight hall gate fires, X230's Hall CSP (Regin all-different
        filter, 4 s), then X212's full 5 s adaptive probSAT (panels 131 vs 110, +19 stable -0; W6 gate sources 69 vs 51)
  X226  X201's V95.detect answered from v7k16's own fast_detect result (equal on all 3,500 W6 sources; exact)
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x237_v7k17 one CNF TRUTH OUTDIR NAME   (v7k17 worker)
Written by Opus (Claude Opus 5.5) for todo.md task X237.
"""
import sys


def worker(cnf_path, truth, outdir, name):
    import experiments.claude_x212_tight_gate as X212
    import experiments.claude_x236_hall_csp_route as X236
    X236.PROBSAT_FULL[0] = True
    X212.worker = X236.hall_worker
    import experiments.claude_x226_shared_gates as X226
    X226.worker(cnf_path, truth, outdir, name)


if __name__ == '__main__':
    worker(*sys.argv[2:6])
