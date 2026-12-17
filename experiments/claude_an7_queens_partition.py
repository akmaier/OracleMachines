"""AN7: Q8 at 8 colours refuted by the 8-queens partition argument, as a v13 extended-RUP certificate.
Argument: in an 8-colouring of the queens graph Q8 every row is an 8-clique, so every colour appears exactly once per
row; a colour class is then 8 mutually non-attacking cells, one per row -- an 8-queens solution (one of 92). So the board
would be partitioned into 8 disjoint 8-queens solutions; no such partition exists (exact cover over the 92 solutions).
Certificate (canonical AH4.colouring(Q8, 8); x(v, a) = v * 8 + a + 1, v = 8r + c):
  onto       for every row r and colour a: (OR_c x((r, c), a)) -- V89 on row r's own clauses plus the units -x((r, c), a),
             its proof lines with the target clause appended (as AL2)
  defs       s(a, sigma) = AND_r x((r, sigma(r)), a); u(sigma) = OR_a s(a, sigma)
  class      for every colour a: (OR_sigma s(a, sigma)) by the 8-queens backtracking tree: for a partial placement P (rows
             0..k-1), the line  OR_{(i, c) in P} -x((i, c), a)  v  OR_{sigma extends P} s(a, sigma); leaves are complete
             placements (RUP by s's definition) or dead ends (row k has no unattacked column: RUP by the onto lemma and
             the edge clauses); an inner node follows from its children; the root is the class lemma
  cover      for every cell v and colour a: (-x(v, a) v OR_{sigma contains v} s(a, sigma)); then (OR_{sigma contains v} u(sigma))
  disjoint   for intersecting sigma != tau and every a: (-s(a, sigma) v -u(tau)); then (-u(sigma) v -u(tau))
  cover      V89 on the exact-cover formula over u (cover + disjoint), its proof lines
Checked by verifier/verify_certificate_v13_array.py's check_extended (v13's acceptance) within the clock.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_an7_queens_partition
Written by Opus (Claude Opus 5.5) for todo.md task AN7.
"""
from collections import Counter
from itertools import combinations
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v13 as V13          # noqa: E402
import verify_certificate_v13_array as V13A   # noqa: E402

OUT = Path('experiments/results/an7-queens-partition')
n = k = 8


def solutions():
    out = []

    def rec(p):
        r = len(p)
        if r == n:
            out.append(tuple(p))
            return
        for c in range(n):
            if all(c != pc and abs(c - pc) != r - pr for pr, pc in enumerate(p)):
                rec(p + [c])
    rec([])
    return out


def certificate():
    import experiments.claude_ah4_mycielski as AH4
    import experiments.claude_ak4_queens_colouring as AK4
    import experiments.claude_v89_fast_cdcl as V89
    V, E = AK4.queens(n)
    cnf = AH4.colouring(V, E, k)
    x = lambda r, c, a: (r * n + c) * k + a + 1
    sols = solutions()
    assert len(sols) == 92
    defs, proof = [], []
    top = [V * k]
    info = {}

    def fresh(op, ls):
        top[0] += 1
        defs.append([top[0], op, ls])
        return top[0]
    t = time.process_time()
    for r in range(n):                                              # onto lemmas
        cells = [r * n + c for c in range(n)]
        sub = [c for c in cnf if all(((abs(l) - 1) // k) in cells for l in c)]
        for a in range(k):
            G = [x(r, c, a) for c in range(n)]
            st, pr = V89.cdcl([list(c) for c in sub] + [[-g] for g in G], Counter())
            assert st == 'UNSAT'
            proof.extend(list(line) + G for line in pr)
    info['onto_lines'] = len(proof)
    S = {(a, s): fresh('and', [x(r, s[r], a) for r in range(n)]) for a in range(k) for s in sols}
    U = {s: fresh('or', [S[(a, s)] for a in range(k)]) for s in sols}
    n0 = len(proof)
    for a in range(k):                                              # class lemmas by the backtracking tree
        def node(p):
            ext = [s for s in sols if s[:len(p)] == tuple(p)]
            head = [-x(i, c, a) for i, c in enumerate(p)]
            if len(p) == n:
                proof.append(head + [S[(a, tuple(p))]])
                return
            for c in range(n):
                r = len(p)
                if all(c != pc and abs(c - pc) != r - pr for pr, pc in enumerate(p)):
                    node(p + [c])
            proof.append(head + [S[(a, s)] for s in ext])
        node([])
    info['class_lines'] = len(proof) - n0
    n0 = len(proof)
    for v in range(V):                                              # cover lemmas
        r, c = divmod(v, n)
        has = [s for s in sols if s[r] == c]
        for a in range(k):
            proof.append([-x(r, c, a)] + [S[(a, s)] for s in has])
        proof.append([U[s] for s in has])
    info['cover_lines'] = len(proof) - n0
    n0 = len(proof)
    inter = [(s, t2) for s, t2 in combinations(sols, 2) if any(s[r] == t2[r] for r in range(n))]
    for s, t2 in inter:                                             # disjointness lemmas
        for a in range(k):
            proof.append([-S[(a, s)], -U[t2]])
        proof.append([-U[s], -U[t2]])
    info['disjoint_lines'] = len(proof) - n0
    info['intersecting_pairs'] = len(inter)
    ucnf = [[U[s] for s in sols if s[r] == c] for r in range(n) for c in range(n)] + [[-U[s], -U[t2]] for s, t2 in inter]
    st, pr = V89.cdcl([list(c) for c in ucnf], Counter())
    assert st == 'UNSAT'
    proof.extend(list(line) for line in pr)
    info['exact_cover_lines'] = len(pr)
    info['build_cpu'] = round(time.process_time() - t, 2)
    return cnf, defs, proof, info


def main():
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)

    def go():
        cnf, defs, proof, info = certificate()
        t = time.process_time()
        ok, why = V13A.check_extended([tuple(c) for c in cnf], dict(defs=defs, proof=proof))
        return dict(info, clauses=len(cnf), defs=len(defs), lines=len(proof), check_cpu=round(time.process_time() - t, 2), verified=ok, reason=why)
    t0 = time.process_time()
    try:
        r = V93.run_slice(go, 60.0)
    except V93.Slice:
        r = None
    total = round(time.process_time() - t0, 2)
    out = dict(r or dict(result='timeout'), total_cpu=total, within_60s=r is not None, load=os.getloadavg())
    if r is None:                                                   # uncapped, to report the full cost
        t1 = time.process_time()
        out['uncapped'] = go()
        out['uncapped']['total_cpu'] = round(time.process_time() - t1, 2)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
