"""AP6: AN7's Q8 certificate without the CDCL onto lemmas -- each onto lemma (OR_c x((r, c), a)) derived by Cook's
extended-resolution reduction of the pigeonhole principle instead (8 cells of row r into the 7 colours != a).
Guard G = [x((r, c), a) for c]; pigeons = the row's cells, holes = the other colours, p(i, j) = x((r, i), j).
Pigeon clauses (OR_j p(i, j) v G) are the source's at-least-one clauses; hole clauses (-p(i, j) v -p(k, j)) are the row
clique's edge clauses. One reduction step (m holes, m + 1 pigeons -> m - 1 holes, m pigeons; H = last hole, P = last
pigeon):
  defs   t(i, j) = AND(p(i, H), p(P, j)),  q(i, j) = OR(p(i, j), t(i, j))
  lines  pigeon:  (OR_j q(i, j) v G)                                   RUP via P's pigeon clause and hole H
         holes, per j and i < k:  (-q(i, j) v -p(k, j)), (-q(k, j) v -p(i, j)), (-q(i, j) v -q(k, j))
After the last step (1 hole, 2 pigeons) the line G follows by unit propagation. 3 C(m, 2)(m - 1) + m lines per step,
about 830 per (row, colour). Everything else is AN7's certificate unchanged (class, cover, disjoint, exact cover);
checked by verifier/verify_certificate_v13_array.py's check_extended.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ap6_queens_onto_er [hinted]
('hinted': AN6's hint_fast on the same certificate, checked by verify_certificate_v13_hints.check_hinted -> hinted.json)
Written by Opus (Claude Opus 5.5) for todo.md task AP6.
"""
from collections import Counter
from itertools import combinations
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v13_array as V13A   # noqa: E402

OUT = Path('experiments/results/ap6-queens-onto-er')
n = k = 8


def onto_er(x, r, a, fresh, proof):
    G = [x(r, c, a) for c in range(n)]
    pig = list(range(n))
    holes = [b for b in range(k) if b != a]
    p = {(i, j): x(r, i, j) for i in pig for j in holes}
    while len(holes) > 1:
        H, P = holes[-1], pig[-1]
        pig2, holes2 = pig[:-1], holes[:-1]
        q = {}
        for i in pig2:
            for j in holes2:
                t = fresh('and', [p[(i, H)], p[(P, j)]])
                q[(i, j)] = fresh('or', [p[(i, j)], t])
        for i in pig2:
            proof.append([q[(i, j)] for j in holes2] + G)
        for j in holes2:
            for i, kk in combinations(pig2, 2):
                proof.append([-q[(i, j)], -p[(kk, j)]])
                proof.append([-q[(kk, j)], -p[(i, j)]])
                proof.append([-q[(i, j)], -q[(kk, j)]])
        pig, holes, p = pig2, holes2, q
    proof.append(list(G))


def certificate():
    import experiments.claude_ah4_mycielski as AH4
    import experiments.claude_ak4_queens_colouring as AK4
    import experiments.claude_an7_queens_partition as AN7
    import experiments.claude_v89_fast_cdcl as V89
    V, E = AK4.queens(n)
    cnf = AH4.colouring(V, E, k)
    x = lambda r, c, a: (r * n + c) * k + a + 1
    sols = AN7.solutions()
    defs, proof = [], []
    top = [V * k]
    info = {}

    def fresh(op, ls):
        top[0] += 1
        defs.append([top[0], op, ls])
        return top[0]
    t = time.process_time()
    for r in range(n):
        for a in range(k):
            onto_er(x, r, a, fresh, proof)
    info['onto_lines'] = len(proof)
    info['onto_defs'] = len(defs)
    S = {(a, s): fresh('and', [x(r, s[r], a) for r in range(n)]) for a in range(k) for s in sols}
    U = {s: fresh('or', [S[(a, s)] for a in range(k)]) for s in sols}
    n0 = len(proof)
    for a in range(k):
        def node(pp):
            ext = [s for s in sols if s[:len(pp)] == tuple(pp)]
            head = [-x(i, c, a) for i, c in enumerate(pp)]
            if len(pp) == n:
                proof.append(head + [S[(a, tuple(pp))]])
                return
            for c in range(n):
                rr = len(pp)
                if all(c != pc and abs(c - pc) != rr - pr for pr, pc in enumerate(pp)):
                    node(pp + [c])
            proof.append(head + [S[(a, s)] for s in ext])
        node([])
    info['class_lines'] = len(proof) - n0
    n0 = len(proof)
    for v in range(V):
        r, c = divmod(v, n)
        has = [s for s in sols if s[r] == c]
        for a in range(k):
            proof.append([-x(r, c, a)] + [S[(a, s)] for s in has])
        proof.append([U[s] for s in has])
    info['cover_lines'] = len(proof) - n0
    n0 = len(proof)
    inter = [(s, t2) for s, t2 in combinations(sols, 2) if any(s[r] == t2[r] for r in range(n))]
    for s, t2 in inter:
        for a in range(k):
            proof.append([-S[(a, s)], -U[t2]])
        proof.append([-U[s], -U[t2]])
    info['disjoint_lines'] = len(proof) - n0
    ucnf = [[U[s] for s in sols if s[r] == c] for r in range(n) for c in range(n)] + [[-U[s], -U[t2]] for s, t2 in inter]
    st, pr = V89.cdcl([list(c) for c in ucnf], Counter())
    assert st == 'UNSAT'
    proof.extend(list(line) for line in pr)
    info['exact_cover_lines'] = len(pr)
    info['build_cpu'] = round(time.process_time() - t, 2)
    return cnf, defs, proof, info


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.process_time()
    cnf, defs, proof, info = certificate()
    t1 = time.process_time()
    ok, why = V13A.check_extended([tuple(c) for c in cnf], dict(defs=defs, proof=proof))
    t2 = time.process_time()
    out = dict(info, clauses=len(cnf), defs=len(defs), lines=len(proof), under_50k_lines=len(proof) < 50000,
               check_cpu=round(t2 - t1, 2), check_under_60s=(t2 - t1) < 60, verified=ok, reason=why,
               total_cpu=round(t2 - t0, 2), load=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def hinted():
    import experiments.claude_an6_fast_hints as AN6
    import verify_certificate_v13_hints as V13H
    cnf, defs, proof, info = certificate()
    cl = [tuple(c) for c in cnf]
    t = time.process_time()
    hp = AN6.hint_fast(cl, defs, proof)
    gen = time.process_time() - t
    t = time.process_time()
    r = V13H.check_hinted(cl, dict(defs=defs, proof=hp))
    out = dict(lines=len(proof), gen_cpu=round(gen, 2), hinted=r, check_cpu=round(time.process_time() - t, 2), load=os.getloadavg())
    (OUT / 'hinted.json').write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, default=str))


if __name__ == '__main__':
    hinted() if sys.argv[1:] == ['hinted'] else main()
