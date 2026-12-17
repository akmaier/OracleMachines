"""AS12: AP6's Q8 / 8 certificate with the disjointness part cut to an unsatisfiable core.
The row's first idea -- one RUP line (-u(s) v -u(t)) per intersecting pair -- does not hold: with u(s), u(t) true no
definition clause becomes unit (both are ORs), so the 8 per-colour lines (-s(a, s) v -u(t)) stay necessary. Instead
the exact cover is refuted over a core of the disjointness pairs: starting from all 2,560 intersecting pairs (shuffled
with random.Random(0)), chunks are dropped while V89 still refutes the 64 cover clauses plus the remaining pairs
(halving chunk sizes down to 1). Only the core's pairs get disjointness lemmas (8 + 1 lines each), and the exact-cover
proof is V89's refutation of cover + core. Everything else is AP6's certificate (ER onto lemmas, class lemmas, cover
lemmas). Checked by verify_certificate_v13_array.check_extended and, with AN6's hints, by v13_hints.check_hinted.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_as12_queens_core
Written by Opus (Claude Opus 5.5) for todo.md task AS12.
"""
from collections import Counter
from itertools import combinations
import json
import os
from pathlib import Path
import random
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v13_array as V13A   # noqa: E402
import verify_certificate_v13_hints as V13H   # noqa: E402

OUT = Path('experiments/results/as12-queens-core')
n = k = 8


def core(sols, inter, V89):
    U = {s: i + 1 for i, s in enumerate(sols)}
    cover = [[U[s] for s in sols if s[r] == c] for r in range(n) for c in range(n)]
    keep = list(inter)
    random.Random(0).shuffle(keep)
    chunk = len(keep) // 2
    while chunk >= 1:
        i = 0
        while i < len(keep):
            trial = keep[:i] + keep[i + chunk:]
            st, _ = V89.cdcl(cover + [[-U[s], -U[t]] for s, t in trial], Counter())
            if st == 'UNSAT':
                keep = trial
            else:
                i += chunk
        chunk //= 2
    return keep


def certificate():
    import experiments.claude_ah4_mycielski as AH4
    import experiments.claude_ak4_queens_colouring as AK4
    import experiments.claude_an7_queens_partition as AN7
    import experiments.claude_ap6_queens_onto_er as AP6
    import experiments.claude_v89_fast_cdcl as V89
    V, E = AK4.queens(n)
    cnf = AH4.colouring(V, E, k)
    x = lambda r, c, a: (r * n + c) * k + a + 1
    sols = AN7.solutions()
    defs, proof, info = [], [], {}
    top = [V * k]

    def fresh(op, ls):
        top[0] += 1
        defs.append([top[0], op, ls])
        return top[0]
    t = time.process_time()
    for r in range(n):
        for a in range(k):
            AP6.onto_er(x, r, a, fresh, proof)
    info['onto_lines'] = len(proof)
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
    t1 = time.process_time()
    inter = [(s, t2) for s, t2 in combinations(sols, 2) if any(s[r] == t2[r] for r in range(n))]
    kept = core(sols, inter, V89)
    info.update(intersecting_pairs=len(inter), core_pairs=len(kept), core_cpu=round(time.process_time() - t1, 1))
    n0 = len(proof)
    for s, t2 in kept:
        for a in range(k):
            proof.append([-S[(a, s)], -U[t2]])
        proof.append([-U[s], -U[t2]])
    info['disjoint_lines'] = len(proof) - n0
    ucnf = [[U[s] for s in sols if s[r] == c] for r in range(n) for c in range(n)] + [[-U[s], -U[t2]] for s, t2 in kept]
    st, pr = V89.cdcl([list(c) for c in ucnf], Counter())
    assert st == 'UNSAT'
    proof.extend(list(line) for line in pr)
    info['exact_cover_lines'] = len(pr)
    info['build_cpu'] = round(time.process_time() - t, 2)
    return cnf, defs, proof, info


def main():
    import experiments.claude_an6_fast_hints as AN6
    OUT.mkdir(parents=True, exist_ok=True)
    cnf, defs, proof, info = certificate()
    cl = [tuple(c) for c in cnf]
    t = time.process_time()
    ok, why = V13A.check_extended(cl, dict(defs=defs, proof=proof))
    t1 = time.process_time()
    hp = AN6.hint_fast(cl, defs, proof)
    t2 = time.process_time()
    hk = V13H.check_hinted(cl, dict(defs=defs, proof=hp))
    t3 = time.process_time()
    out = dict(info, defs=len(defs), lines=len(proof), under_75k=len(proof) < 75000, array_check=[bool(ok), why],
               array_check_cpu=round(t1 - t, 2), hint_gen_cpu=round(t2 - t1, 2), hinted_check=hk, hinted_check_cpu=round(t3 - t2, 2),
               load=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, default=str))


if __name__ == '__main__':
    main()
