"""Where do template choices of different groups interact? Width-2 choice constraints and 2-SAT.

Construction (claude_template_choice.build): group i has two private bits, so
its observed complementary pairs are A = {00,11} and B = {01,10}; a required
width-3 selector table gets one port per literal; a positive literal demands
00 (fits only A), a negative one 01 (fits only B). A literal may repeat a
variable, so a width-3 table can touch only two groups.

Exact choice constraint (recovered from the CNF alone: groups and full
demands from binary clauses, tables from the parity triples): for a tuple c
of pair choices, the strong CNF keeps the ports whose full demand lies in the
chosen pair; allowed ports of one group share one demand and never conflict,
so the strong CNF is satisfiable iff every required table keeps a port. Table
T therefore imposes the clause OR_{ports s in T} [c_{g(s)} = pair(s)]. If T has
ports of one group in BOTH pairs the clause is a tautology.

Recognition condition (2-SAT route): every non-tautological table clause
mentions at most two groups. Then the exact constraint on choices is a 2-CNF;
solve it by implication-graph SCC; a solution gives a strong CNF with a model
(lifted and checked on the original clauses); unsatisfiability of the 2-CNF
means no tuple works, and then by Lemma 1 of the template-choice note the
source is UNSAT (checked here by Z3, not claimed by the route).

Checks:
  * matched pair: identical per-group port multisets, different tables; one
    has a good tuple, the other none; a tuple good in one fails the other;
  * counterexample to "pairwise consistency suffices": a width-2 odd
    "all different" triangle in which every two-group subsystem has a good
    choice but the whole system has none;
  * panel: every set of at most 3 width-3 tables over 3 variables whose
    tables touch at most two groups (7,807 formulas), canonical and signed
    presentation 909: 2-SAT route vs exhaustive choice vs Z3 source truth;
  * panel: all 4,095 nonempty subsets of the 12 two-literal clauses on
    x1..x3, each written as the width-3 table (a, a, b), canonical and 909
    (covers the UNSAT side);
  * boundary control: the 256 cube subsets of claude_template_choice (each
    table touches three groups): the recognizer must decline exactly when some
    table is a non-tautological three-group clause.

Run from the repository root: python3 -m experiments.claude_choice_interaction
Written by Opus (Claude Opus 5.5) for todo.md task "Find where choices between groups interact".
"""
from collections import Counter, defaultdict
from itertools import combinations, combinations_with_replacement, product
import json

from experiments.claude_selector_conflicts import normalize, solve
from experiments.claude_template_choice import CUBE, build, excluded, recover, truth
from experiments.measure_cnf_binary_block_join import presentation

SIGNED = 909


def choice_constraint(cnf):
    """Groups, their two observed pairs, and one clause per required table over group choices."""
    info, rows = recover(cnf)
    # recover() returns (required, ports); optional tables impose no constraint.
    tables = [t for required, t in rows if required]
    group_of, pair_of = {}, {}
    pairs = []
    for gi, g in enumerate(info):
        options = sorted(g['pairs'], key=lambda pr: sorted(map(sorted, pr)))
        pairs.append(options)
        for s, d in g['ports'].items():
            group_of[s] = gi
            pair_of[s] = next(i for i, pr in enumerate(options) if d in pr)
    clauses = []
    for t in tables:
        lits = {(group_of[s], pair_of[s]) for s in t}
        groups = [g for g, _ in lits]
        if len(set(groups)) < len(groups):           # some group in both pairs
            continue
        clauses.append(sorted(lits))
    return info, tables, pairs, clauses


