"""R2: make the C1 and C3 width-two routes safe to call on arbitrary normalized CNFs.

The C1/C3 routes enter through claude_template_choice.recover(), which assumes
that every width-3 clause is a table of recoverable ports; the single clause
(1, 2, 3) raises KeyError(1). This module replaces that entry with an explicit,
metered, exception-free recognizer and re-runs both decision procedures on the
recognized structure only.

Recognized class (all checked from the raw clauses; anything else is a counted
decline with a reason, never an exception):
  * well formed: nonempty clauses of nonzero integer literals, no repeated
    variable inside a clause (tautologies and duplicates are malformed);
  * widths 2 and 3 only (else `unexpected_width`);
  * roles: a PORT variable occurs in some width-3 clause; a BIT variable occurs
    only in binary clauses. Every binary clause is a demand row (-s v b): one
    port literal, one bit literal (else `unrelated_binary`). Every port has
    demand rows and keeps ONE sign in all of them; that sign is its "on"
    literal (else `port_without_demand` / `inconsistent_port_sign`);
  * tables: the width-3 clauses partition the ports into variable triples; a
    port in two different triples is `overlapping_tables`. A table is REQUIRED
    iff its all-on row (s1 v s2 v s3) is present, else optional. Every row of a
    required table must be satisfied by each exactly-one-on assignment, every row
    of an optional table by all-off (else `unexpected_row`), so the lift's table
    settings are admissible by construction (and re-checked anyway);
  * groups: bits are joined through shared ports; every group has exactly two
    bits (`not_two_bit`) and every port demands one literal of EACH bit of its
    group (`partial_demand`; both signs of one bit is `contradictory_demand`).
Soundness on acceptance does not rest on the recognizer: a SAT answer is an
explicit model checked against every original clause, and an UNSAT answer is an
implication contradiction whose every edge is re-derived from an original
all-on row plus the original demand rows of its ports (each port on forces its
full demand). Ignoring further clauses only weakens the derived constraints.

Decisions on the recognized class:
  * c1_route: pair-index 2-SAT exactly as claude_c1_direct_lift (same decline
    cases: three-group table, opposite orientation, no port in chosen pair).
  * c3_route: private-bit 2-SAT exactly as claude_c3_joint_orientation (same
    decline cases: three-group table, complementary side).
Meter (actual work, one unit per literal visit): recognition scan, table and
demand indexing, constraint building, 2-SAT edges, lift assignments and the
final clause check. The legacy routes are re-metered by a counting proxy that
counts every literal yielded by iterating a clause (C1 includes its second
recover() inside choice_constraint).

Panels: C1's two censuses and controls, C3's named controls and exhaustive
panel (canonical + signed); malformed/partial/missing-row/overlapping/width/
unrelated controls; random 3-CNF. Z3 for validation only.

Run from the repository root: python3 -m experiments.claude_r2_safe_entry
Written by Opus (Claude Opus 5.5) for todo.md task R2.
"""
from collections import Counter, defaultdict
from itertools import combinations
import json
import random
import time

from experiments.claude_c1_direct_lift import (check_contradiction as c1_check, implication_edges, opposite_controls,
                                               path, two_bit_source)
from experiments.claude_c1_direct_lift import direct_route as legacy_c1
from experiments.claude_c3_joint_orientation import CONTROLS as C3_CONTROLS
from experiments.claude_c3_joint_orientation import check_contradiction as c3_check
from experiments.claude_c3_joint_orientation import joint_route as legacy_c3
from experiments.claude_c3_joint_orientation import table_clauses
from experiments.claude_c3_joint_orientation import two_sat as bits_two_sat
from experiments.claude_choice_interaction import two_group_tables, two_sat as pair_two_sat
from experiments.claude_selector_conflicts import normalize, solve
from experiments.claude_template_choice import build, truth
from experiments.measure_cnf_binary_block_join import presentation

SIGNED = 909


class Decline(Exception):
    pass


