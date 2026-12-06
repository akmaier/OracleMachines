"""Minimum number of Boolean centers for a biclique missing a d-matching, with universal ports.

Graph M(d; p, q): left L = {a_1..a_d} + p universal ports, right R = {b_1..b_d} + q
universal ports, all L x R edges except the d independent pairs a_i b_i.
t centers reproduce a group's conflict graph exactly iff its edge set is a
union of t bicliques (claude_selector_conflicts: one center = one biclique), so
the minimum is the biclique cover number bc(M).

Claim (proved in research/claude-matching-cover.md):
  with universal ports on both sides, d = 0 -> 1 and d = 1 -> 2;
  d >= 2 -> the least t with C(t, floor(t/2)) >= d   (independent of p, q >= 0).

This script
  1. computes bc exactly with Z3 (SAT at t, UNSAT at t-1) for d = 0..10 and
     universal ports (p, q) in {(1,1), (2,1), (2,3)}, plus (0,0) for d >= 2;
  2. checks the explicit half-size-subset cover attaining the bound;
  3. on matching_copy from measure_cnf_two_centers (holes = 1..4, SAT and UNSAT
     seeds, signed presentation 42913 and identity), derives each group's
     conflict graph from the binary clauses, recognizes the missing-matching
     shape, computes bc with Z3, compares with the formula, replaces the group
     by the explicit centers and checks the group-local constraint is unchanged
     (quantifier-free Shannon expansion, as in claude_selector_conflicts), and
     checks the verdicts with Z3.

Run from the repository root: python3 -m experiments.claude_matching_cover
Written by the Claude assistant.
"""
from collections import Counter, defaultdict
from itertools import combinations, product
from math import comb
import json

import z3

from experiments.claude_selector_conflicts import (
    conflict_graph, expr, groups, normalize, solve, zpool)
from experiments.measure_cnf_binary_block_join import presentation
from experiments.measure_cnf_two_centers import matching_copy

CUBE = list(product((1, -1), (2, -2), (3, -3)))


