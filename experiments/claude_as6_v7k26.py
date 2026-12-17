"""AS6: AR6 follow-up as a frozen union variant.
PROTOCOL FROZEN HERE BEFORE ANY RUN.
v7k26 = v7k24 (AR6: a ('cdcl', 4.0) step in front of plans with w8 and v67) plus
  * X201's sat_shape-gated raw V89 slice ('cdcl_first', ahead of the SAT-shape pair-first search) raised from 1 s to
    4 s (X201.CDCL_SLICE = 4.0);
  * the in-process RUP check done by verify_rup_array (verify_certificate.check_rup replaced by its array twin, same
    acceptance per AG4) -- the hash check, parsing and every other certificate kind unchanged;
  * AR10's front check for inputs over 200,000 clauses (level-0 unit propagation; on a conflict the 1-line RUP
    certificate, array-checked).
Sources and arms as AR6 (AQ6's 134 sources, AR6's WORK/src; AE6.call, one 10 s clock, alternating order, v11 replay,
changed decisions twice more per arm); v7k26 against v7k23.
Prediction: recovers AR6's 8 missing AQ6 gains (AL4, AM4, AM10, AO11 x 3, AP4 x 2) on top of AR6's gains, no stable
loss, 0 wrong.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_as6_v7k26 run WORK        (WORK = AR6's WORK, whose src/ holds the sources)
  python3 -m experiments.claude_as6_v7k26 one CNF TRUTH OUTDIR NAME   (v7k26 worker)
Written by Opus (Claude Opus 5.5) for todo.md task AS6.
"""
from pathlib import Path
import sys


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import experiments.claude_ar10_up_front as AR10
    n = AR10.header_clauses(cnf_path)
    if n is not None and n > AR10.BIG:
        AR10.worker(cnf_path, truth, outdir, name)          # front check; falls through to v7k23 without a conflict
        return
    import verify_certificate as VC
    import verify_rup_array as VRA
    VC.check_rup = lambda cnf, proof: VRA.check_rup([list(c) for c in cnf], [list(c) for c in proof])[:2]
    import experiments.claude_x201_v7k12 as X201
    X201.CDCL_SLICE = 4.0
    import experiments.claude_ar6_v7k24 as AR6
    AR6.worker(cnf_path, truth, outdir, name)


def run(work):
    src = Path('experiments/claude_ar6_v7k24.py').read_text()
    src = src.replace("'v7k24'", "'v7k26'").replace("experiments/results/ar6-v7k24", "experiments/results/as6-v7k26")
    src = src.replace("ARMS = {'v7k26': 'experiments.claude_ar6_v7k24'", "ARMS = {'v7k26': 'experiments.claude_as6_v7k26'")
    g = {'__name__': 'ar6_for_as6'}
    exec(compile(src, 'ar6_for_as6', 'exec'), g)
    assert g['ARMS']['v7k26'] == 'experiments.claude_as6_v7k26', g['ARMS']
    g['run'](work)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2])
    else:
        worker(*sys.argv[2:6])