def recognize(cnf, meter):
    """Return (info, rows) in recover()'s format, or raise Decline(reason). Never raises anything else."""
    widths = Counter()
    occ3 = defaultdict(set)                         # var -> width-3 variable triples
    binary = []
    triples = defaultdict(set)                       # triple -> rows
    for c in cnf:
        if not isinstance(c, (tuple, list)) or not c:
            raise Decline('malformed')
        meter['recognition_literals'] += len(c)
        if any(not isinstance(l, int) or isinstance(l, bool) or l == 0 for l in c):
            raise Decline('malformed')
        if len({abs(l) for l in c}) != len(c):
            raise Decline('malformed')
        if len(c) == 3:
            t = frozenset(abs(l) for l in c)
            triples[t].add(frozenset(c))
            for v in t:
                occ3[v].add(t)
        elif len(c) == 2:
            binary.append(c)
        else:
            raise Decline('unexpected_width')
    if not triples:
        raise Decline('no_tables')
    if any(len(ts) > 1 for ts in occ3.values()):
        raise Decline('overlapping_tables')
    on, demand = {}, defaultdict(set)
    for a, b in binary:
        meter['recognition_literals'] += 2
        pa, pb = abs(a) in occ3, abs(b) in occ3
        if pa == pb:
            raise Decline('unrelated_binary')
        s, y = (a, b) if pa else (b, a)
        sign = -s
        if on.setdefault(abs(s), sign) != sign:
            raise Decline('inconsistent_port_sign')
        demand[abs(s)].add(y)
    if set(on) != set(occ3):
        raise Decline('port_without_demand')
    # Groups: bits joined through shared ports.
    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for v, ys in demand.items():
        meter['recognition_literals'] += len(ys)
        ys = sorted(abs(y) for y in ys)
        for y in ys[1:]:
            parent[find(y)] = find(ys[0])
        find(ys[0])
    members = defaultdict(list)
    for y in parent:
        members[find(y)].append(y)
    info, gi_of = [], {}
    for root, bits in sorted(members.items(), key=lambda kv: min(kv[1])):
        if len(bits) != 2:
            raise Decline('not_two_bit')
        gi_of[root] = len(info)
        info.append(dict(bits=sorted(bits), ports={}, pairs=Counter()))
    for v, ys in demand.items():
        g = info[gi_of[find(abs(next(iter(ys))))]]
        if len({abs(y) for y in ys}) != len(ys):
            raise Decline('contradictory_demand')
        if len(ys) != 2:
            raise Decline('partial_demand')
        d = frozenset(ys)
        g['ports'][on[v]] = d
        g['pairs'][frozenset({d, frozenset(-x for x in d)})] += 1
    rows = []
    for t in sorted(triples, key=sorted):
        ports = [on[v] for v in sorted(t)]
        required = frozenset(ports) in triples[t]
        for row in triples[t]:
            meter['recognition_literals'] += 3
            # The one assignment violating `row` sets each literal false: port s is on there iff its literal is -s.
            on_count = sum(1 for l in row if l == -on[abs(l)])
            if on_count == (1 if required else 0):
                raise Decline('unexpected_row')
        rows.append((required, ports))
    return info, rows


def c1_route(cnf, meter):
    """claude_c1_direct_lift.direct_route on the recognized structure (no second recovery)."""
    try:
        info, rows = recognize(cnf, meter)
    except Decline as d:
        return 'declined', str(d), None
    group_of, pair_of, pairs = {}, {}, []
    for gi, g in enumerate(info):
        options = sorted(g['pairs'], key=lambda pr: sorted(map(sorted, pr)))
        pairs.append(options)
        for s, d in g['ports'].items():
            group_of[s] = gi
            pair_of[s] = next(i for i, pr in enumerate(options) if d in pr)
    clauses = []
    for req, t in rows:
        if not req:
            continue
        meter['constraint_literals'] += 3
        lits = {(group_of[s], pair_of[s]) for s in t}
        gs = [g for g, _ in lits]
        if len(set(gs)) < len(gs):
            continue
        if len(lits) > 2:
            return 'declined', 'three_group_table', None
        clauses.append(sorted(lits))
    n = len(pairs)
    allc = clauses + [[(g, 0)] for g in range(n) if len(pairs[g]) == 1]
    meter['two_sat_literals'] += sum(len(c) for c in allc)
    sol = pair_two_sat(n, allc)
    if sol is None:
        edges = implication_edges(n, allc)
        for g in range(n):
            f, b = path(edges, (g, 0), (g, 1)), path(edges, (g, 1), (g, 0))
            if f is not None and b is not None:
                cert = dict(group=g, forward=f, backward=b)
                c1_check(cert, allc, meter)
                return 'UNSAT', 'implication_contradiction', cert
        return 'declined', 'no_contradictory_group', None
    required_ports = {s for req, t in rows if req for s in t}
    member = {}
    for gi, (g, options) in enumerate(zip(info, pairs)):
        chosen = options[sol[gi]]
        used = {d for s, d in g['ports'].items() if s in required_ports and d in chosen}
        if len(used) > 1:
            return 'declined', 'opposite_orientation', None
        member[gi] = next(iter(used)) if used else min(chosen, key=sorted)
    x = {}
    for m in member.values():
        for l in m:
            x[abs(l)] = l > 0
            meter['lift_assignments'] += 1
    return lift(cnf, rows, x, lambda s: info[group_of[s]]['ports'][s] == member[group_of[s]], meter)


