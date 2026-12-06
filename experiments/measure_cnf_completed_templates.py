"""Fit a complementary pair to original selector demands and check both source verdicts."""
import argparse
from collections import Counter, defaultdict
from functools import partial
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

from experiments.claude_growing_guarded_packing import growing_copy
from experiments.claude_template_choice import build
from experiments.cnf_residual_dag import holds
from experiments.cnf_two_center_router import discover, layer_route, physical_normalize, replay
from experiments.measure_cnf_covered_templates import RESULT as PRIOR, SHUFFLE, essential_copy, half_pair, half_ports
from experiments.measure_cnf_complementary_bounds import HISTORICAL_ROWS
from experiments.measure_cnf_one_bit_bounds import (
    CPU_BUDGET, CUBE, REPORT, oracle, presentation, prism_seed, repeated_layer, scaling_source, source_hash)
from experiments.measure_cnf_one_type_repair import trial

RESULT = Path('experiments/results/cnf-completed-templates/summary.json')
HELD_OUT = 612383
route = partial(layer_route, completion=True)


def verify_example(row):
    base, _ = essential_copy([] if row['sat'] else CUBE)
    raw, _ = presentation(base, row['shuffle'])
    cnf = physical_normalize(raw, Counter())
    assert source_hash(cnf) == row['sha256']
    # Replay the stored certificate directly on the original input, without rediscovery.
    layer = replay(cnf, row['certificate'], Counter(), completion=True)
    assert row['weak_sha256'] == source_hash(layer.weak)
    if row['sat']:
        names = {abs(l) for c in raw for l in c}
        true = set(row['true_labels'])
        assert true <= names and holds(raw, {v: v in true for v in names})
    else:
        names = sorted({abs(l) for c in layer.weak for l in c})
        assert row['weak_assignments_checked'] == 1 << len(names)
        assert all(not holds(layer.weak, dict(zip(names, a))) for a in product((False, True), repeat=len(names)))


def matched():
    old = json.loads(PRIOR.read_bytes())
    rows = []
    for saved in old['obstruction_sat'] + old['obstruction_unsat']:
        sat, shuffle = saved['sat'], saved['shuffle']
        base, _ = essential_copy([] if sat else CUBE)
        raw, _ = presentation(base, shuffle)
        cnf = physical_normalize(raw, Counter())
        assert source_hash(cnf) == saved['sha256'] and saved['union']['status'] == 'declined'
        before = trial(raw, sat, partial(layer_route, covered=True), cutoff=True)
        after = trial(raw, sat, route, cutoff=True)
        assert before['answer'] is None and after['answer'] == sat and after['within_budget']
        assert after['work']['completed_coordinates'] == 2 and not after['work']['previous_fallbacks']
        cert = discover(cnf, Counter(), completion=True)
        layer = replay(cnf, cert, Counter(), completion=True)
        row = dict(sat=sat, shuffle=shuffle, sha256=saved['sha256'], clauses=len(raw), previous=before,
                   previous_natural_seconds=saved['union']['cpu_seconds'], union=after,
                   certificate=cert, weak_sha256=source_hash(layer.weak), weak_clauses=len(layer.weak))
        if sat:
            _, model = route(raw, Counter())
            row['true_labels'] = sorted(v for v, value in model.items() if value)
        else:
            row['weak_assignments_checked'] = 1 << len({abs(l) for c in layer.weak for l in c})
        verify_example(row)
        rows.append(row)
    return rows


def conflicting_source(sat):
    raw, edges = essential_copy([] if sat else CUBE)
    a, b = edges[0][0], edges[1][0]
    bit = max(abs(l) for c in raw for l in c) + 1
    raw.extend([(-a, bit), (-b, -bit)])
    return raw, a, b, bit


def triangle_witness(cnf, mapping, a, b, bit):
    """Verify a triangle remaining after the popular anchor filters the two mixed types."""
    anchor = {mapping[v] for v in range(1, 11)}
    old_bits = {abs(v) for v in anchor}
    implicated = {mapping[a], mapping[b]}
    links = defaultdict(set)
    for clause in cnf:
        if len(clause) == 2:
            for x, y in (clause, clause[::-1]):
                links[-x].add(y)
    # All ports in the affected component have a nonempty demand on these ten original bits.
    affected = {s: d for s, d in links.items() if any(abs(l) in old_bits for l in d)}
    def opposite(demand):
        return frozenset(-l for l in demand)

    scores = Counter(frozenset((frozenset(d), opposite(d))) for d in affected.values())
    winner, runner_up = scores.most_common(2)
    assert winner[1] > runner_up[1] and frozenset(anchor) in winner[0]
    same = {s for s, d in affected.items() if not (d & opposite(anchor))}
    assert implicated <= same and links[mapping[a]] & opposite(links[mapping[b]]) == {mapping[bit]}
    # This surviving opposite port clashes with both endpoints on original coordinates.
    third = min(s for s, d in affected.items() if d == opposite(anchor))
    for s in implicated:
        assert links[s] & opposite(links[third])
    return [mapping[a], mapping[b], third]


