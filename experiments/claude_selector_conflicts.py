"""One Boolean center for a group of damaged twins, decided by the selector conflict graph.

Setting. A twin y occurs only in binary clauses (-s v y) for s in P(y) and
(-s v -y) for s in N(y). Twins of one group share selector partners; groups
are the connected components of "shares a partner variable" among
binary-only variables. Conflicts are derived from binary clauses alone:
selectors u, v conflict iff some twin y has u in P(y) and v in N(y) (or
vice versa). The group's conflict graph is G = union over y of K(P(y), N(y)).

Lemma. For a selector assignment S (the true selectors), the group's twin
clauses can be satisfied iff S is an independent set of G.
  Each twin is constrained only by its own binary clauses: it must be true if
  S meets P(y) and false if S meets N(y), which is possible iff S does not meet
  both, i.e. S contains no edge of K(P(y), N(y)).
A single center c with neighbourhoods (A, B) therefore allows exactly the
independent sets of K(A, B). Two graphs on the same vertices have the same
independent sets iff they have the same edges (a 2-set is independent iff it
is not an edge). Hence:

Theorem (consistent singletons, one enabling sign per selector variable).
Replacing the group by one center preserves every feasible selector
assignment (of the group's local constraint) iff E(G) = E(K(A, B)) for some
A, B, i.e. iff G minus isolated selectors is complete bipartite or empty.
Then the center gets P(c) = A, N(c) = B, and a model lifts by
y := [S meets P(y)] for every twin y (never in conflict, by the lemma).
Globally, equality of the local constraint suffices for equal projections
onto all non-twin variables; whether a non-edge pair is actually lost
globally depends on the rest of the formula, so the control exhibits a
concrete global witness.

The script:
  * runs damaged_copy (and anchor=True) from measure_cnf_selector_projection
    on the SAT seed [] and the UNSAT cube seed, presentations None/42/7/2026;
  * finds groups, builds G, tests complete-bipartiteness, replaces each group
    by its center, and checks with Z3: equal verdicts, and equal projections
    onto the non-twin variables via quantifier-free (Shannon-expanded) queries
    (F' and not Exists twins: F) and (F and not Exists center: F'), group by group;
    SAT models of the reduced formula lift by the rule above;
  * control: on the SAT seed, edits one group so that G is connected,
    bipartite and incomplete; forcing a center then loses a concrete selector
    assignment that extends to the original formula (Z3 witness).

Run from the repository root: python3 -m experiments.claude_selector_conflicts
Written by the Claude assistant; no existing file is modified.
"""
from collections import defaultdict
from itertools import product
import json

import z3

from experiments.measure_cnf_binary_block_join import presentation
from experiments.measure_cnf_selector_projection import damaged_copy

SHUFFLES = (None, 42, 7, 2026)
CUBE = list(product((1, -1), (2, -2), (3, -3)))


def normalize(raw):
    out = set()
    for c in raw:
        s = frozenset(c)
        if not any(-l in s for l in s):
            out.add(tuple(sorted(s, key=lambda l: (abs(l), l))))
    return sorted(out)


def groups(cnf):
    """Binary-only variables y with literal neighbourhoods, grouped by shared partners.

    A clause (a v y) means: the partner literal -a forces y true, so -a is in P(y);
    (a v -y) puts -a in N(y). Signs of partners are kept, so signed shuffles of
    selectors and twins are handled uniformly.
    """
    long_vars, P, N = set(), defaultdict(set), defaultdict(set)
    for c in cnf:
        if len(c) != 2:
            long_vars.update(abs(l) for l in c)
    binary_vars = {abs(l) for c in cnf if len(c) == 2 for l in c}
    candidates = binary_vars - long_vars
    for c in cnf:
        if len(c) == 2:
            for y_lit, other in ((c[0], c[1]), (c[1], c[0])):
                if abs(y_lit) in candidates and abs(other) in long_vars:
                    (P if y_lit > 0 else N)[abs(y_lit)].add(-other)
    twins = {y for y in candidates
             if all(abs(l) in long_vars or abs(l) == y
                    for c in cnf if len(c) == 2 and y in map(abs, c) for l in c)}
    parent = {y: y for y in twins}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    owner = {}
    for y in sorted(twins):
        for lit in P[y] | N[y]:
            s = abs(lit)
            if s in owner:
                parent[find(y)] = find(owner[s])
            else:
                owner[s] = y
    out = defaultdict(list)
    for y in twins:
        out[find(y)].append(y)
    return [(sorted(g), {y: (frozenset(P[y]), frozenset(N[y])) for y in g}) for g in out.values()]


