"""AM2: AL4's Golomb UNSAT misses (m = 8, L = 33; m = 9, L = 43) -- checked refutations within 120 s?
Arms per instance (canonical AL4.golomb source; RUP proofs checked by verify_rup_array, AG4's checker with
verify_certificate.check_rup's acceptance):
  plain     V89 CDCL on the source, its learned-clause proof checked; 300 s CDCL cap
  lex       V89 on the source plus a lex-leader reflection-breaking predicate (x_0..x_L <=lex its mirror, by an
            equality chain; informational: adding it is sound for satisfiability but is not justified inside the
            certificate here), CDCL time only; 150 s cap
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_am2_golomb_unsat
Written by Opus (Claude Opus 5.5) for todo.md task AM2.
"""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_rup_array as VRA   # noqa: E402

OUT = Path('experiments/results/am2-golomb-unsat')


def lex_sbp(cnf, L):
    top = max(abs(l) for c in cnf for l in c)
    x = lambda p: p + 1
    out, e_prev = [], None
    for i in range(0, (L + 1) // 2):
        j = L - i
        out.append(tuple(([-e_prev] if e_prev else []) + [-x(i), x(j)]))
        top += 1
        e = top
        conds = [e_prev] if e_prev else []
        out += [(-e, c) for c in conds] + [(-e, -x(i), x(j)), (-e, x(i), -x(j))]
        out.append(tuple([e] + [-c for c in conds] + [x(i), x(j)]))
        out.append(tuple([e] + [-c for c in conds] + [-x(i), -x(j)]))
        e_prev = e
    return out


def main():
    import experiments.claude_al4_golomb as G
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for m, L in ((8, 33), (9, 43)):
        cnf = G.golomb(m, L)
        t = time.process_time()
        try:
            r = V93.run_slice(lambda: V89.cdcl([list(c) for c in cnf], Counter()), 300)
        except V93.Slice:
            r = None
        t1 = time.process_time()
        row = dict(marks=m, length=L, clauses=len(cnf), plain=r[0] if r else 'timeout', cdcl_cpu=round(t1 - t, 2))
        if r and r[0] == 'UNSAT':
            ok = VRA.check_rup([list(c) for c in cnf], r[1])[0]
            row.update(proof_lines=len(r[1]), check=bool(ok), check_cpu=round(time.process_time() - t1, 2),
                       total_cpu=round(time.process_time() - t, 2))
        F = cnf + lex_sbp(cnf, L)
        t = time.process_time()
        try:
            r2 = V93.run_slice(lambda: V89.cdcl([list(c) for c in F], Counter())[0], 150)
        except V93.Slice:
            r2 = None
        row.update(lex=r2 or 'timeout', lex_cdcl_cpu=round(time.process_time() - t, 2))
        rows.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, load=os.getloadavg()), indent=1))


if __name__ == '__main__':
    main()
