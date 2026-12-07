"""C1: the width-two choice route without a general SAT call.

Recognized class (checked from the raw CNF via recover()/choice_constraint()):
  * every group has exactly two private bits and every port in a table has a
    FULL demand on its group (both bits);
  * every non-tautological required-table clause over pair choices mentions
    at most two groups (else decline: the three-group boundary).
Decision:
  * 2-SAT over pair indices (claude_choice_interaction.two_sat).
  * SAT side (direct lift, no SAT call): for each group, the chosen pair must be
    used by required ports through at most ONE of its two members (else
    decline: the opposite-orientation case, where the pair index does not fix
    the bits); set the group's bits to that member (or to the pair's first
    member if unused). In every required table switch on exactly one port
    whose demand lies in its group's chosen pair, all other ports off; all
    ports of optional tables off. Check every original clause once; any
    failure declines.
  * UNSAT side (checkable contradiction): if 2-SAT has no solution, return a
    group g and two implication paths x_g -> not x_g and not x_g -> x_g, each
    edge labelled with the required table that yields it. The checker re-derives
    every edge from that table's ports and demands. With full demands on two
    bits, every original model induces a pair choice satisfying every table
    clause (the pair containing the group's actual bits), so the contradiction
    proves the source UNSAT.
Costs counted: input scans (passes over all clauses), lift assignments,
clause-check literal visits, implication edges checked.

Panels: the two censuses of claude_choice_interaction (all <= 3 two-group
tables over 3 variables; all subsets of the 12 two-literal clauses), each in
canonical and signed presentation 909; Codex's two opposite-required controls;
new opposite-orientation controls with explicit 2-bit demands (00/11 and 01/10
within one table set, SAT and UNSAT companions, a single-member 11-only case).
Z3 is used only to validate verdicts.

Run from the repository root: python3 -m experiments.claude_c1_direct_lift
Written by Opus (Claude Opus 5.5) for todo.md task C1.
"""
from collections import Counter, defaultdict, deque
from itertools import combinations
import json

from experiments.cnf_affine_boundary_panel import parity
from experiments.claude_choice_interaction import SIGNED, choice_constraint, two_group_tables, two_sat
from experiments.claude_selector_conflicts import normalize, solve
from experiments.claude_template_choice import build, recover, truth
from experiments.measure_cnf_binary_block_join import presentation


def implication_edges(n, clauses):
    """Edges between nodes (g, p) meaning 'x_g == p'; each labelled by its clause index."""
    edges = defaultdict(list)
    for k, cl in enumerate(clauses):
        if len(cl) == 1:
            (g, p), = cl
            edges[(g, 1 - p)].append(((g, p), k))
        else:
            (g1, p1), (g2, p2) = cl
            edges[(g1, 1 - p1)].append(((g2, p2), k))
            edges[(g2, 1 - p2)].append(((g1, p1), k))
    return edges


def path(edges, src, dst):
    prev = {src: None}
    q = deque([src])
    while q:
        u = q.popleft()
        if u == dst:
            out = []
            while prev[u] is not None:
                v, k = prev[u]
                out.append((v, u, k))
                u = v
            return out[::-1]
        for w, k in edges[u]:
            if w not in prev:
                prev[w] = (u, k)
                q.append(w)
    return None


def check_contradiction(cert, clauses, counts):
    g = cert['group']
    for name, src, dst in (('forward', (g, 0), (g, 1)), ('backward', (g, 1), (g, 0))):
        steps = cert[name]
        node = src
        for u, v, k in steps:
            counts['implication_edges_checked'] += 1
            cl = clauses[k]
            u, v = tuple(u), tuple(v)
            ok = ((len(cl) == 1 and cl[0] == v and u == (v[0], 1 - v[1])) or
                  (len(cl) == 2 and ((cl[0] == (u[0], 1 - u[1]) and cl[1] == v) or
                                     (cl[1] == (u[0], 1 - u[1]) and cl[0] == v))))
            if not ok or u != node:
                raise ValueError('implication step not derived from its table')
            node = v
        if node != dst:
            raise ValueError('path does not close')
    return True


