"""AA14: when may a common-neighbour factorization safely replace an edge predicate inside a CNF?

Edge predicate of a bipartite graph G = (L, R, E) on selector variables x (OpenGoat Note 1):  E(x) = OR_{uv in E} (x_u and x_v).
Encodings with explicit boundary variables (x and the output e):
  orig    Tseitin: y_uv <-> (x_u and x_v) per edge, e <-> OR y_uv                     (3|E| + |E| + 1 clauses)
  fact    the common-neighbour factorization: l <-> OR_L x, r <-> OR_R x, e <-> (l and r)   (|L| + |R| + 5 clauses)
Projected relation: for every boundary assignment of x (2^(|L|+|R|)), the set of e values extendable to a model of the
encoding (unit propagation decides it: x fixed determines every auxiliary and e). The replacement is safe inside a CNF
F(x, e) iff the two projections agree on every boundary assignment F's other clauses allow.
Graphs: K_{a,b} for a, b in {2, 3, 4}; K_{a,b} minus one edge (u0, v0); the same minus-one-edge graph inside a guarded CNF
whose selector-frontier guard (-x_u0 v -x_v0 v OR_{w not in {u0, v0}} x_w) forbids selecting exactly u0 and v0 on their own.
Costs: checking = boundary assignments x propagation; expansion = clauses of each encoding.
One original decision: F = guard and (e) and "at most one left selector" (pairwise) and "at most one right selector",
decided on the factored encoding by V89, its model's x part extended to the original encoding by propagation and
checked against every original clause (SAT), or the original encoding refuted by V89 with a RUP check (UNSAT).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aa14_edge_factor
Written by Opus (Claude Opus 5.5) for todo.md task AA14.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import time

import experiments.claude_v89_fast_cdcl as V89

import sys
sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/aa14-edge-factor')


def encode(L, Rt, E, mode):
    """Variables: x_w = w (1..|L|+|R|), e = |L|+|R|+1, auxiliaries after."""
    nx = len(L) + len(Rt)
    e = nx + 1
    nxt = [e + 1]

    def fresh():
        nxt[0] += 1
        return nxt[0] - 1
    cl = []
    if mode == 'orig':
        ys = []
        for u, v in E:
            y = fresh()
            ys.append(y)
            cl += [(-y, u), (-y, v), (y, -u, -v)]
        cl += [(-e,) + tuple(ys)] + [(e, -y) for y in ys]
    else:
        l, r = fresh(), fresh()
        cl += [(-l,) + tuple(L)] + [(l, -u) for u in L]
        cl += [(-r,) + tuple(Rt)] + [(r, -v) for v in Rt]
        cl += [(-e, l), (-e, r), (e, -l, -r)]
    return cl, e


def up_values(cl, units):
    """Values of e extendable: try e = 0 / 1 with the x units; Tseitin auxiliaries are forced, so unit propagation decides."""
    val = {}
    for l in units:
        val[abs(l)] = l > 0
    changed = True
    while changed:
        changed = False
        for c in cl:
            free, sat = [], False
            for l in c:
                v = val.get(abs(l))
                if v is None:
                    free.append(l)
                elif v == (l > 0):
                    sat = True
                    break
            if sat:
                continue
            if not free:
                return None
            if len(free) == 1:
                val[abs(free[0])] = free[0] > 0
                changed = True
    return val


def projection(cl, e, nx):
    out = {}
    for bits in product((False, True), repeat=nx):
        units = [i + 1 if b else -(i + 1) for i, b in enumerate(bits)]
        ok = set()
        for ev in (False, True):
            if up_values(cl, units + [e if ev else -e]) is not None:
                ok.add(ev)
        out[bits] = frozenset(ok)
    return out


def guard_ok(bits, u0, v0, nx):
    sel = {i + 1 for i, b in enumerate(bits) if b}
    return not (u0 in sel and v0 in sel and not (sel - {u0, v0}))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for a in (2, 3, 4):
        for b in (2, 3, 4):
            L, Rt = list(range(1, a + 1)), list(range(a + 1, a + b + 1))
            full = [(u, v) for u in L for v in Rt]
            u0, v0 = L[0], Rt[0]
            for graph, E in (('complete', full), ('minus_one_edge', [x for x in full if x != (u0, v0)])):
                t0 = time.process_time()
                co, eo = encode(L, Rt, E, 'orig')
                cf, ef = encode(L, Rt, E, 'fact')
                po, pf = projection(co, eo, a + b), projection(cf, ef, a + b)
                check_cpu = time.process_time() - t0
                diff = [bits for bits in po if po[bits] != pf[bits]]
                diff_guarded = [bits for bits in diff if guard_ok(bits, u0, v0, a + b)]
                rows.append(dict(a=a, b=b, graph=graph, edges=len(E), boundary=2 ** (a + b), orig_clauses=len(co), fact_clauses=len(cf),
                                 disagreements=len(diff), disagreement=[[i + 1 for i, x in enumerate(bits) if x] for bits in diff][:3],
                                 disagreements_under_guard=len(diff_guarded), check_cpu=round(check_cpu, 4)))
                print(json.dumps(rows[-1]), flush=True)
    # one original decision on a guarded CNF (minus one edge, a = b = 3)
    a = b = 3
    L, Rt = [1, 2, 3], [4, 5, 6]
    E = [(u, v) for u in L for v in Rt if (u, v) != (1, 4)]
    decisions = []
    for name, extra in (('sat: e, at most one per side', []), ('unsat: e, at most one per side, only u0 and v0 allowed', [(-2,), (-3,), (-5,), (-6,)])):
        side = []
        for S in (L, Rt):
            side += [(-p, -q) for i, p in enumerate(S) for q in S[i + 1:]]
        guard = [(-1, -4) + tuple(w for w in L + Rt if w not in (1, 4))]
        co, eo = encode(L, Rt, E, 'orig')
        cf, ef = encode(L, Rt, E, 'fact')
        Fo = co + guard + [(eo,)] + side + extra
        Ff = cf + guard + [(ef,)] + side + extra
        t0 = time.process_time()
        st, res = V89.cdcl([tuple(c) for c in Ff], Counter())
        fact_cpu = time.process_time() - t0
        d = dict(case=name, fact_clauses=len(Ff), orig_clauses=len(Fo), fact_answer=st, fact_cpu=round(fact_cpu, 4))
        if st == 'SAT':
            xs = [w if res.get(w) else -w for w in L + Rt]
            val = up_values(co, xs + [eo])
            ok = val is not None and all(any(val.get(abs(l)) == (l > 0) for l in c) for c in Fo)
            d.update(original_model_checked=ok, selected=[w for w in L + Rt if res.get(w)])
        else:
            st2, res2 = V89.cdcl([tuple(c) for c in Fo], Counter())
            ok, why = VC.check_rup(VC.normalize([list(c) for c in Fo]), [list(c) for c in res2]) if st2 == 'UNSAT' else (False, 'orig SAT')
            d.update(original_refutation_checked=ok, original_answer=st2)
        decisions.append(d)
        print(json.dumps(d), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, decisions=decisions), indent=1))


if __name__ == '__main__':
    main()