def two_sat(n, clauses):
    """Boolean x_g = choose pair index 1. Literal (g, p): x_g == bool(p). Returns assignment or None."""
    N = 2 * n
    node = lambda g, p: 2 * g + p                     # node for "x_g == p"
    adj = [[] for _ in range(N)]
    for cl in clauses:
        if len(cl) == 1:
            (g, p), = cl
            adj[node(g, 1 - p)].append(node(g, p))
        else:
            (g1, p1), (g2, p2) = cl
            adj[node(g1, 1 - p1)].append(node(g2, p2))
            adj[node(g2, 1 - p2)].append(node(g1, p1))
    # Tarjan SCC (iterative)
    index, low, on, stack, comp = {}, {}, set(), [], [None] * N
    counter = [0]
    c = 0
    for root in range(N):
        if root in index:
            continue
        work = [(root, 0)]
        while work:
            v, i = work.pop()
            if i == 0:
                index[v] = low[v] = counter[0]
                counter[0] += 1
                stack.append(v)
                on.add(v)
            for k in range(i, len(adj[v])):
                w = adj[v][k]
                if w not in index:
                    work.append((v, k + 1))
                    work.append((w, 0))
                    break
                if w in on:
                    low[v] = min(low[v], index[w])
            else:
                if low[v] == index[v]:
                    while True:
                        w = stack.pop()
                        on.discard(w)
                        comp[w] = c
                        if w == v:
                            break
                    c += 1
                if work:
                    u = work[-1][0]
                    low[u] = min(low[u], low[v])
    assign = []
    for g in range(n):
        if comp[node(g, 0)] == comp[node(g, 1)]:
            return None
        # Tarjan numbers SCCs in reverse topological order.
        assign.append(1 if comp[node(g, 1)] < comp[node(g, 0)] else 0)
    return assign


def good_tuples(n, clauses, options_count):
    out = []
    for t in product(*(range(k) for k in options_count)):
        if all(any(t[g] == p for g, p in cl) for cl in clauses):
            out.append(t)
    return out


def route(cnf):
    """Choice experiment on the generated selector tables; a strong model is checked with Z3."""
    info, tables, pairs, clauses = choice_constraint(cnf)
    required = {port for table in tables for port in table}
    for group, options in zip(info, pairs):
        demands = {d for s, d in group['ports'].items() if s in required}
        # A pair index alone does not distinguish its two opposite assignments.
        if len(group['bits']) != 2 or any(len(demands & pair) > 1 for pair in options):
            return 'declined', None, clauses, pairs, info
    if any(len(cl) > 2 for cl in clauses):
        return 'declined', None, clauses, pairs, info
    # Groups with a single observed pair: their choice is fixed to it.
    n = len(pairs)
    extra = [[(g, 0)] for g in range(n) if len(pairs[g]) == 1]
    sol = two_sat(n, clauses + extra)
    if sol is None:
        return 'no_choice', None, clauses, pairs, info
    choice = [pairs[g][sol[g]] for g in range(n)]
    strong = cnf + [(-s,) for s in sorted(excluded(info, choice))]
    sat, model = solve(strong)
    assert sat, 'a 2-SAT solution must give a satisfiable strong CNF'
    assert all(any(model[abs(l)] == (l > 0) for l in c) for c in cnf)
    return 'SAT', sol, clauses, pairs, info


def two_group_tables(vars_):
    a, b = vars_
    lits = [a, -a, b, -b]
    out = []
    for combo in combinations_with_replacement(lits, 3):
        if {abs(l) for l in combo} == {a, b}:
            out.append(tuple(combo))
    return out


def matched_pair():
    # Same literal multiset per variable (+2, -2 each); different tables.
    unsat = [(1, 1, 2), (-1, -1, -2), (2, 2, 3), (-2, -2, -3), (1, 1, 3), (-1, -1, -3)]
    sat = [(1, 1, 2), (-1, -1, -2), (2, 2, 3), (-2, -2, -3), (1, 1, -3), (-1, -1, 3)]
    counts = lambda f: sorted(Counter(l for c in f for l in c).items())
    assert counts(unsat) == counts(sat)
    rows = {}
    for name, f in (('triangle_all_different', unsat), ('triangle_with_equality', sat)):
        cnf = normalize(build(f))
        status, sol, clauses, pairs, info = route(cnf)
        per_group = [sorted(Counter(tuple(sorted(d)) for d in g['ports'].values()).values()) for g in info]
        rows[name] = dict(seed_clauses=f, truth=truth(f), source_sat=solve(cnf)[0], route=status,
                          good_tuples=len(good_tuples(len(pairs), clauses, [len(p) for p in pairs])),
                          per_group_port_counts=per_group, choice_clauses=clauses)
    # A tuple good for the SAT member fails the UNSAT member.
    cnf_s = normalize(build(sat))
    _, sol, cl_s, pairs_s, _ = route(cnf_s)
    _, _, pairs_u, cl_u = choice_constraint(normalize(build(unsat)))
    good_s = good_tuples(len(pairs_s), cl_s, [len(p) for p in pairs_s])
    rows['tuple_good_in_sat_member_fails_in_unsat_member'] = any(
        not all(any(t[g] == p for g, p in cl) for cl in cl_u) for t in good_s)
    # Pairwise consistency: every two-group restriction of the UNSAT member has a good tuple.
    n = len(pairs_u)
    pairwise = all(
        any(all(any(t[g] == p for g, p in cl) for cl in cl_u if {g for g, _ in cl} <= {a, b})
            for t in product(range(2), repeat=n))
        for a, b in combinations(range(n), 2))
    rows['pairwise_consistent_but_globally_unsat'] = pairwise and rows['triangle_all_different']['good_tuples'] == 0
    return rows


