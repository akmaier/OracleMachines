"""U19-02: T19-14's standard form plus one more unit, B[1][0] = 2, for Graeco-Latin order 6. T19-14's units: A's first row = (0, ..., 5) and B's first row = (0, ..., 5) (one symbol permutation per
square), A's first column = (0, ..., 5) (a row permutation fixing row 0). Soundness: any orthogonal pair is mapped to one
in this form by those permutations, which preserve orthogonality and Latinness, so the units do not change
satisfiability. The extra unit: for a pair in T19-14's form, take a symbol permutation sigma with sigma(0) = 0,
sigma(1) = 1 and sigma(B[1][0]) = 2 (B[1][0] is not 0 -- column 0 of B has B[0][0] = 0 -- and not 1 -- the pair (1, 1)
already occurs at row 0, column 1); apply sigma to the symbols of both squares, to the column indices and to the row
indices at once. Then A'[sigma(r)][sigma(c)] = sigma(A[r][c]) keeps both first rows and A's first column the identity, and
B'[1][0] = sigma(B[1][0]) = 2; all three operations keep Latinness and orthogonality. V89 in a 3,600 s slice; a proof, if found, written as oracle-cert-1 for the constrained formula and
checked by v11 (it refutes the formula with the units; the units' soundness is the argument above).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_u19_02_tarry18 WORK
Written by Opus (Claude Opus 5.5) for todo.md task U19-02 (from T19-14's module).
"""
from collections import Counter
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/u19-02-tarry18')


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
    units = [(a(0, c, c),) for c in range(n)] + [(b(0, c, c),) for c in range(n)] + [(a(r, 0, r),) for r in range(1, n)] + [(b(1, 0, 2),)]
    f = cnf + units
    t = time.process_time()
    try:
        r = V93.run_slice(lambda: V89.cdcl([list(c) for c in f], Counter()), 3600.0)
    except V93.Slice:
        r = None
    out = dict(clauses=len(cnf), units=len(units), v89=r[0] if r else 'timeout', cpu=round(time.process_time() - t, 1))
    if r and r[0] == 'UNSAT':
        out.update(lines=len(r[1]), v11=v11(cert(work, 'tarry6u18', AC17.dimacs(f), r[1])))
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out))


if __name__ == '__main__':
    main(sys.argv[1])
