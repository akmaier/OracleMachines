"""T19-14: does symmetry breaking let V89 refute Graeco-Latin order 6 within 3,600 s? AS4's order-6 encoding without
givens plus standard-form units: A's first row = (0, ..., 5) and B's first row = (0, ..., 5) (one symbol permutation per
square), A's first column = (0, ..., 5) (a row permutation fixing row 0). Soundness: any orthogonal pair is mapped to one
in this form by those permutations, which preserve orthogonality and Latinness, so the units do not change
satisfiability. V89 in a 3,600 s slice; a proof, if found, written as oracle-cert-1 for the constrained formula and
checked by v11 (it refutes the formula with the units; the units' soundness is the argument above).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_t19_14_tarry WORK
Written by Opus (Claude Opus 5.5) for todo.md task T19-14.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/t19-14-tarry')


def main(work):
    sys.path.insert(0, 'verifier')
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_as4_graeco_latin as AS4
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    from experiments.claude_r19_batch1 import cert, v11
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    n = 6
    a = lambda r, c, v: (r * n + c) * n + v + 1
    b = lambda r, c, v: n ** 3 + (r * n + c) * n + v + 1
    cnf = [tuple(c) for c in AS4.encode(n, {})]
    units = [(a(0, c, c),) for c in range(n)] + [(b(0, c, c),) for c in range(n)] + [(a(r, 0, r),) for r in range(1, n)]
    f = cnf + units
    t = time.process_time()
    try:
        r = V93.run_slice(lambda: V89.cdcl([list(c) for c in f], Counter()), 3600.0)
    except V93.Slice:
        r = None
    out = dict(clauses=len(cnf), units=len(units), v89=r[0] if r else 'timeout', cpu=round(time.process_time() - t, 1))
    if r and r[0] == 'UNSAT':
        out.update(lines=len(r[1]), v11=v11(cert(work, 'tarry6', AC17.dimacs(f), r[1])))
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out))


if __name__ == '__main__':
    main(sys.argv[1])