def c3_route(cnf, meter):
    """claude_c3_joint_orientation.joint_route on the recognized structure."""
    try:
        info, rows = recognize(cnf, meter)
    except Decline as d:
        return 'declined', str(d), None
    group_of = {s: gi for gi, g in enumerate(info) for s in g['ports']}
    clauses = []
    for required, table in rows:
        if not required:
            continue
        meter['constraint_literals'] += 3
        cl, reason = table_clauses(table, info, group_of)
        if cl is None:
            return 'declined', reason, None
        clauses += cl
    meter['two_sat_literals'] += sum(len(c) for c in clauses)
    variables = sorted({b for g in info for b in g['bits']})
    model, cert, _ = bits_two_sat(clauses, variables)
    if model is None:
        c3_check(cert, clauses)
        meter['implication_edges_checked'] += len(cert['edges'])
        return 'UNSAT', 'implication_contradiction', cert
    x = dict(model)
    meter['lift_assignments'] += len(x)
    return lift(cnf, rows, x, lambda s: all(x[abs(l)] == (l > 0) for l in info[group_of[s]]['ports'][s]), meter)


def lift(cnf, rows, x, fits, meter):
    for required, table in rows:
        on = None
        if required:
            on = next((s for s in table if fits(s)), None)
            if on is None:
                return 'declined', 'no_port_in_chosen_pair', None
        for s in table:
            x[abs(s)] = (s == on) == (s > 0)
            meter['lift_assignments'] += 1
    for c in cnf:
        for l in c:
            x.setdefault(abs(l), False)
    for c in cnf:
        meter['clause_check_literals'] += len(c)
        if not any(x[abs(l)] == (l > 0) for l in c):
            return 'declined', 'lift_check_failed', None
    return 'SAT', 'direct_lift', x


# ---- metering the legacy routes ---------------------------------------------------------------

class CountedClause(tuple):
    meter = None

    def __iter__(self):
        for l in tuple.__iter__(self):
            CountedClause.meter['legacy_literal_visits'] += 1
            yield l


def legacy_visits(route, cnf, *args):
    meter = Counter()
    CountedClause.meter = meter
    wrapped = [CountedClause(c) for c in cnf]
    try:
        out = route(wrapped, *args)
    except Exception as e:                           # the defect R2 removes
        out = ('exception', type(e).__name__, None)
    return out, meter['legacy_literal_visits']


def charged(meter):
    return sum(v for k, v in meter.items() if k != 'implication_edges_checked')


# ---- panels ----------------------------------------------------------------------------------

def check(cnf, verdict, cert, z):
    if verdict == 'SAT':
        assert z and all(any(cert[abs(l)] == (l > 0) for l in c) for c in cnf)
    elif verdict == 'UNSAT':
        assert not z


def run_panel(label, cnfs, legacy_sample=200):
    stats, costs = Counter(), Counter()
    worst = dict(c1=0, c3=0, legacy_c1=0, legacy_c3=0)
    for i, cnf in enumerate(cnfs):
        z = solve(cnf)[0]
        stats['sat' if z else 'unsat'] += 1
        for name, route in (('c1', c1_route), ('c3', c3_route)):
            meter = Counter()
            verdict, reason, cert = route(cnf, meter)
            check(cnf, verdict, cert, z)
            stats[f'{name}:{verdict}:{reason}'] += 1
            costs[f'{name}_charged'] += charged(meter)
            worst[name] = max(worst[name], charged(meter))
            for k, v in meter.items():
                costs[f'{name}_{k}'] += v
            if i < legacy_sample:
                if name == 'c1':
                    (lv, lr, _), visits = legacy_visits(legacy_c1, cnf, Counter())
                else:
                    (lv, lr, _), visits = legacy_visits(legacy_c3, cnf)
                stats[f'legacy_{name}_agrees'] += lv == verdict
                stats[f'legacy_{name}_compared'] += 1
                costs[f'legacy_{name}_visits_sampled'] += visits
                costs[f'{name}_charged_sampled'] += charged(meter)
                worst[f'legacy_{name}'] = max(worst[f'legacy_{name}'], visits)
        stats['inputs'] += 1
    return dict(panel=label, **dict(sorted(stats.items())), costs=dict(sorted(costs.items())), worst=worst)


def census_inputs():
    tables = [t for vs in combinations((1, 2, 3), 2) for t in two_group_tables(vs)]
    out = []
    for k in range(1, 4):
        for f in combinations(tables, k):
            out.append(build(list(f)))
    clauses2 = [(a * sa, b * sb) for a, b in combinations((1, 2, 3), 2) for sa in (1, -1) for sb in (1, -1)]
    for mask in range(1, 1 << 12):
        out.append(build([(c[0], c[0], c[1]) for i, c in enumerate(clauses2) if mask >> i & 1]))
    return out


