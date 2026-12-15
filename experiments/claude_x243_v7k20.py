"""X243: the consolidated candidate v7k20 = v7k19 (X240) + X233's v67all plan on random-gate sources.

X233: on plans with a probSAT step (X125's random gate fired), dropping the late 2 s probSAT step and giving v67 the clock
left (at least 4.5 s) certifies 224 / 250 panel random3 sources vs v7k19's 211 (12 stable gains, 0 losses) and changes
nothing on W6's 859 random-gate sources. Every other source runs v7k19's code.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x243_v7k20 one CNF TRUTH OUTDIR NAME   (v7k20 worker)
Written by Opus (Claude Opus 5.5) for todo.md task X243.
"""
import sys


def worker(cnf_path, truth, outdir, name):
    import experiments.claude_x233_v67_share as X233
    X233.worker(cnf_path, truth, outdir, name, drop_late=True)


if __name__ == '__main__':
    worker(*sys.argv[2:6])
