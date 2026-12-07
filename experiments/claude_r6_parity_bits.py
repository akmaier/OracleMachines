"""R6: C3's complementary-side remainder with one parity bit per group.

Setting (C3): two-bit groups g with bits (p_g, q_g), required width-3 tables of
full-demand ports, source SAT iff some bits satisfy, for every required table,
OR_{s in T} [x_{g(s)} = d(s)]. C3 compiles a table to 2-CNF over the bits unless
a two-group table has a COMPLEMENTARY side (allowed values {00,11} or
{01,10}), i.e. the XOR p_g xor q_g = c; those 2,823 inputs were declined.

Parity bit e_g := p_g xor q_g. A side {00,11} is the literal -e_g, {01,10} is e_g.
Classify each group by the constraints that mention it:
  * PARITY-ONLY: every two-group side on g is complementary and every
    single-group table on g is closed under complement (a function of e_g);
    then the group contributes only literals on e_g;
  * BIT-ONLY: no complementary side on g; C3's 2-CNF over (p_g, q_g);
  * MIXED: both kinds -> the system couples 2-clauses on p_g, q_g with the
    3-variable XOR e_g = p_g xor q_g (declined; this is the boundary).
Recognized subfamily: no mixed group. Then every table constraint is a 2-CNF over
{e_g : parity-only} U {p_g, q_g : bit-only}, exactly equivalent to the table
condition (each parity-only group can realize either e_g value by p_g = 0,
q_g = e_g, and every constraint on it depends only on e_g).
Decision: 2-SAT (C3's SCC routine). SAT -> lift (parity-only: p=0, q=e; then one
port per required table whose demand equals the bits, all other ports off;
every original clause checked). UNSAT -> implication contradiction whose edges
are re-derived from the table clauses; every original model induces e_g =
p_g xor q_g satisfying them, so it proves the source UNSAT.

Entry: claude_r2_safe_entry.recognize (exception-free, metered). Charged:
recognition literals, constraint literals, 2-SAT literals, lift assignments,
clause-check literals; the consistency of e with the original bits is charged
as one lift assignment per parity-only group plus the clause check.

Panels: C3's exhaustive panel (same generator and seed 20261207), canonical,
and every C3-declined input also under signed presentation 909; C3's named
complementary control. Z3 validates only.

Run from the repository root: python3 -m experiments.claude_r6_parity_bits
Written by Opus (Claude Opus 5.5) for todo.md task R6.
"""
from collections import Counter, defaultdict
from itertools import combinations, combinations_with_replacement
import json
import random
import time

from experiments.claude_c1_direct_lift import two_bit_source
from experiments.claude_c3_joint_orientation import CONTROLS, T00, T01, T10, T11, check_contradiction, table_clauses
from experiments.claude_c3_joint_orientation import two_sat as bits_two_sat
from experiments.claude_r2_safe_entry import Decline, c3_route, charged, lift, recognize
from experiments.claude_selector_conflicts import normalize, solve
from experiments.measure_cnf_binary_block_join import presentation

SIGNED = 909
E_BASE = 10 ** 7                                     # fresh labels for parity bits


def complementary(values):
    return {frozenset(-l for l in v) for v in values} == set(values)


def parity_literal(g, values, info):
    """values is a complementary pair; return the literal on e_g meaning x_g in values."""
    p, q = info[g]['bits']
    v = next(iter(values))
    odd = (p in v) != (q in v)                       # p xor q = 1
    return E_BASE + g if odd else -(E_BASE + g)


