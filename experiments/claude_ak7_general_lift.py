"""AK7: AI8's lifting from any base graph -- refute mu^j(G) at chi(G) + j - 1 colours from a RUP refutation of G at
chi(G) - 1 colours (verifier v13).

mu(G) as AH4 builds it (copy 0..n-1, shadow n + v adjacent to the copy neighbours of v, apex 2n adjacent to every
shadow); chi(mu(G)) = chi(G) + 1. Bases: C7, C9 (chi 3), K4 (chi 4), Petersen (chi 3); j = 1, 2, 3.
Certificate: AI8's levels (per apex colour c: definitions p, y; ALO / AMO / edge lemmas over y; recursion; closure) down
to G, where the base refutation's lines (V89 CDCL on AH4.colouring(G, chi(G) - 1), its proof checked by check_rup on
its own) are emitted with every base literal x(v, a) replaced by the level's literal X[(v, a)] and the guard appended.
Why the base lines stay RUP: at the bottom, G's colouring clauses over X are present as guarded lemma lines; with the
guard literals false, propagation on them equals propagation on G's own clauses (renamed), and further clauses only
strengthen it -- the same argument as AK1's.
Clock: build + v13 check in one 10 s CPU slice per instance (base proof included); instances over the clock are re-run
uncapped to report their full cost.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ak7_general_lift
Written by Opus (Claude Opus 5.5) for todo.md task AK7.
"""
from collections import Counter
from itertools import combinations
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate as VC        # noqa: E402
import verify_certificate_v13 as V13   # noqa: E402

OUT = Path('experiments/results/ak7-general-lift')
CAP = 10.0


def mu(n, E):
    E2 = set(E)
    for a, b in E:
        E2.add((a, n + b))
        E2.add((b, n + a))
    for j in range(n):
        E2.add((n + j, 2 * n))
    return 2 * n + 1, sorted({(min(a, b), max(a, b)) for a, b in E2})


def bases():
    cyc = lambda m: (m, [(i, (i + 1) % m) if i < (i + 1) % m else ((i + 1) % m, i) for i in range(m)])
    pet = (10, sorted({(min(a, b), max(a, b)) for a, b in
                       [(i, (i + 1) % 5) for i in range(5)] + [(i, i + 5) for i in range(5)] + [(5 + i, 5 + (i + 2) % 5) for i in range(5)]}))
    return {'C7': (cyc(7), 3), 'C9': (cyc(9), 3), 'K4': ((4, [(a, b) for a, b in combinations(range(4), 2)]), 4), 'Petersen': (pet, 3)}


def base_proof(n, E, k):
    import experiments.claude_ah4_mycielski as AH4
    import experiments.claude_v89_fast_cdcl as V89
    cnf = AH4.colouring(n, E, k)
    st, proof = V89.cdcl([list(c) for c in cnf], Counter())
    assert st == 'UNSAT'
    ok, _ = VC.check_rup(VC.normalize([list(c) for c in cnf]), proof)
    assert ok
    return proof


def certificate(name, j):
    import experiments.claude_ah4_mycielski as AH4
    (n0, E0), chi = bases()[name]
    graphs = [(n0, E0)]
    for _ in range(j):
        graphs.append(mu(*graphs[-1]))
    k0 = chi - 1
    bp = base_proof(n0, E0, k0)
    n, E = graphs[-1]
    k = k0 + j
    defs, proof = [], []
    top = [n * k]

    def fresh(op, ls):
        top[0] += 1
        defs.append([top[0], op, ls])
        return top[0]

    def level(li, K, X, guard):
        if li == 0:                                     # base: G's refutation over X, colours K (in order)
            for line in bp:
                out = []
                for l in line:
                    v, a = (abs(l) - 1) // k0, (abs(l) - 1) % k0
                    lit = X[(v, K[a])]
                    out.append(lit if l > 0 else -lit)
                proof.append(out + guard)
            if bp and bp[-1]:
                proof.append(list(guard))
            return
        m, Em = graphs[li - 1]
        apex = 2 * m
        for c in K:
            K2 = [a for a in K if a != c]
            g2 = guard + [-X[(apex, c)]]
            Y, P = {}, {}
            for v in range(m):
                for a in K2:
                    P[(v, a)] = fresh('and', [X[(v, c)], X[(m + v, a)]])
                    Y[(v, a)] = fresh('or', [X[(v, a)], P[(v, a)]])
            for v in range(m):
                proof.append([Y[(v, a)] for a in K2] + g2)
                for a, b in combinations(K2, 2):
                    proof.append([-X[(v, a)], -Y[(v, b)]] + g2)
                    proof.append([-P[(v, a)], -Y[(v, b)]] + g2)
                    proof.append([-Y[(v, a)], -Y[(v, b)]] + g2)
            for v, w in Em:
                for a in K2:
                    proof.append([-X[(v, a)], -Y[(w, a)]] + g2)
                    proof.append([-P[(v, a)], -Y[(w, a)]] + g2)
                    proof.append([-Y[(v, a)], -Y[(w, a)]] + g2)
            level(li - 1, K2, Y, g2)
        proof.append(list(guard))

    X = {(v, a): v * k + a + 1 for v in range(n) for a in range(k)}
    level(j, list(range(k)), X, [])
    return AH4.colouring(n, E, k), defs, proof, dict(base_lines=len(bp), vertices=n, edges=len(E), colours=k)


def run(name, j):
    def go():
        cnf, defs, proof, info = certificate(name, j)
        ok, why = V13.check_extended([tuple(c) for c in cnf], dict(defs=defs, proof=proof))
        return dict(info, clauses=len(cnf), defs=len(defs), lines=len(proof), verified=ok, reason=why)
    import experiments.claude_v93_cdcl_slice as V93
    t0 = time.process_time()
    try:
        r = V93.run_slice(go, CAP)
    except (V93.Slice, TimeoutError):
        r = None
    if r is not None:
        r.update(result='UNSAT' if r['verified'] else 'UNSAT_unchecked', cpu=round(time.process_time() - t0, 3))
    else:                                           # run_slice returns None on expiry
        r = dict(result='timeout', cpu=round(time.process_time() - t0, 3))
        t1 = time.process_time()
        u = go()
        r['uncapped'] = dict(u, cpu=round(time.process_time() - t1, 3))
    return dict(base=name, j=j, **r)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for name in bases():
        for j in (1, 2, 3):
            r = run(name, j)
            rows.append(r)
            print(json.dumps(r), flush=True)
    s = dict(load=os.getloadavg(), instances=len(rows), within_clock=sum(r['result'] == 'UNSAT' for r in rows),
             verified_uncapped=sum(r.get('uncapped', {}).get('verified', False) for r in rows),
             unchecked=sum(r['result'] == 'UNSAT_unchecked' for r in rows))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
