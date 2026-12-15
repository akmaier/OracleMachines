"""X236: v7k17h2 worker entry point (v7k17h with X212's full 5 s probSAT slot after the CSP); see claude_x236_hall_csp_route.
Written by Opus (Claude Opus 5.5) for todo.md task X236.
"""
import sys

if __name__ == '__main__':
    import experiments.claude_x236_hall_csp_route as X236
    X236.worker_full(*sys.argv[2:6])
