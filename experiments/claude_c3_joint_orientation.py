"""C3: pair and orientation jointly — exact 2-SAT on the private bits for a recognized subfamily.

Setting (the instances C1 declines): groups with two private bits (p, q),
required width-3 selector tables, every port with a FULL demand d on its group
(one of 00, 01, 10, 11). Enabling a port forces its group's bits to d, so the
source is SAT iff there are bits x_g with, for every required table T,
    OR_{s in T} [x_{g(s)} = d(s)].                         (exact)
Optional tables impose nothing (their ports can be switched off).

Constraint of one table, as CNF over the private bits:
  * one group g, allowed values A: one binary clause excluding each value in
    D \\ A                                   -> always 2-CNF;
  * two groups g, h with value sets A, B (|A| + |B| <= 3):
    (x_g in A) or (x_h in B). If each side is a CONJUNCTION OF LITERALS (a
    single value, or two values differing in exactly one bit, which share the
    other bit's literal), distribute: AND over (a v b)  -> 2-CNF;
    if a side holds a COMPLEMENTARY pair (00/11 or 01/10), that side is an XOR
    p xor q = c, giving 3-literal clauses       -> remainder (declined);
  * three groups                                -> remainder (declined; this is
    the NP-complete template-choice boundary).
Recognized subfamily: all required tables of the first two kinds without a
complementary side. Decision: 2-SAT on the private bits (SCC); SAT -> direct
lift (bits from the 2-SAT model, one port per required table whose demand
equals the bits, all other ports off, every clause checked); UNSAT -> an
implication contradiction x -> -x -> x whose every edge is re-derived from a
table clause. Exact in both directions (no relaxation): the CNF of each table
is equivalent to the table condition.

Checks:
  * named controls (two_bit_source from claude_c1_direct_lift): Codex's 00/11
    UNSAT control, its SAT companion, a nontrivial lift, 01/10 escape, an
    explicit refutation, a complementary-side remainder and a three-group
    control; canonical and signed 909; Z3 for validation only;
  * exhaustive: all sets of at most 2 required width-3 tables over 2 groups
    (ports (group, demand): 120 table types; 7,261 instances incl. empty)
    plus 3,000 random 3-table instances, canonical: recognized -> verdict equals
    Z3, lift and contradiction checked; declined -> counted as remainder.

Run from the repository root: python3 -m experiments.claude_c3_joint_orientation
Written by Opus (Claude Opus 5.5) for todo.md task C3.
"""
from collections import Counter, defaultdict, deque
from itertools import combinations, combinations_with_replacement
import json
import random

import networkx as nx

from experiments.claude_c1_direct_lift import two_bit_source
from experiments.claude_selector_conflicts import normalize, solve
from experiments.claude_template_choice import recover
from experiments.measure_cnf_binary_block_join import presentation

SIGNED = 909


def table_clauses(table, info, group_of):
    """CNF clauses (over private literals) of one required table, or None for the remainder."""
    by_group = defaultdict(set)
    for s in table:
        g = group_of[s]
        by_group[g].add(info[g]['ports'][s])
    if len(by_group) > 2:
        return None, 'three_group_table'
    if len(by_group) == 1:
        (g, allowed), = by_group.items()
        bits = info[g]['bits']
        out = []
        for v1 in (bits[0], -bits[0]):
            for v2 in (bits[1], -bits[1]):
                if frozenset((v1, v2)) not in allowed:
                    out.append((-v1, -v2))
        return out, None
    sides = []
    for g, allowed in by_group.items():
        if len(allowed) == 1:
            sides.append(sorted(next(iter(allowed))))
        else:
            common = frozenset.intersection(*allowed)
            if len(allowed) != 2 or len(common) != 1:
                return None, 'complementary_side'
            sides.append(sorted(common))
    return [(a, b) for a in sides[0] for b in sides[1]], None


def two_sat(clauses, variables):
    g = nx.DiGraph()
    for v in variables:
        g.add_nodes_from((v, -v))
    for c in clauses:
        if len(c) == 1:
            (a,) = c
            g.add_edge(-a, a, clause=c)
        else:
            a, b = c
            g.add_edge(-a, b, clause=c)
            g.add_edge(-b, a, clause=c)
    comp = {}
    for i, scc in enumerate(nx.strongly_connected_components(g)):
        for n in scc:
            comp[n] = i
    for v in variables:
        if comp[v] == comp[-v]:
            fwd = nx.shortest_path(g, v, -v)
            bwd = nx.shortest_path(g, -v, v)
            return None, dict(variable=v, forward=fwd, backward=bwd,
                              edges=[g.edges[a, b]['clause'] for p in (fwd, bwd) for a, b in zip(p, p[1:])]), g
    cond = nx.condensation(g, scc=None)
    order = {n: i for i, n in enumerate(nx.topological_sort(cond))}
    mapping = cond.graph['mapping']
    model = {v: order[mapping[v]] > order[mapping[-v]] for v in variables}
    return model, None, g