def conflicting(sat):
    raw, a, b, bit = conflicting_source(sat)
    rows = []
    for shuffle in (None, HELD_OUT):
        source, mapping = presentation(raw, shuffle)
        work = Counter()
        cnf = physical_normalize(source, work)
        assert oracle(cnf) == sat
        assert discover(cnf, work, completion=True) is None and work['completion_contradictions'] == 1
        result = trial(source, sat, route)
        assert result['status'] == 'declined'
        rows.append(dict(sat=sat, shuffle=shuffle, sha256=source_hash(cnf), clauses=len(raw), union=result,
                         retained_triangle=triangle_witness(cnf, mapping, a, b, bit)))
    return rows


def essential_family(seed, r, width=3, *, paired_defects=False):
    raw, plan, _, twins = growing_copy(seed, r, width=width)
    ports = half_ports(raw, twins)
    top = max(abs(l) for c in raw for l in c)
    for i in range(r):
        a, b = half_pair(ports, twins, i)
        bit = top + i + 1
        raw.extend([(-a, bit), (-b, -bit)])
        if paired_defects and i < 2*(r//2):
            extra = top + r + i//2 + 1
            raw.append((-a, extra if i % 2 == 0 else -extra))
    return raw, plan


def exception_growth():
    rows = []
    for r in (2, 5, 8, 16, 32):
        for sat in (True, False):
            base, plan = essential_family([] if sat else CUBE, r, paired_defects=True)
            source, mapping = presentation(base, HELD_OUT)
            work = Counter()
            cnf = physical_normalize(source, work)
            assert discover(cnf, work, completion=True) is None and work['completion_contradictions'] == 1
            # Generator labels are used only to exhibit and check matching lower and upper bounds.
            twins = 2*r+2
            anchor = {mapping[v] for v in range(1, twins+1)}
            old_bits = {abs(v) for v in anchor}
            port_demands = defaultdict(set)
            long_vars = {abs(l) for c in cnf if len(c) > 2 for l in c}
            for c in cnf:
                if len(c) == 2:
                    s, t = c if abs(c[0]) in long_vars else c[::-1]
                    port_demands[-s].add(t)
            types = {s: d for s, d in port_demands.items() if old_bits.intersection(map(abs, d))}
            negatives = {-v for v in anchor}
            blocked = {s for s, d in types.items() if d & anchor and d & negatives}
            assert blocked == {mapping[s] for s, _ in plan}
            pure = {s: d for s, d in types.items() if s not in blocked}
            # All fresh bits follow the planted positive shore except the odd endpoint of each defect.
            last = max(abs(l) for c in base for l in c)
            fresh = {mapping[v] for v in range(last-r-r//2+1, last+1)}
            positive = anchor | fresh
            inverse = {-v for v in positive}
            failed = {s for s, d in pure.items() if not (d <= positive or d <= inverse)}
            ports = half_ports(base, twins)
            pairs = [(mapping[half_pair(ports, twins, i)[0]], mapping[half_pair(ports, twins, i+1)[0]])
                     for i in range(0, r-1, 2)]
            assert len({frozenset(pure[s]) for pair in pairs for s in pair}) == 2*(r//2)
            for a, b in pairs:
                assert pure[a] & anchor and pure[b] & anchor
                assert not (pure[a] | pure[b]) & negatives
                assert pure[a] & {-v for v in pure[b]}
            assert failed == {b for _, b in pairs}
            rows.append(dict(r=r, sat_seed=sat, sha256=source_hash(cnf), originally_excluded=len(blocked),
                             disjoint_pairs=pairs, minimum_additional_types=len(failed)))
    return rows


def optional_layer(seed):
    raw = repeated_layer(seed)
    top = max(abs(l) for c in raw for l in c)
    a, b, y, z = range(top + 28, top + 32)
    for i, demands in enumerate(((a, b), (-a, -b), (a, -b), (-a, b), (a, b),
                                 (a, y), (-b, -y), (b, z), (-a, -z))):
        table = tuple(range(top + 3*i+1, top + 3*i+4))
        raw.append(tuple(-s for s in table))
        raw.extend((-s, t) for s in table for t in demands)
    return raw


def scaling():
    rows = []

    def record(raw, plan, axis, size, sat, expected, shuffle=HELD_OUT):
        source, mapping = presentation(raw, shuffle)
        cnf = physical_normalize(source, Counter())
        if plan is not None:
            cert = discover(cnf, Counter(), completion=True)
            assert set(cert['excluded_ports']) == {mapping[port] for port, _ in plan}
        result = trial(source, sat, route, cutoff=True)
        assert result['answer'] == sat and result['within_budget']
        assert result['work']['completed_coordinates'] == expected and not result['work']['previous_fallbacks']
        if axis == 'depth':
            assert result['work']['bound_strong_layers'] == size
        rows.append(dict(axis=axis, size=size, sat=sat, shuffle=shuffle, clauses=len(raw),
                         sha256=source_hash(cnf), union=result))

    for sat in (True, False):
        for r in (2, 4, 8, 16, 32):
            raw, plan = essential_family([] if sat else CUBE, r)
            for shuffle in (None, HELD_OUT):
                record(raw, plan, 'essential_coordinates', r, sat, r, shuffle)
        for side in (3, 7, 18):
            raw, plan = essential_family(prism_seed(side, sat), 4)
            record(raw, plan, 'prism_side', side, sat, 4)
        for width in (3, 4, 5):
            cube = list(product(*[(i, -i) for i in range(1, width+1)]))
            raw, plan = essential_family(cube[1:] if sat else cube, 4, width)
            record(raw, plan, 'width', width, sat, 4)
        raw = [(1,)] if sat else [(1,), (-1,)]
        for depth in (1, 2, 3):
            raw = optional_layer(raw)
            record(raw, None, 'depth', depth, sat, 2*depth)
    return rows


def census():
    counts = Counter()
    for mask in range(256):
        seed = [c for i, c in enumerate(CUBE) if mask & (1 << i)]
        sat = mask != 255
        for tied in (False, True):
            base = build(seed, optional=True, balance=True) if tied else essential_copy(seed)[0]
            for shuffle in (None, HELD_OUT):
                source, _ = presentation(base, shuffle)
                result = trial(source, sat, route, cutoff=True)
                assert result['answer'] == sat and result['within_budget']
                if tied:
                    work = Counter()
                    assert discover(physical_normalize(source, work), work, completion=True) is None
                    assert work['template_ties'] == 1
                else:
                    assert result['work']['completed_coordinates'] == 2
                panel = 'tied_fallback' if tied else 'essential'
                counts[panel + ('_SAT' if sat else '_UNSAT')] += 1
                counts[panel + '_max_seconds'] = max(counts[panel + '_max_seconds'], result['cpu_seconds'])
    return counts


def historical():
    data = REPORT.read_bytes()
    old = json.loads(PRIOR.read_bytes())['historical']
    baseline = json.loads(HISTORICAL_ROWS.read_bytes())['historical']
    assert sha256(data).hexdigest() == baseline['archive_sha256'] == old['archive_sha256']
    cases = json.loads(data)['cases']
    stats = dict(archive_sha256=old['archive_sha256'], previous_sha256=sha256(PRIOR.read_bytes()).hexdigest())
    for panel in ('archive', 'random'):
        work = Counter()
        for row in baseline[panel]:
            i = row['id']
            raw = cases[i]['source'] if panel == 'archive' else scaling_source(100, i)
            assert discover(physical_normalize(raw, work), work, completion=True) is None
        stats[panel] = dict(cases=len(baseline[panel]), additional_scan_work=work,
                           new_decisions=0, union_decided=old[panel]['union_decided'])
    return stats


SECTIONS = dict(matched=matched, scaling=scaling, census=census, historical=historical,
                exception_growth=exception_growth,
                conflicting_sat=partial(conflicting, True), conflicting_unsat=partial(conflicting, False))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--section', choices=SECTIONS)
    mode.add_argument('--verify-examples', action='store_true')
    args = parser.parse_args()
    if args.verify_examples:
        rows = json.loads(RESULT.read_bytes())['matched']
        assert len(rows) == 4 and {(r['sat'], r['shuffle']) for r in rows} == set(product((False, True), (None, SHUFFLE)))
        for row in rows:
            verify_example(row)
        print('Replayed both original SAT models and both exhaustive weak-kernel refutations.')
    else:
        result = SECTIONS[args.section]() if args.section else {
            'cpu_seconds_per_arm': CPU_BUDGET, **{key: f() for key, f in SECTIONS.items()}}
        print(json.dumps(result, indent=1, sort_keys=True))
