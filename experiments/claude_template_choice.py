"""Verify the reduction from 3-SAT to joint complementary-template selection.

Claude Code contributed the required-table construction and its original census.
The optional tables in the second census make every two-bit group nonbipartite.
Each choice tuple is replayed with the router's source-level certificate checker.
Run from the repository root with python3 -m experiments.claude_template_choice.
"""
from collections import Counter, defaultdict
from itertools import product
import json

from experiments.cnf_affine_boundary_panel import parity
from experiments.cnf_two_center_router import discover, layer_route, lift, physical_normalize, replay
from experiments.claude_selector_conflicts import groups, holds, normalize, solve
from experiments.measure_cnf_binary_block_join import presentation

CUBE = list(product((1, -1), (2, -2), (3, -3)))
SIGNED = 777


def build(seed, n=3, *, optional=False, balance=False):
    p = {v: 2 * v - 1 for v in range(1, n + 1)}
    q = {v: 2 * v for v in range(1, n + 1)}
    nxt = 2 * n + 1
    raw = []
    for clause in seed:
        sel = list(range(nxt, nxt + len(clause)))
        nxt += len(clause)
        raw.extend(tuple(c) for c in parity(sel, 1))
        for s, lit in zip(sel, clause):
            v = abs(lit)
            raw.append((-s, -p[v]))
            raw.append((-s, -q[v] if lit > 0 else q[v]))
    if optional or balance:
        occurrences = Counter(l for c in seed for l in c)
        for i in p:
            a, b = p[i], q[i]
            tables = [((-a, -b), (-a, -b), (a, b)), ((-a, b), (-a, b), (a, -b))]
            if balance:
                delta = occurrences[i] - occurrences[-i]
                minority = (-a, b) if delta > 0 else (-a, -b)
                majority = (-a, -minority[1])
                tables.extend([(minority, minority, majority)] * abs(delta))
            for demands in tables:
                table = tuple(range(nxt, nxt + 3))
                nxt += 3
                raw.append(tuple(-s for s in table))
                raw.extend((-s, t) for s, values in zip(table, demands) for t in values)
    return raw


def truth(seed, n=3):
    return any(all(any((a[abs(l) - 1] if l > 0 else not a[abs(l) - 1]) for l in c) for c in seed)
               for a in product((False, True), repeat=n))


def recover(cnf):
    """Groups -> ports with full demands; tables as triples of port literals."""
    info = []
    port_of_var = {}
    for twins, nbhd in groups(cnf):
        demand = defaultdict(set)
        for y, (P, N) in nbhd.items():
            for s in P:
                demand[s].add(y)
            for s in N:
                demand[s].add(-y)
        bits = sorted(twins)
        full = {s: frozenset(d) for s, d in demand.items() if len(d) == len(bits)}
        pairs = Counter(frozenset({d, frozenset(-x for x in d)}) for d in full.values())
        info.append(dict(bits=bits, ports=full, pairs=pairs))
        for s in full:
            port_of_var[abs(s)] = s
    tables = sorted({frozenset(abs(l) for l in c) for c in cnf if len(c) == 3}, key=sorted)
    tables = [[port_of_var[v] for v in sorted(t)] for t in tables]
    rows = {frozenset(c) for c in cnf if len(c) == 3}
    return info, [(frozenset(table) in rows, table) for table in tables]


def excluded(info, choice):
    out = set()
    for g, pair in zip(info, choice):
        for s, d in g['ports'].items():
            if d not in pair:          # a full demand is compatible only with itself
                out.add(s)
    return out


def original_census():
    rows, agg = [], Counter()
    for mask in range(256):
        seed = [c for i, c in enumerate(CUBE) if mask >> i & 1]
        phi = truth(seed)
        raw = build(seed)
        for shuffle in (None, SIGNED):
            source, _ = presentation(raw, shuffle)
            cnf = normalize(source)
            source_sat, _ = solve(cnf)
            assert source_sat == phi
            info, blocks = recover(cnf)
            assert all(active for active, _ in blocks)
            tables = [t for _, t in blocks]
            work = Counter()
            discover(physical_normalize(source, work), work, templates=True)
            assert not work['template_pairs'] and not work['template_groups']
            # Two observed pairs per group whenever the variable occurs with both signs.
            options = [sorted(g['pairs'], key=lambda pr: sorted(map(sorted, pr))) for g in info]
            good = 0
            for choice in product(*options):
                ex = excluded(info, choice)
                linear = all(any(s not in ex for s in t) for t in tables)
                strong = cnf + [(-s,) for s in sorted(ex)]
                assert solve(strong)[0] == linear
                weak_ex = {abs(s) for s in ex}
                weak = [c for c in cnf if not (len(c) == 2 and weak_ex & {abs(l) for l in c})]
                assert solve(weak)[0]
                good += linear
                agg['choice_tuples_checked'] += 1
            assert (good > 0) == phi
            # Frequency rule: unique most-observed pair per group, else decline.
            decided = None
            freq = []
            for g in info:
                ranked = g['pairs'].most_common()
                if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
                    freq = None
                    break
                freq.append(ranked[0][0])
            if freq is not None:
                ex = excluded(info, freq)
                if all(any(s not in ex for s in t) for t in tables):
                    decided = 'SAT'
            agg['inputs'] += 1
            agg['sat' if phi else 'unsat'] += 1
            agg['groups_with_two_observed_pairs'] += sum(len(g['pairs']) == 2 for g in info)
            agg['groups'] += len(info)
            agg['frequency_declines_tie'] += freq is None
            agg['frequency_decides_sat'] += decided == 'SAT'
            agg['frequency_inconclusive'] += freq is not None and decided is None
            rows.append(dict(mask=mask, shuffle=shuffle, sat=phi, good_choices=good,
                             frequency=('tie' if freq is None else decided or 'inconclusive')))
    return dict(summary=dict(agg),
                examples_missed=[r for r in rows if r['sat'] and r['frequency'] != 'SAT'][:5])


