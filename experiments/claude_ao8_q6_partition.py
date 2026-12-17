"""AO8: AK4's Q6 at 6 colours by AN7's partition argument (6-queens solutions: 4, so the board cannot be split into 6
disjoint ones), checked against AL2's symmetry certificate (10.8 s).
The certificate is AN7's construction with n = k = 6 (its module globals set before the call). Where a cell lies in no
6-queens solution, its cover lemma is the empty clause and the proof ends there; the exact-cover CDCL step is then not
needed (it is skipped when the cover formula already contains an empty clause). Checked by verify_certificate_v13_array
and by v13; CPU compared with AL2's recorded 10.8 s (build + v13 check).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ao8_q6_partition
Written by Opus (Claude Opus 5.5) for todo.md task AO8.
"""
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v13 as V13          # noqa: E402
import verify_certificate_v13_array as V13A   # noqa: E402

OUT = Path('experiments/results/ao8-q6-partition')


def main():
    import experiments.claude_an7_queens_partition as AN7
    import experiments.claude_v89_fast_cdcl as V89
    OUT.mkdir(parents=True, exist_ok=True)
    AN7.n = AN7.k = 6
    orig = V89.cdcl

    def cdcl(clauses, work):                                # empty cover clause: refuted already
        if any(len(c) == 0 for c in clauses):
            return 'UNSAT', [[]]
        return orig(clauses, work)
    V89.cdcl = cdcl
    sols = AN7.solutions()
    t0 = time.process_time()
    cnf, defs, proof, info = AN7.certificate.__wrapped__() if hasattr(AN7.certificate, '__wrapped__') else _cert(AN7, sols)
    t1 = time.process_time()
    a = V13A.check_extended([tuple(c) for c in cnf], dict(defs=defs, proof=proof))
    t2 = time.process_time()
    b = V13.check_extended([tuple(c) for c in cnf], dict(defs=defs, proof=proof))
    t3 = time.process_time()
    uncovered = sorted({r * 6 + c for r in range(6) for c in range(6)} - {r * 6 + s[r] for s in sols for r in range(6)})
    out = dict(solutions=len(sols), uncovered_cells=uncovered, clauses=len(cnf), defs=len(defs), lines=len(proof), info=info,
               build_cpu=round(t1 - t0, 3), array_check=[bool(a[0]), round(t2 - t1, 3)], v13_check=[bool(b[0]), round(t3 - t2, 3)],
               total_with_v13=round(t1 - t0 + t3 - t2, 3), al2_total=10.78, load=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def _cert(AN7, sols):
    """AN7.certificate with the 92-solution assertion relaxed (n = 6 has 4 solutions)."""
    real = AN7.solutions
    AN7.solutions = lambda: sols
    src = AN7.certificate.__code__
    import types
    g = dict(AN7.__dict__)
    code = compile(open(AN7.__file__).read().replace('assert len(sols) == 92', 'assert len(sols) > 0'), AN7.__file__, 'exec')
    exec(code, g)
    g['n'] = g['k'] = 6
    try:
        return g['certificate']()
    finally:
        AN7.solutions = real


if __name__ == '__main__':
    main()