def formula(d, p=1, q=1):
    if d == 0:
        return int(p > 0 and q > 0)
    if d == 1:
        return int(p > 0) + int(q > 0)
    t = 1
    while comb(t, t // 2) < d:
        t += 1
    return t


def abstract(d, p, q):
    L = [('a', i) for i in range(d)] + [('u', i) for i in range(p)]
    R = [('b', i) for i in range(d)] + [('w', i) for i in range(q)]
    edges = {(l, r) for l in L for r in R if not (l[0] == 'a' and r[0] == 'b' and l[1] == r[1])}
    return L, R, edges


def exact_cover(L, R, edges, t):
    """Z3: can E be written as a union of t bicliques A_j x B_j (A_j in L, B_j in R)?"""
    x = {(v, j): z3.Bool(f'x_{v}_{j}') for v in L + R for j in range(t)}
    s = z3.Solver()
    for l in L:
        for r in R:
            if (l, r) not in edges:
                s.add([z3.Not(z3.And(x[l, j], x[r, j])) for j in range(t)])
            else:
                s.add(z3.Or([z3.And(x[l, j], x[r, j]) for j in range(t)]) if t else z3.BoolVal(False))
    status = s.check()
    assert status in (z3.sat, z3.unsat)
    return status == z3.sat


def bc(L, R, edges):
    t = 0
    while not exact_cover(L, R, edges, t):
        t += 1
    assert t == 0 or not exact_cover(L, R, edges, t - 1)
    return t


def explicit(L_match, R_match, L_univ, R_univ, t):
    """Half-size supports: a_i in A_j iff j in S_i; b_i in B_j iff j not in S_i."""
    d = len(L_match)
    if not t:
        return []
    if d == 0:
        return [(set(L_univ), set(R_univ))]
    if d == 1 and not R_univ:
        return [(set(L_univ), set(R_match))]
    k = max(1, t // 2)
    supports = list(combinations(range(t), k))[:d]
    assert len(supports) == d
    return [({a for a, S in zip(L_match, supports) if j in S} | set(L_univ),
             {b for b, S in zip(R_match, supports) if j not in S} | set(R_univ))
            for j in range(t)]


def covers_exactly(bicliques, edges):
    got = {(a, b) for A, B in bicliques for a in A for b in B}
    return got == edges


def shape(edges):
    """Recognize a biclique minus a matching on the vertices incident to an edge."""
    adj = defaultdict(set)
    for e in edges:
        if len(set(e)) != 2 or len(e) != 2:
            return None
        u, v = e
        adj[u].add(v)
        adj[v].add(u)
    side = {}
    for start in sorted(adj, key=abs):
        if start in side:
            continue
        side[start] = 0
        stack = [start]
        while stack:
            u = stack.pop()
            for v in adj[u]:
                if v not in side:
                    side[v] = 1 - side[u]
                    stack.append(v)
                elif side[v] == side[u]:
                    return None
    L = sorted((v for v in side if side[v] == 0), key=abs)
    R = sorted((v for v in side if side[v] == 1), key=abs)
    missing = [(l, r) for l in L for r in R if r not in adj[l]]
    ls, rs = [l for l, _ in missing], [r for _, r in missing]
    if len(set(ls)) != len(ls) or len(set(rs)) != len(rs):
        return None                                  # missing edges not independent
    return ls, rs, [l for l in L if l not in ls], [r for r in R if r not in rs], L, R


def local_equal(cnf, group, centers):
    """Group constraint before and after, as functions of the partner literals."""
    members = set(group)
    local_old = [c for c in cnf if members & {abs(l) for l in c}]
    top = max(abs(l) for c in cnf for l in c)
    new_vars, local_new = [], []
    for j, (A, B) in enumerate(centers):
        c = top + 1 + j
        new_vars.append(c)
        local_new += [(-a, c) for a in A] + [(-b, -c) for b in B]
    pool = zpool(local_old + local_new)

    def exists(var, clauses):
        body = expr(pool, clauses)
        return z3.Or(z3.substitute(body, (pool[var], z3.BoolVal(True))),
                     z3.substitute(body, (pool[var], z3.BoolVal(False))))
    old = z3.And([exists(y, [c for c in local_old if y in map(abs, c)]) for y in group])
    new = z3.And([exists(c, [cl for cl in local_new if c in map(abs, cl)]) for c in new_vars])
    s = z3.Solver()
    s.add(z3.Xor(old, new))
    rest = [c for c in cnf if not members & {abs(l) for l in c}]
    return s.check() == z3.unsat, rest + local_new


def construction_rows():
    rows = []
    for sat, seed in ((True, []), (False, CUBE)):
        for holes in (1, 2, 3, 4):
            for shuffle in (None, 42913):
                raw, _ = presentation(matching_copy(seed, holes), shuffle)
                cnf = normalize(raw)
                prof, reduced, ok = Counter(), cnf, True
                for group, nbhd in groups(cnf):
                    edges = conflict_graph(nbhd)
                    sh = shape(edges)
                    assert sh is not None, 'not a biclique minus a matching'
                    ls, rs, lu, ru, L, R = sh
                    d = len(ls)
                    assert d == holes and lu and ru
                    oriented = {(l, r) for l in L for r in R if frozenset((l, r)) in edges}
                    assert len(oriented) == len(edges)
                    t_solver = bc(L, R, oriented)
                    t_formula = formula(d, len(lu), len(ru))
                    cover = explicit(ls, rs, lu, ru, t_formula)
                    assert covers_exactly(cover, oriented)
                    same, reduced = local_equal(reduced, group, cover)
                    ok &= same
                    prof[(d, len(lu), len(ru), t_solver, t_formula)] += 1
                    assert t_solver == t_formula
                truth, _ = solve(cnf)
                merged, _ = solve(reduced)
                assert truth == sat and merged == sat and ok
                rows.append(dict(sat=sat, holes=holes, shuffle=shuffle, clauses=len(cnf),
                                 reduced_clauses=len(reduced),
                                 groups={f'd={k[0]} univ={k[1]}x{k[2]} bc={k[3]} formula={k[4]}': v
                                         for k, v in sorted(prof.items())},
                                 local_constraints_equal=ok, verdict_preserved=True))
    return rows


def abstract_row(d, p, q):
    L, R, E = abstract(d, p, q)
    t = bc(L, R, E)
    expected = formula(d, p, q)
    cover = explicit(L[:d], R[:d], L[d:], R[d:], expected)
    assert len(cover) == t == expected and covers_exactly(cover, E)
    return dict(d=d, ports=f'{p}x{q}', bc_solver=t, formula=expected, explicit_cover_exact=True)


def recognition_control():
    # Generate every allowed graph independently from every bipartition and
    # every partial matching on five labels, including unused isolated labels.
    vertices = tuple(range(1, 6))
    pairs = list(combinations(vertices, 2))
    allowed = set()
    for roles in product(('unused', 'left', 'right'), repeat=len(vertices)):
        left = [v for v, role in zip(vertices, roles) if role == 'left']
        right = [v for v, role in zip(vertices, roles) if role == 'right']
        cross = {tuple(sorted((l, r))) for l, r in product(left, right)}
        for size in range(min(len(left), len(right)) + 1):
            for removed in combinations(cross, size):
                if len({v for edge in removed for v in edge}) == 2 * size:
                    allowed.add(frozenset(cross.difference(removed)))
    accepted = 0
    for mask in range(1 << len(pairs)):
        edges = {e for i, e in enumerate(pairs) if mask & (1 << i)}
        found = shape(edges)
        assert (found is not None) == (frozenset(edges) in allowed)
        if found is not None:
            ls, rs, lu, ru, left, right = found
            cover = explicit(ls, rs, lu, ru, formula(len(ls), len(lu), len(ru)))
            assert {tuple(sorted(e)) for a, b in cover for e in product(a, b)} == edges
            assert set(left + right) == {v for e in edges for v in e}
            accepted += 1
    assert shape({(1, 2), (3, 4)}) is not None
    assert shape({(1, 2), (3, 4), (5, 6)}) is None
    return dict(graphs=1 << len(pairs), accepted=accepted, three_disjoint_edges_rejected=True)


def main():
    table = []
    for d in range(0, 11):
        for p, q in ((1, 1), (2, 1), (2, 3)) + (((0, 0),) if d >= 2 else ()):
            table.append(abstract_row(d, p, q))
    boundary = [abstract_row(d, p, q) for d in (0, 1) for p, q in ((0, 0), (0, 2), (2, 0))]
    print(json.dumps(dict(abstract=table, construction=construction_rows(), boundary=boundary,
                          recognition=recognition_control()), indent=1))


if __name__ == '__main__':
    main()