def check_contradiction(cert, clauses):
    cl = {frozenset(c) for c in clauses}
    for path in (cert['forward'], cert['backward']):
        for a, b in zip(path, path[1:]):
            if frozenset((-a, b)) not in cl and not (a == -b and frozenset((b,)) in cl):
                raise ValueError('implication edge not derived from a table clause')
    if cert['forward'][0] != cert['variable'] or cert['forward'][-1] != -cert['variable']:
        raise ValueError('forward path does not run x -> -x')
    if cert['backward'][0] != -cert['variable'] or cert['backward'][-1] != cert['variable']:
        raise ValueError('backward path does not run -x -> x')


def joint_route(cnf):
    info, rows = recover(cnf)
    if any(len(g['bits']) != 2 for g in info):
        return 'declined', 'not_two_bit', None
    group_of = {s: gi for gi, g in enumerate(info) for s in g['ports']}
    if not {s for _, t in rows for s in t} <= set(group_of):
        return 'declined', 'not_full_demand', None
    clauses = []
    for required, table in rows:
        if not required:
            continue
        cl, reason = table_clauses(table, info, group_of)
        if cl is None:
            return 'declined', reason, None
        clauses += cl
    variables = sorted({b for g in info for b in g['bits']})
    model, cert, _ = two_sat(clauses, variables)
    if model is None:
        check_contradiction(cert, clauses)
        return 'UNSAT', 'implication_contradiction', cert
    x = dict(model)
    for required, table in rows:
        on = None
        if required:
            on = next((s for s in table if all(x[abs(l)] == (l > 0) for l in info[group_of[s]]['ports'][s])), None)
            if on is None:
                return 'declined', 'lift_failed', None
        for s in table:
            x[abs(s)] = (s == on) == (s > 0)
    for c in cnf:
        for l in c:
            x.setdefault(abs(l), False)
    if not all(any(x[abs(l)] == (l > 0) for l in c) for c in cnf):
        return 'declined', 'lift_check_failed', None
    return 'SAT', 'direct_lift', x


T00, T01, T10, T11 = (0, 0), (0, 1), (1, 0), (1, 1)
CONTROLS = {
    'codex_00_11_unsat': [[(1, T00)] * 3, [(1, T11)] * 3],
    'sat_companion_00_11': [[(1, T00)] * 3, [(1, T11), (1, T11), (2, T00)]],
    'nontrivial_lift': [[(1, T01), (2, T10), (2, T10)], [(2, T11)] * 3],          # forces x2 = 11, x1 = 01
    'forced_chain_unsat': [[(1, T01), (2, T10), (2, T10)], [(1, T11), (1, T10), (2, T00)], [(2, T11)] * 3],
    'escape_01_10': [[(1, T01)] * 3, [(1, T10), (2, T00), (2, T00)]],
    'refutation_two_groups': [[(1, T00), (2, T00), (2, T00)], [(1, T11)] * 3, [(2, T11), (2, T11), (1, T00)]],
    'complementary_side_remainder': [[(1, T00), (1, T11), (2, T01)], [(2, T10)] * 3],
    'three_group_control': [[(1, T00), (2, T00), (3, T00)], [(1, T01), (2, T01), (3, T01)]],
}


def run_named():
    out = []
    for name, tables in CONTROLS.items():
        for shuffle in (None, SIGNED):
            source, _ = presentation(two_bit_source(tables), shuffle)
            cnf = normalize(source)
            verdict, reason, cert = joint_route(cnf)
            z = solve(cnf)[0]
            if verdict == 'SAT':
                assert z and all(any(cert[abs(l)] == (l > 0) for l in c) for c in cnf)
            if verdict == 'UNSAT':
                assert not z
            row = dict(control=name, shuffle=shuffle, z3=z, verdict=verdict, reason=reason)
            if verdict == 'UNSAT':
                row['contradiction_edges'] = len(cert['edges'])
            out.append(row)
    return out


def run_exhaustive():
    ports = [(g, d) for g in (1, 2) for d in (T00, T01, T10, T11)]
    table_types = list(combinations_with_replacement(ports, 3))
    assert len(table_types) == 120
    instances = [list(map(list, combo)) for k in range(3) for combo in combinations(table_types, k)]
    rng = random.Random(20261207)
    instances += [[list(t) for t in rng.sample(table_types, 3)] for _ in range(3000)]
    stats = Counter()
    for tables in instances:
        if not tables:
            continue
        cnf = normalize(two_bit_source(tables))
        verdict, reason, cert = joint_route(cnf)
        z = solve(cnf)[0]
        if verdict == 'SAT':
            assert z and all(any(cert[abs(l)] == (l > 0) for l in c) for c in cnf)
        elif verdict == 'UNSAT':
            assert not z
        stats['inputs'] += 1
        stats['sat' if z else 'unsat'] += 1
        stats[f'{verdict}:{reason}'] += 1
        if verdict == 'declined':
            stats[f'remainder_{"sat" if z else "unsat"}'] += 1
    return dict(sorted(stats.items()))


def main():
    named = run_named()
    for r in named:
        print(json.dumps(r), flush=True)
    stats = run_exhaustive()
    print(json.dumps(dict(named=named, exhaustive=stats), indent=1))


if __name__ == '__main__':
    main()
