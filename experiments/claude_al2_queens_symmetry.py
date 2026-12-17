"""AL2: AK4's queens misses at chi - 1 colours (Q6 at 6, Q8 at 8) refuted with checked certificates within 60 s --
colour-symmetry breaking on row 0 (a k-clique) as v13 definitions, then CDCL on the residual formula.

Source: AH4.colouring(Q_n, k) with k = n (cells (0, c) = vertices 0..k-1 form row 0, a k-clique).
Certificate (v13 extended RUP), in the canonical numbering:
  onto lemmas   for every colour a, the clause (x(0, a) v .. v x(k-1, a)) -- "row 0 uses colour a": V89 refutes row 0's own
                colouring clauses plus the units -x(c, a); its proof lines, each with that clause appended, are RUP
  definitions   p(v, c, a) = x(c, a) AND x(v, a);  y(v, c) = OR_a p(v, c, a)   ("v has the colour of row-0 cell c")
  lemmas        the colouring clauses over y: ALO (via helpers -x(v, a) v OR_c y(v, c)), AMO and edge conflicts (via
                helpers -p(v, c, a) v -y(w, c')), and the units y(c, c) for the row-0 cells
  residual      V89 on AH4.colouring(Q_n, k) plus the units x(c, c) (the same formula as the y clauses, renamed); its
                proof lines mapped x(v, a) -> y(v, a)
Every line is RUP over the source, the definitions and the earlier lines; checked by v13. Clock: one 60 s CPU slice for
building (including both CDCL runs) and checking. Baseline: V89 on the plain source, 60 s.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_al2_queens_symmetry
Written by Opus (Claude Opus 5.5) for todo.md task AL2.
"""
from collections import Counter
from itertools import combinations
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v13 as V13   # noqa: E402

OUT = Path('experiments/results/al2-queens-symmetry')
CAP = 60.0


def certificate(n):
    import experiments.claude_ah4_mycielski as AH4
    import experiments.claude_ak4_queens_colouring as AK4
    import experiments.claude_v89_fast_cdcl as V89
    V, E = AK4.queens(n)
    k = n
    cnf = AH4.colouring(V, E, k)
    x = lambda v, a: v * k + a + 1
    adj = {v: set() for v in range(V)}
    for a, b in E:
        adj[a].add(b)
        adj[b].add(a)
    defs, proof = [], []
    top = [V * k]
    info = {}

    def fresh(op, ls):
        top[0] += 1
        defs.append([top[0], op, ls])
        return top[0]
    # onto lemmas
    row = [c for c in cnf if all(abs(l) <= k * k for l in c)]               # row 0's own colouring clauses
    t = time.process_time()
    for a in range(k):
        G = [x(c, a) for c in range(k)]
        st, pr = V89.cdcl([list(c) for c in row] + [[-g] for g in G], Counter())
        assert st == 'UNSAT'
        for line in pr:
            proof.append(list(line) + G)
    info['onto_cpu'] = round(time.process_time() - t, 3)
    # definitions
    P, Y = {}, {}
    for v in range(V):
        for c in range(k):
            for a in range(k):
                P[(v, c, a)] = fresh('and', [x(c, a), x(v, a)])
            Y[(v, c)] = fresh('or', [P[(v, c, a)] for a in range(k)])
    # lemmas over y
    for v in range(V):
        for a in range(k):
            proof.append([-x(v, a)] + [Y[(v, c)] for c in range(k)])
        proof.append([Y[(v, c)] for c in range(k)])
        for c, c2 in combinations(range(k), 2):
            for a in range(k):
                proof.append([-P[(v, c, a)], -Y[(v, c2)]])
            proof.append([-Y[(v, c)], -Y[(v, c2)]])
    for v, w in E:
        for c in range(k):
            for a in range(k):
                proof.append([-P[(v, c, a)], -Y[(w, c)]])
            proof.append([-Y[(v, c)], -Y[(w, c)]])
    for c in range(k):
        proof.append([Y[(c, c)]])
    info['lemma_lines'] = len(proof)
    # residual
    t = time.process_time()
    st, pr = V89.cdcl([list(c) for c in cnf] + [[x(c, c)] for c in range(k)], Counter())
    info['residual_cpu'] = round(time.process_time() - t, 3)
    assert st == 'UNSAT'
    ymap = lambda l: (1 if l > 0 else -1) * Y[((abs(l) - 1) // k, (abs(l) - 1) % k)]
    for line in pr:
        proof.append([ymap(l) for l in line])
    info['residual_lines'] = len(pr)
    return cnf, defs, proof, info


def run(n):
    import experiments.claude_v93_cdcl_slice as V93
    out = dict(graph=f'Q{n}', colours=n)

    def go():
        cnf, defs, proof, info = certificate(n)
        t = time.process_time()
        ok, why = V13.check_extended([tuple(c) for c in cnf], dict(defs=defs, proof=proof))
        return dict(info, clauses=len(cnf), defs=len(defs), lines=len(proof), check_cpu=round(time.process_time() - t, 3), verified=ok, reason=why)
    t0 = time.process_time()
    try:
        r = V93.run_slice(go, CAP)
    except (V93.Slice, TimeoutError):
        r = None
    out['cpu'] = round(time.process_time() - t0, 3)
    out.update(r if r is not None else dict(result='timeout'))
    if r is not None:
        out['result'] = 'UNSAT' if r['verified'] else 'UNSAT_unchecked'
    return out


def baseline(n):
    import experiments.claude_ah4_mycielski as AH4
    import experiments.claude_ak4_queens_colouring as AK4
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    V, E = AK4.queens(n)
    cnf = AH4.colouring(V, E, n)
    t0 = time.process_time()
    try:
        r = V93.run_slice(lambda: V89.cdcl([list(c) for c in cnf], Counter())[0], CAP)
    except (V93.Slice, TimeoutError):
        r = None
    return dict(result=r or 'timeout', cpu=round(time.process_time() - t0, 3))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for n in (6, 8):
        r = run(n)
        r['baseline_v89_plain'] = baseline(n)
        rows.append(r)
        print(json.dumps(r), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, load=os.getloadavg()), indent=1))


if __name__ == '__main__':
    main()
