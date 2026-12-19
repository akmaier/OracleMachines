"""AT6: AS6 follow-up as a frozen union variant.
PROTOCOL FROZEN HERE BEFORE ANY RUN.
v7k27 = v7k26 (AS6) with two changes:
  * the plan's 'cdcl' step: V89.route re-checks its own UNSAT proof with V18.check inside the 4 s slice before X1's
    in-process certificate check checks it again; here that inner check is done by verify_rup_array (same acceptance),
    so the step is bare V89 plus an array check (as X201's cdcl_first);
  * AS6's fall-through flaw fixed: for inputs over 200,000 clauses the unit-propagation front check runs here; only on a
    conflict is the source handed to AR10's worker (which certifies the 1-line proof); otherwise v7k27's own path (the
    v7k24 plan with the patches) runs, not v7k23.
Everything else as v7k26: X201.CDCL_SLICE = 4.0, verify_certificate.check_rup -> verify_rup_array, AR6's ('cdcl', 4.0)
step in front of w8 / v67 plans.
Sources and protocol as AR6 / AS6 (AQ6's 134 sources, paired with v7k23, alternating order, v11 replay, changed
decisions twice more per arm). Prediction: AL4 m = 8 and AM10 decided (AM10 already in AS6), AR6's AP4 SAT gains kept,
no stable loss, 0 wrong.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_at6_v7k27 run WORK        (WORK/src as AR6)
  python3 -m experiments.claude_at6_v7k27 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task AT6.
"""
from pathlib import Path
import sys


class _V18Array:
    @staticmethod
    def check(cnf, proof):
        import verify_rup_array as VRA
        ok, why, st = VRA.check_rup([list(c) for c in cnf], [list(c) for c in proof])
        return ok, why


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import experiments.claude_ar10_up_front as AR10
    n = AR10.header_clauses(cnf_path)
    if n is not None and n > AR10.BIG:
        import verify_model as VM
        cnf = [tuple(c) for c in VM.read_dimacs(Path(cnf_path).read_bytes())]
        if AR10.up_conflict(cnf):
            AR10.worker(cnf_path, truth, outdir, name)
            return
    import verify_certificate as VC
    import verify_rup_array as VRA
    VC.check_rup = lambda cnf, proof: VRA.check_rup([list(c) for c in cnf], [list(c) for c in proof])[:2]
    import experiments.claude_v89_fast_cdcl as V89
    V89.V18 = _V18Array
    import experiments.claude_x201_v7k12 as X201
    X201.CDCL_SLICE = 4.0
    import experiments.claude_ar6_v7k24 as AR6
    AR6.worker(cnf_path, truth, outdir, name)


def run(work):
    src = Path('experiments/claude_ar6_v7k24.py').read_text()
    src = src.replace("'v7k24'", "'v7k27'").replace("experiments/results/ar6-v7k24", "experiments/results/at6-v7k27")
    src = src.replace("ARMS = {'v7k27': 'experiments.claude_ar6_v7k24'", "ARMS = {'v7k27': 'experiments.claude_at6_v7k27'")
    g = {'__name__': 'ar6_for_at6'}
    exec(compile(src, 'ar6_for_at6', 'exec'), g)
    assert g['ARMS']['v7k27'] == 'experiments.claude_at6_v7k27', g['ARMS']
    g['run'](work)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2])
    else:
        worker(*sys.argv[2:6])
