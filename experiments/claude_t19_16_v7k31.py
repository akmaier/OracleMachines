"""T19-16: a 6 s CDCL-first slice. PROTOCOL FROZEN HERE BEFORE ANY RUN.
v7k31 = v7k27 (AT6) with both CDCL-first slices at 6 s instead of 4 s: X201's sat-shape-gated raw V89 slice
(X201.CDCL_SLICE) and AR6's plan step ('cdcl', SLICE) in front of w8 / v67 plans (AR6.SLICE). Everything else as v7k27.
Sources and protocol as AR6 (AQ6's 134 sources; paired with v7k23, alternating order, v11 replay, changed rows twice
more per arm). Prediction: AL4 m = 8 and AM4 decided (V89 needs 4-6 s there), no stable loss of v67 decisions.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_t19_16_v7k31 run WORK
  python3 -m experiments.claude_t19_16_v7k31 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task T19-16.
"""
from pathlib import Path
import sys


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import experiments.claude_ar6_v7k24 as AR6
    AR6.SLICE = 6.0
    import experiments.claude_x201_v7k12 as X201
    import experiments.claude_at6_v7k27 as AT6
    # AT6.worker sets X201.CDCL_SLICE = 4.0 before calling AR6.worker; override that assignment by wrapping AR6.worker
    base = AR6.worker

    def ar6_worker(*a):
        X201.CDCL_SLICE = 6.0
        AR6.SLICE = 6.0
        return base(*a)
    AR6.worker = ar6_worker
    AT6.worker(cnf_path, truth, outdir, name)


def run(work):
    src = Path('experiments/claude_ar6_v7k24.py').read_text()
    src = src.replace("'v7k24'", "'v7k31'").replace("experiments/results/ar6-v7k24", "experiments/results/t19-16-v7k31")
    src = src.replace("ARMS = {'v7k31': 'experiments.claude_ar6_v7k24'", "ARMS = {'v7k31': 'experiments.claude_t19_16_v7k31'")
    g = {'__name__': 'ar6_for_t1916'}
    exec(compile(src, 'ar6_for_t1916', 'exec'), g)
    assert g['ARMS']['v7k31'] == 'experiments.claude_t19_16_v7k31', g['ARMS']
    g['run'](work)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2])
    else:
        worker(*sys.argv[2:6])