def conflict_graph(nbhd):
    edges = set()
    for p, n in nbhd.values():
        edges.update(frozenset((u, v)) for u in p for v in n)
    return edges


def biclique(edges):
    """Return (A, B) with E(K(A,B)) == edges, () for no edges, or None."""
    if not edges:
        return ()
    adj = defaultdict(set)
    for e in edges:
        u, v = tuple(e)
        adj[u].add(v)
        adj[v].add(u)
    start = min(adj)
    side = {start: 0}
    stack = [start]
    while stack:
        u = stack.pop()
        for v in adj[u]:
            if v not in side:
                side[v] = 1 - side[u]
                stack.append(v)
            elif side[v] == side[u]:
                return None                      # odd cycle: not bipartite
    if len(side) != len(adj):
        return None                              # disconnected non-isolated part
    A = {v for v, s in side.items() if s == 0}
    B = {v for v, s in side.items() if s == 1}
    return (A, B) if len(edges) == len(A) * len(B) else None


def zpool(cnf, pool=None):
    pool = {} if pool is None else pool
    for c in cnf:
        for l in c:
            pool.setdefault(abs(l), z3.Bool(f'x{abs(l)}'))
    return pool


def expr(pool, cnf):
    return z3.And([z3.Or([pool[abs(l)] if l > 0 else z3.Not(pool[abs(l)]) for l in c]) for c in cnf])


def replace_group(cnf, group, nbhd, center):
    A, B = center if center else (set().union(*(p | n for p, n in nbhd.values())), set())
    members = set(group)
    rest = [c for c in cnf if not members & {abs(l) for l in c}]
    c = max(abs(l) for cl in cnf for l in cl) + 1
    new = [(-a, c) for a in sorted(A)] + [(-b, -c) for b in sorted(B)]   # a, b are literals
    return rest + [tuple(sorted(x, key=lambda l: (abs(l), l))) for x in new], c, A


def same_projection(original, reduced, group, center_var):
    """Quantifier-free Z3 check of the group-local constraint on the partner literals.

    The clauses outside the group are identical in both formulas and mention
    neither twins nor the center, so equal projections onto all other
    variables follow from equality of Exists twins (twin clauses) and
    Exists center (center clauses) as functions of the partner variables.
    """
    members = set(group)
    local_old = [c for c in original if members & {abs(l) for l in c}]
    local_new = [c for c in reduced if center_var in {abs(l) for l in c}]
    pool = zpool(local_old)
    zpool(local_new, pool)

    def exists(var, clauses):
        # Shannon expansion: Exists v. C == C[v:=True] or C[v:=False].
        body = expr(pool, clauses)
        return z3.Or(z3.substitute(body, (pool[var], z3.BoolVal(True))),
                     z3.substitute(body, (pool[var], z3.BoolVal(False))))
    # Each twin's clauses mention no other twin, so the existential splits per twin.
    old_fn = z3.And([exists(y, [c for c in local_old if y in map(abs, c)]) for y in group])
    new_fn = exists(center_var, local_new)
    s = z3.Solver()
    s.add(z3.Xor(old_fn, new_fn))
    return s.check() == z3.unsat


def solve(cnf):
    pool = zpool(cnf)
    s = z3.Solver()
    s.add(expr(pool, cnf))
    r = s.check()
    if r == z3.unsat:
        return False, None
    m = s.model()
    return True, {v: z3.is_true(m.eval(x, model_completion=True)) for v, x in pool.items()}


def holds(cnf, a):
    return all(any(a[abs(l)] == (l > 0) for l in c) for c in cnf)


def evaluate(raw, expected):
    cnf = normalize(raw)
    gs = groups(cnf)
    reduced, lifts, rows, projection_ok = cnf, [], [], True
    for group, nbhd in gs:
        enabling = set().union(*(p | n for p, n in nbhd.values()))
        assert len({abs(l) for l in enabling}) == len(enabling)
        assert all(p.isdisjoint(n) for p, n in nbhd.values())
        edges = conflict_graph(nbhd)
        center = biclique(edges)
        rows.append(dict(twins=len(group), edges=len(edges), complete_bipartite_or_empty=center is not None,
                         sides=None if not center else sorted((len(center[0]), len(center[1])))))
        if center is None:
            continue
        before = reduced
        reduced, c, A = replace_group(reduced, group, nbhd, center)
        projection_ok &= same_projection(before, reduced, group, c)
        lifts.append((nbhd, c))
    truth, _ = solve(cnf)
    merged, model = solve(reduced)
    assert truth == expected and merged == truth and projection_ok
    lifted = None
    if model is not None:
        full = dict(model)
        for nbhd, _ in lifts:
            for y, (p, n) in nbhd.items():
                full[y] = any(full[abs(s)] == (s > 0) for s in p)
        for v in {abs(l) for c in cnf for l in c} - set(full):
            full[v] = False
        lifted = holds(cnf, full)
        assert lifted
    return dict(clauses=len(cnf), reduced_clauses=len(reduced), groups=len(gs),
                groups_replaced=len(lifts), group_profiles=rows, verdict=truth,
                projection_preserved=projection_ok, model_lifted=lifted)


