"""U19-07: three front gates in one variant. PROTOCOL FROZEN HERE BEFORE ANY RUN.
v7k34 = v7k30 (T19-04: Costas gate 2 s, nonogram gate 3 s, then v7k27) with T19-05's Latin gate (AS2.route, 3 s slice,
checked model, route 'latin') as a third gate after the nonogram gate; otherwise v7k27 (AT6) runs. Gates via
T19-04's gate() (model written, verified in-process by verify_model, reported certified).
Part A: AR6's protocol on AQ6's 134 sources (AR6's WORK/src), v7k34 vs v7k23 (AR6's runner, as T19-04).
Part B: T19-05's protocol on AR4's 20 + AS9's 12 Futoshiki sources, v7k34 vs v7k23 (T19-05's runner).
Both: alternating order, v11 replay, changed decisions repeated twice more per arm.
Prediction: part A as T19-04 (no loss; the Latin gate fires on no AQ6 source); part B: AS9 n = 11 k = 0 SAT decided in
all runs, every SAT member by the gate.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_u19_07_v7k34 run A_WORK SCRATCH B_WORK
  python3 -m experiments.claude_u19_07_v7k34 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task U19-07.
"""
from pathlib import Path
import sys


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import experiments.claude_t19_04_v7k30 as T04
    for g, mod, sl in (('costas', 'experiments.claude_aq9_costas_route', 2.0), ('nonogram', 'experiments.claude_ar8_nonogram_route', 3.0),
                       ('latin', 'experiments.claude_as2_latin_route', 3.0)):
        if T04.gate(g, mod, sl, cnf_path, outdir, name):
            return
    import experiments.claude_at6_v7k27 as AT6
    AT6.worker(cnf_path, truth, outdir, name)


def run(a_work, scratch, b_work):
    src = Path('experiments/claude_ar6_v7k24.py').read_text()
    src = src.replace("'v7k24'", "'v7k34'").replace("experiments/results/ar6-v7k24", "experiments/results/u19-07-v7k34/aq6")
    src = src.replace("ARMS = {'v7k34': 'experiments.claude_ar6_v7k24'", "ARMS = {'v7k34': 'experiments.claude_u19_07_v7k34'")
    g = {'__name__': 'ar6_for_u1907'}
    exec(compile(src, 'ar6_for_u1907', 'exec'), g)
    assert g['ARMS']['v7k34'] == 'experiments.claude_u19_07_v7k34', g['ARMS']
    Path('experiments/results/u19-07-v7k34/aq6').mkdir(parents=True, exist_ok=True)
    g['run'](a_work)
    src = Path('experiments/claude_t19_05_v7k32.py').read_text()
    src = src.replace("'v7k32'", "'v7k34'").replace("experiments/results/t19-05-v7k32", "experiments/results/u19-07-v7k34/futoshiki")
    src = src.replace("'experiments.claude_t19_05_v7k32'", "'experiments.claude_u19_07_v7k34'")
    g = {'__name__': 't05_for_u1907'}
    exec(compile(src, 't05_for_u1907', 'exec'), g)
    assert g['ARMS']['v7k34'] == 'experiments.claude_u19_07_v7k34', g['ARMS']
    g['run'](scratch, b_work)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        sys.path.insert(0, 'verifier')
        run(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        worker(*sys.argv[2:6])