def both(raws, shuffles=(None, SIGNED)):
    return [normalize(presentation(raw, s)[0]) for raw in raws for s in shuffles]


def negative_controls():
    """Named controls that must be declined (or decided exactly), each canonical and signed."""
    base = two_bit_source([[(1, (0, 0)), (2, (1, 1)), (2, (1, 1))], [(1, (1, 1))] * 3])
    sel = [c for c in base if len(c) == 3]
    first = sel[0]
    port = abs(first[0])
    demand = [c for c in base if len(c) == 2 and -port in c]
    rowset = sorted({frozenset(abs(l) for l in c) for c in sel}, key=sorted)
    t0 = sorted(rowset[0])
    all_on = tuple(t0)
    out = {
        'codex_single_clause': [(1, 2, 3)],
        'empty_clause': base + [()],
        'zero_literal': base[:-1] + [(0, 1)],
        'tautology': base + [(1, -1)],
        'unit_clause': base + [(1,)],
        'width_four': base + [(1, 3, 100, 101)],
        'partial_demand': [c for c in base if c != demand[0]],
        'contradictory_demand': base + [(-port, -demand[0][1])],
        'missing_all_on_row': [c for c in base if c != all_on],
        'unexpected_row': base + [(t0[0], -t0[1], t0[2])],
        'overlapping_tables': base + [(t0[0], 200, 201), (-200, 1), (-200, 2), (-201, 1), (-201, 2)],
        'unrelated_binary': base + [(1, 3)],
        'inconsistent_port_sign': base + [(port, 1)],
        'port_without_demand': base + [(300, 301, 302)],
        'three_bit_group': base + [(-port, 5)],
        'random_3cnf_sat': random_3cnf(20, 60, 1),
        'random_3cnf_unsat': random_3cnf(10, 80, 2),
    }
    return out


def random_3cnf(n, m, seed):
    rng = random.Random(seed)
    return [tuple(v * rng.choice((1, -1)) for v in rng.sample(range(1, n + 1), 3)) for _ in range(m)]


MALFORMED = ('empty_clause', 'zero_literal', 'tautology')


def run_controls():
    out = []
    for name, raw in negative_controls().items():
        for shuffle in ((None,) if name in MALFORMED else (None, SIGNED)):
            cnf = [tuple(c) for c in raw] if name in MALFORMED else normalize(presentation(raw, shuffle)[0])
            wellformed = name not in MALFORMED
            z = solve(cnf)[0] if wellformed else None
            row = dict(control=name, shuffle=shuffle, z3=z)
            for rname, route in (('c1', c1_route), ('c3', c3_route)):
                meter = Counter()
                verdict, reason, cert = route(cnf, meter)
                if wellformed:
                    check(cnf, verdict, cert, z)
                row[rname] = f'{verdict}:{reason}'
                row[f'{rname}_charged'] = charged(meter)
            (lv, lr, _), _ = legacy_visits(legacy_c1, cnf, Counter())
            row['legacy_c1'] = f'{lv}:{lr}'
            (lv, lr, _), _ = legacy_visits(legacy_c3, cnf)
            row['legacy_c3'] = f'{lv}:{lr}'
            out.append(row)
    return out


def main():
    t0 = time.process_time()
    controls = run_controls()
    for r in controls:
        print(json.dumps(r), flush=True)
    c1_named, names = opposite_controls()
    c3_named = [two_bit_source(t) for t in C3_CONTROLS.values()]
    panels = [
        run_panel('c1_censuses', both(census_inputs())),
        run_panel('c1_opposite_controls', both([r for r, _ in c1_named])),
        run_panel('c3_named_controls', both(c3_named)),
    ]
    from experiments.claude_c3_joint_orientation import T00, T01, T10, T11
    from itertools import combinations_with_replacement
    ports = [(g, d) for g in (1, 2) for d in (T00, T01, T10, T11)]
    types = list(combinations_with_replacement(ports, 3))
    inst = [list(map(list, combo)) for k in (1, 2) for combo in combinations(types, k)]
    rng = random.Random(20261207)
    inst += [[list(t) for t in rng.sample(types, 3)] for _ in range(3000)]
    panels.append(run_panel('c3_exhaustive', [normalize(two_bit_source(t)) for t in inst]))
    for p in panels:
        print(json.dumps(p), flush=True)
    print(json.dumps(dict(cpu_seconds=round(time.process_time() - t0, 1))))


if __name__ == '__main__':
    main()