def fixed_certificate(info, blocks, choice):
    """Full types on opposite sides clash on both bits; each retained graph is one biclique."""
    cert_groups, witnesses = [], []
    for g, pair in zip(info, choice, strict=True):
        sides = [[s for s, d in g['ports'].items() if d == member] for member in pair]
        left, right = sorted(sides, key=min)
        cert_groups.append((g['bits'], [(left, right), (left, right)]))
        witnesses.append(min(left))
    return dict(mode='complementary_bounds', groups=cert_groups, blocks=blocks,
                template_ports=witnesses, excluded_ports=sorted(excluded(info, choice)))


def kernel_model(kernel, bits):
    for values in product((False, True), repeat=len(bits)):
        assignment = dict(zip(bits, values))
        if holds(kernel, assignment):
            return assignment
    return None


def activated_case(seed, shuffle, *, n=3, balance=False):
    source, mapping = presentation(build(seed, n=n, optional=True, balance=balance), shuffle)
    work = Counter()
    cnf = physical_normalize(source, work)
    info, blocks = recover(cnf)
    assert len(info) == n and sum(active for active, _ in blocks) == len(seed)
    assert sum(not active for active, _ in blocks) >= 2*n
    for g in info:
        assert len(g['bits']) == 2 and len(set(g['ports'].values())) == 4 and len(g['pairs']) == 2
        if balance:
            assert len(set(g['pairs'].values())) == 1
    # Only the verifier uses the presentation map to compare each recovered pair to a seed variable.
    by_bits = {frozenset((abs(mapping[2*i-1]), abs(mapping[2*i]))): i for i in range(1, n+1)}
    variables = [by_bits[frozenset(g['bits'])] for g in info]
    zero_demands = [frozenset((-mapping[2*i-1], -mapping[2*i])) for i in variables]
    bits = [g['bits'][0] for g in info]
    counts = Counter(inputs=1, groups=len(info))
    for choice in product(*(g['pairs'] for g in info)):
        assignment = {i: d in pair for i, d, pair in zip(variables, zero_demands, choice)}
        good = holds(seed, assignment)
        cert = fixed_certificate(info, blocks, choice)
        outside = set(cert['excluded_ports'])
        assert good == all(any(s not in outside for s in t) for active, t in blocks if active)
        layer = replay(cnf, cert, work, templates=True)
        model = kernel_model(layer.strong, bits)
        assert (model is not None) == good
        if good:
            assert holds(source, lift(layer, model, work))
            counts['lifted_strong_models'] += 1
        assert kernel_model(layer.weak, bits) is not None
        counts['tuples_checked'] += 1
    sat = truth(seed, n=n)
    assert (counts['lifted_strong_models'] > 0) == sat == solve(cnf)[0]

    discovery_work = Counter()
    cert = discover(cnf, discovery_work, templates=True)
    if cert is None:
        assert discovery_work['template_ties'] == 1
        frequency = 'tie'
    else:
        assert discovery_work['template_groups'] == len(info)
        layer = replay(cnf, cert, work, templates=True)
        assert kernel_model(layer.weak, bits) is not None
        frequency = 'SAT' if kernel_model(layer.strong, bits) is not None else 'inconclusive'
    counts['frequency_' + frequency] += 1
    for name, options in (('previous', {'repair': True}), ('union', {'templates': True})):
        answer, model = layer_route(source, Counter(), **options)
        assert answer is None or answer == sat
        if answer:
            assert holds(source, model)
        counts[name + ('_open' if answer is None else '_SAT' if answer else '_UNSAT')] += 1
    return counts


def activated_census(*, balance=False):
    total = Counter()
    for mask in range(256):
        seed = [c for i, c in enumerate(CUBE) if mask & (1 << i)]
        plain = activated_case(seed, None, balance=balance)
        shuffled = activated_case(seed, SIGNED, balance=balance)
        assert plain == shuffled
        total.update(plain)
        total.update(shuffled)
    assert total['inputs'] == 512 and total['tuples_checked'] == 4096
    return dict(total)


def mixed_scopes():
    rows = []
    for seed in ([(1, -2, 3), (2, 4, 5), (-1, -4, -5), (-2, 3, -4)],
                 [*CUBE, (2, 4, 5), (-3, 4, 6)]):
        counts = activated_case(seed, None, n=6, balance=True)
        assert counts == activated_case(seed, SIGNED, n=6, balance=True)
        rows.append(dict(seed=seed, sat=truth(seed, n=6), counts_per_presentation=counts))
    return rows


if __name__ == '__main__':
    result = dict(original=original_census(), activated=activated_census(),
                  all_tied=activated_census(balance=True), mixed_scopes=mixed_scopes())
    print(json.dumps(result, indent=2, sort_keys=True))