def control():
    """Connected, bipartite, incomplete conflict graph: a forced center loses an assignment."""
    cnf = normalize(damaged_copy([]))
    group, nbhd = max(groups(cnf), key=lambda g: len(g[0]))
    ys = sorted(group)
    P = sorted(set().union(*(nbhd[y][0] for y in ys)))
    N = sorted(set().union(*(nbhd[y][1] for y in ys)))
    p_star = P[0]
    keeper = next(y for y in ys if p_star in nbhd[y][0])
    n_star = sorted(nbhd[keeper][1])[0]
    key = lambda l: (abs(l), l)
    drop = set()
    # p* keeps a positive link only through `keeper`; keeper loses its link to n*.
    for y in ys:
        if y != keeper and p_star in nbhd[y][0]:
            drop.add(tuple(sorted((-p_star, y), key=key)))
    drop.add(tuple(sorted((-n_star, -keeper), key=key)))
    edited = [c for c in cnf if c not in drop]
    egroup, enbhd = next(g for g in groups(edited) if keeper in g[0])
    edges = conflict_graph(enbhd)
    vertices = {v for e in edges for v in e}
    bip = biclique(edges)
    # Forced center: union of all positive / negative partners.
    A = set().union(*(p for p, n in enbhd.values()))
    B = set().union(*(n for p, n in enbhd.values()))
    forced, c, _ = replace_group(edited, egroup, enbhd, (A, B))
    pool = zpool(edited)
    zpool(forced, pool)
    s = z3.Solver()
    lit = lambda l: pool[abs(l)] if l > 0 else z3.Not(pool[abs(l)])
    s.add(expr(pool, edited), lit(p_star), lit(n_star))
    found = s.check() == z3.sat
    witness = None
    if found:
        m = s.model()
        a = {v: z3.is_true(m.eval(x, model_completion=True)) for v, x in pool.items()}
        # The same non-twin assignment cannot be completed in the forced formula.
        t = z3.Solver()
        t.add(expr(pool, forced))
        for v, val in a.items():
            if v not in egroup and v != c:
                t.add(pool[v] == val)
        lost = t.check() == z3.unsat
        witness = dict(true_selector_literals_in_group=sorted(v for v in vertices if a[abs(v)] == (v > 0)),
                       p_star=p_star, n_star=n_star, extends_to_original=True,
                       completes_with_forced_center=not lost,
                       non_twin_assignment_size=sum(1 for v in a if v not in egroup and v != c))
    assert len(edges) == len(A) * len(B) - 1 and _connected(edges) and bip is None
    assert witness and witness['extends_to_original'] and not witness['completes_with_forced_center']
    return dict(twins=len(egroup), edges=len(edges), possible_pairs=len(A) * len(B),
                missing_pair=[p_star, n_star], connected_bipartite=bip is None and _connected(edges),
                complete_bipartite=bip is not None, witness=witness,
                verdict_original=solve(edited)[0], verdict_forced=solve(forced)[0])


def _connected(edges):
    adj = defaultdict(set)
    for e in edges:
        u, v = tuple(e)
        adj[u].add(v)
        adj[v].add(u)
    if not adj:
        return True
    start = next(iter(adj))
    seen, stack = {start}, [start]
    while stack:
        for v in adj[stack.pop()] - seen:
            seen.add(v)
            stack.append(v)
    return len(seen) == len(adj)


def main():
    rows = []
    for expected, seed in ((True, []), (False, CUBE)):
        for anchor in (False, True):
            for shuffle in SHUFFLES:
                raw, _ = presentation(damaged_copy(seed, anchor=anchor), shuffle)
                row = evaluate(raw, expected)
                row.update(sat=expected, anchor=anchor, shuffle=shuffle)
                rows.append(row)
    print(json.dumps(dict(rows=rows, control=control()), indent=1))


if __name__ == '__main__':
    main()
