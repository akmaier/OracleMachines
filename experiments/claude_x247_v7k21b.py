"""X247: v7k21b worker entry point (X230's CSP 2.5 s, then dom/wdeg to 6.5 s, then probSAT 2.5 s in the hall route); see
claude_x247_v7k21.
Written by Opus (Claude Opus 5.5) for todo.md task X247.
"""
import sys

if __name__ == '__main__':
    import experiments.claude_x247_v7k21 as X247
    X247.worker_b(*sys.argv[2:6])