def parity_route(cnf, meter):
    try:
        info, rows = recognize(cnf, meter)
    except Decline as d:
        return 'declined', str(d), None
    group_of = {s: gi for gi, g in enumerate(info) for s in g['ports']}
    tables = []
    kinds = defaultdict(set)
    for required, table in rows:
        if not required:
            continue
        meter['constraint_literals'] += 3
        by = defaultdict(set)
        for s in table:
            by[group_of[s]].add(info[group_of[s]]['ports'][s])
        if len(by) > 2:
            return 'declined', 'three_group_table', None
        tables.append((table, by))
        if len(by) == 1:
            (g, vals), = by.items()
            kinds[g].add('parity' if complementary(vals) else 'bit')
        else:
            for g, vals in by.items():
                kinds[g].add('parity' if len(vals) == 2 and complementary(vals) else 'bit')
    if any(k == {'parity', 'bit'} for k in kinds.values()):
        return 'declined', 'mixed_group', None
    parity_groups = {g for g, k in kinds.items() if k == {'parity'}}
    clauses = []
    for table, by in tables:
        if not any(g in parity_groups for g in by):
            cl, reason = table_clauses(table, info, group_of)
            if cl is None:
                return 'declined', reason, None
            clauses += cl
            continue
        if len(by) == 1:
            (g, vals), = by.items()
            if len(vals) == 2:                       # complementary pair -> a unit on e_g
                clauses.append((parity_literal(g, vals, info),))
            continue                                 # all four values allowed: no constraint
        sides = []
        for g, vals in by.items():
            if g in parity_groups:
                sides.append([parity_literal(g, vals, info)])
            elif len(vals) == 1:
                sides.append(sorted(next(iter(vals))))
            else:
                common = frozenset.intersection(*vals)
                sides.append(sorted(common))
        clauses += [(a, b) for a in sides[0] for b in sides[1]]
    variables = sorted({b for g, gi in enumerate(info) if g not in parity_groups for b in gi['bits']} |
                       {E_BASE + g for g in parity_groups})
    meter['two_sat_literals'] += sum(len(c) for c in clauses)
    model, cert, _ = bits_two_sat(clauses, variables)
    if model is None:
        check_contradiction(cert, clauses)
        meter['implication_edges_checked'] += len(cert['edges'])
        return 'UNSAT', 'parity_contradiction', dict(cert, parity_groups=sorted(parity_groups))
    x = {v: b for v, b in model.items() if v < E_BASE}
    for g in parity_groups:
        p, q = info[g]['bits']
        x[p], x[q] = False, model[E_BASE + g]
        meter['lift_assignments'] += 2
    for g, gi in enumerate(info):                    # unconstrained groups
        for b in gi['bits']:
            x.setdefault(b, False)
    meter['lift_assignments'] += len(x)
    return lift(cnf, rows, x, lambda s: all(x[abs(l)] == (l > 0) for l in info[group_of[s]]['ports'][s]), meter)


def panel():
    ports = [(g, d) for g in (1, 2) for d in (T00, T01, T10, T11)]
    types = list(combinations_with_replacement(ports, 3))
    inst = [list(map(list, combo)) for k in (1, 2) for combo in combinations(types, k)]
    rng = random.Random(20261207)
    inst += [[list(t) for t in rng.sample(types, 3)] for _ in range(3000)]
    return inst


def three_group_mixed():
    """Size-controlled family beyond the subfamily: chains of groups whose parity is tied to bit literals."""
    out = []
    for n in (3, 4, 6, 8):
        tables = []
        for g in range(1, n):
            tables.append([(g, T00), (g, T11), (g + 1, T01)])      # e_g = 0  or  x_{g+1} = 01
            tables.append([(g + 1, T10)] * 2 + [(g, T01)])         # x_{g+1} = 10 or x_g = 01
        out.append((n, tables))
    return out


def main():
    t0 = time.process_time()
    stats, costs = Counter(), Counter()
    for tables in panel():
        cnf = normalize(two_bit_source(tables))
        c3 = c3_route(cnf, Counter())
        if c3[1] != 'complementary_side':
            continue
        for shuffle in (None, SIGNED):
            src = cnf if shuffle is None else normalize(presentation(two_bit_source(tables), shuffle)[0])
            z = solve(src)[0]
            meter = Counter()
            verdict, reason, cert = parity_route(src, meter)
            if verdict == 'SAT':
                assert z and all(any(cert[abs(l)] == (l > 0) for l in c) for c in src)
            elif verdict == 'UNSAT':
                assert not z
            key = 'canonical' if shuffle is None else 'signed'
            stats[f'{key}|inputs'] += 1
            stats[f'{key}|{"sat" if z else "unsat"}'] += 1
            stats[f'{key}|{verdict}:{reason}'] += 1
            costs[f'{key}|charged'] += charged(meter)
            costs[f'{key}|max_charged'] = max(costs[f'{key}|max_charged'], charged(meter))
            costs[f'{key}|recognition_literals'] += meter['recognition_literals']
    named = []
    for name in ('complementary_side_remainder',):
        for shuffle in (None, SIGNED):
            raw = two_bit_source(CONTROLS[name])
            src = normalize(raw if shuffle is None else presentation(raw, shuffle)[0])
            verdict, reason, cert = parity_route(src, Counter())
            z = solve(src)[0]
            if verdict == 'SAT':
                assert z and all(any(cert[abs(l)] == (l > 0) for l in c) for c in src)
            if verdict == 'UNSAT':
                assert not z
            named.append(dict(control=name, shuffle=shuffle, z3=z, verdict=verdict, reason=reason,
                              model={k: v for k, v in sorted(cert.items()) if k < 100} if verdict == 'SAT' else None))
    chain = []
    for n, tables in three_group_mixed():
        src = normalize(two_bit_source(tables))
        verdict, reason, _ = parity_route(src, Counter())
        chain.append(dict(groups=n, tables=len(tables), clauses=len(src), z3=solve(src)[0], verdict=verdict,
                          reason=reason))
    out = dict(remainder=dict(sorted(stats.items())), costs=dict(sorted(costs.items())), named=named,
               mixed_chain=chain, cpu_seconds=round(time.process_time() - t0, 1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