def panel():
    tables = [t for vs in combinations((1, 2, 3), 2) for t in two_group_tables(vs)]
    assert len(tables) == 36
    stats = Counter()
    for k in range(0, 4):
        for formula in combinations(tables, k):
            phi = truth(list(formula))
            raw = build(list(formula))
            for shuffle in (None, SIGNED):
                source, _ = presentation(raw, shuffle)
                cnf = normalize(source)
                if not formula:
                    stats['empty'] += 1
                    continue
                status, sol, clauses, pairs, _ = route(cnf)
                exhaustive = len(good_tuples(len(pairs), clauses, [len(p) for p in pairs])) > 0
                src = solve(cnf)[0]
                assert src == phi
                assert status != 'declined'
                assert (status == 'SAT') == exhaustive == phi
                stats['inputs'] += 1
                stats['sat' if phi else 'unsat'] += 1
                stats['route_' + status] += 1
                stats['tautological_tables'] += len(formula) - len(clauses)
    return dict(stats)


def panel_two_cnf():
    """All 4,096 subsets of the 12 two-literal clauses on x1..x3, each as table (a, a, b)."""
    clauses2 = [(a * sa, b * sb) for a, b in combinations((1, 2, 3), 2) for sa in (1, -1) for sb in (1, -1)]
    assert len(clauses2) == 12
    stats = Counter()
    for mask in range(1, 1 << 12):
        seed = [(c[0], c[0], c[1]) for i, c in enumerate(clauses2) if mask >> i & 1]
        phi = truth(seed)
        raw = build(seed)
        for shuffle in (None, SIGNED):
            source, _ = presentation(raw, shuffle)
            cnf = normalize(source)
            status, sol, clauses, pairs, _ = route(cnf)
            exhaustive = len(good_tuples(len(pairs), clauses, [len(p) for p in pairs])) > 0
            assert solve(cnf)[0] == phi
            assert status != 'declined'
            assert (status == 'SAT') == exhaustive == phi
            stats['inputs'] += 1
            stats['sat' if phi else 'unsat'] += 1
            stats['route_' + status] += 1
    return dict(stats)


def boundary():
    stats = Counter()
    for mask in range(256):
        seed = [c for i, c in enumerate(CUBE) if mask >> i & 1]
        for shuffle in (None, SIGNED):
            source, _ = presentation(build(seed), shuffle)
            cnf = normalize(source)
            status, _, clauses, pairs, _ = route(cnf)
            wide = any(len(cl) > 2 for cl in clauses)
            assert (status == 'declined') == wide
            stats['inputs'] += 1
            stats['declined_three_group_table'] += status == 'declined'
            stats['decided_' + status] += status != 'declined'
    return dict(stats)


def opposite_required_demands():
    """One pair index is available but the two required tables force opposite bit values."""
    from experiments.cnf_affine_boundary_panel import parity
    source = []
    for ports, sign in (([3, 4, 5], -1), ([6, 7, 8], 1)):
        source.extend(parity(ports, 1))
        source.extend((-s, sign*v) for s in ports for v in (1, 2))
    for shuffle in (None, SIGNED):
        raw, _ = presentation(source, shuffle)
        cnf = normalize(raw)
        _, _, options, clauses = choice_constraint(cnf)
        assert len(options) == len(options[0]) == 1 and two_sat(1, clauses) is not None
        assert not solve(cnf)[0] and route(cnf)[0] == 'declined'
    return 2


def main():
    print(json.dumps(dict(matched_pair=matched_pair(), panel=panel(), panel_two_cnf=panel_two_cnf(),
                          boundary=boundary(), opposite_required_controls=opposite_required_demands()), indent=1))


if __name__ == '__main__':
    main()