def direct_route(cnf, counts):
    counts['input_scans'] += 1                       # recover(): one pass over clauses
    info, rows = recover(cnf)
    required_ports = {s for req, t in rows if req for s in t}
    all_table_ports = {s for _, t in rows for s in t}
    full_ports = {s for g in info for s in g['ports']}
    if any(len(g['bits']) != 2 for g in info) or not all_table_ports <= full_ports:
        return 'declined', 'not_full_two_bit', None
    _, tables, pairs, clauses = choice_constraint(cnf)
    if any(len(cl) > 2 for cl in clauses):
        return 'declined', 'three_group_table', None
    n = len(pairs)
    extra = [[(g, 0)] for g in range(n) if len(pairs[g]) == 1]
    allc = clauses + extra
    sol = two_sat(n, allc)
    if sol is None:
        edges = implication_edges(n, allc)
        for g in range(n):
            f, b = path(edges, (g, 0), (g, 1)), path(edges, (g, 1), (g, 0))
            if f is not None and b is not None:
                cert = dict(group=g, forward=f, backward=b)
                check_contradiction(cert, allc, counts)
                return 'UNSAT', 'implication_contradiction', cert
        raise AssertionError('2-SAT unsatisfiable but no contradictory group found')
    # Direct lift.
    member = {}
    group_of = {}
    for gi, (g, options) in enumerate(zip(info, pairs)):
        chosen = options[sol[gi]]
        used = {d for s, d in g['ports'].items() if s in required_ports and d in chosen}
        if len(used) > 1:
            return 'declined', 'opposite_orientation', None
        member[gi] = next(iter(used)) if used else min(chosen, key=sorted)
        for s in g['ports']:
            group_of[s] = gi
    x = {}
    for gi, m in member.items():
        for l in m:
            x[abs(l)] = l > 0
            counts['lift_assignments'] += 1
    for req, t in rows:
        on = None
        if req:
            on = next((s for s in t if g_ok(s, info, group_of, member)), None)
            if on is None:
                return 'declined', 'no_port_in_chosen_pair', None
        for s in t:
            x[abs(s)] = (s == on) == (s > 0)
            counts['lift_assignments'] += 1
    for c in cnf:
        for l in c:
            x.setdefault(abs(l), False)
    counts['input_scans'] += 1
    for c in cnf:
        counts['clause_check_literals'] += len(c)
        if not any(x[abs(l)] == (l > 0) for l in c):
            return 'declined', 'lift_check_failed', None
    return 'SAT', 'direct_lift', x


def g_ok(s, info, group_of, member):
    return info[group_of[s]]['ports'][s] == member[group_of[s]]


def run(formula_cnfs, label):
    stats = Counter()
    counts = Counter()
    for raw, phi in formula_cnfs:
        for shuffle in (None, SIGNED):
            source, _ = presentation(raw, shuffle)
            cnf = normalize(source)
            verdict, reason, cert = direct_route(cnf, counts)
            truth_z3 = solve(cnf)[0]                 # validation only
            assert phi is None or truth_z3 == phi
            if verdict == 'SAT':
                assert truth_z3 and all(any(cert[abs(l)] == (l > 0) for l in c) for c in cnf)
            elif verdict == 'UNSAT':
                assert not truth_z3
            stats['inputs'] += 1
            stats[f'{verdict}:{reason}'] += 1
            stats['sat' if truth_z3 else 'unsat'] += 1
    return dict(panel=label, **dict(stats), costs=dict(counts))


def two_bit_source(tables):
    """Required tables of explicit full 2-bit demands on groups: [(group, (b1, b2)), ...] per table."""
    raw, nxt = [], 100
    for table in tables:
        sel = list(range(nxt, nxt + len(table)))
        nxt += len(table)
        raw.extend(tuple(c) for c in parity(sel, 1))
        for s, (g, (b1, b2)) in zip(sel, table):
            raw.append((-s, (2 * g - 1) * (1 if b1 else -1)))
            raw.append((-s, (2 * g) * (1 if b2 else -1)))
    return raw


def opposite_controls():
    t00, t11, t01, t10 = (0, 0), (1, 1), (0, 1), (1, 0)
    cases = {
        # Codex's control: two required tables force 00 and 11 on group 1 -> UNSAT.
        'opposite_00_11_unsat': [[(1, t00)] * 3, [(1, t11)] * 3],
        # SAT companion: the 11 table also offers a port on group 2.
        'opposite_00_11_sat_companion': [[(1, t00)] * 3, [(1, t11), (1, t11), (2, t00)]],
        # Single-member orientation 11: must set bits to 11, not the pair's first member.
        'single_member_11': [[(1, t11)] * 3, [(1, t11), (2, t01), (2, t01)]],
        # 01/10 opposite members of pair B with an escape through group 2.
        'opposite_01_10_sat': [[(1, t01)] * 3, [(1, t10), (2, t00), (2, t00)]],
        # Three-group table control.
        'three_group': [[(1, t00), (2, t00), (3, t00)], [(1, t01), (2, t01), (3, t01)]],
    }
    return [(two_bit_source(tabs), None) for tabs in cases.values()], list(cases)


def main():
    tables = [t for vs in combinations((1, 2, 3), 2) for t in two_group_tables(vs)]
    census1 = [(build(list(f)), truth(list(f))) for k in range(1, 4) for f in combinations(tables, k)]
    clauses2 = [(a * sa, b * sb) for a, b in combinations((1, 2, 3), 2) for sa in (1, -1) for sb in (1, -1)]
    census2 = []
    for mask in range(1, 1 << 12):
        seed = [(c[0], c[0], c[1]) for i, c in enumerate(clauses2) if mask >> i & 1]
        census2.append((build(seed), truth(seed)))
    controls, names = opposite_controls()
    out = [run(census1, 'census_three_tables'), run(census2, 'census_two_cnf')]
    ctl = []
    for (raw, _), name in zip(controls, names):
        for shuffle in (None, SIGNED):
            source, _ = presentation(raw, shuffle)
            cnf = normalize(source)
            counts = Counter()
            verdict, reason, cert = direct_route(cnf, counts)
            z = solve(cnf)[0]
            if verdict == 'SAT':
                assert z and all(any(cert[abs(l)] == (l > 0) for l in c) for c in cnf)
            if verdict == 'UNSAT':
                assert not z
            ctl.append(dict(control=name, shuffle=shuffle, verdict=verdict, reason=reason, z3=z))
    print(json.dumps(dict(censuses=out, controls=ctl), indent=1))


if __name__ == '__main__':
    main()
