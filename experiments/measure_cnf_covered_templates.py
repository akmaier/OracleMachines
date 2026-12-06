"""Verify conflict-preserving partial templates against the previous original-CNF portfolio."""
import argparse
from collections import Counter, defaultdict
from functools import partial
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

from experiments.claude_growing_guarded_packing import growing_copy
from experiments.cnf_residual_dag import holds
from experiments.cnf_selector_projection import binary_twins
from experiments.cnf_two_center_router import discover, dominance_template_route, layer_route, physical_normalize, replay
from experiments.measure_cnf_complementary_bounds import (
    HELD_OUT, HISTORICAL_ROWS, RESULT as PRIOR, redundant_coordinate, two_flips)
from experiments.measure_cnf_one_bit_bounds import (
    CPU_BUDGET, CUBE, REPORT, oracle, presentation, prism_seed, repeated_layer, scaling_source, source_hash)
from experiments.measure_cnf_one_type_repair import trial

RESULT = Path('experiments/results/cnf-covered-templates/summary.json')
SHUFFLE = 610247
route = partial(layer_route, covered=True)


def half_ports(raw, twins):
    """Generator labels only. Locate exact half-support connector occurrences in the first group."""
    links = defaultdict(set)
    for c in raw:
        if len(c) == 2 and abs(c[1]) <= twins:
            links[-c[0]].add(c[1])
    return {frozenset(ts): port for port, ts in links.items() if len(ts) == twins//2}


def half_pair(ports, twins, i):
    half = frozenset((i + j) % twins + 1 for j in range(twins//2))
    mate = frozenset(-j for j in range(1, twins+1) if j not in half)
    return ports[half], ports[mate]


def distributed_copy(seed, r, *, width=3):
    raw, _, _, twins = growing_copy(seed, r, width=width)
    ports = half_ports(raw, twins)
    pairs = [half_pair(ports, twins, i) for i in range(r)]
    top = max(abs(l) for c in raw for l in c)
    for i in range(1, r-1):
        y = top + i
        raw.extend([(-pairs[i-1][0], y), (-pairs[i+1][0], y), (-pairs[i][1], -y)])
    return raw


def essential_copy(seed):
    raw = two_flips(seed)
    ports = half_ports(raw, 10)
    top = max(abs(l) for c in raw for l in c)
    edges = []
    for i in range(2):
        a, b = half_pair(ports, 10, i)
        bit = top + i + 1
        raw.extend([(-a, bit), (-b, -bit)])
        edges.append((a, b, bit))
    return raw, edges


def obstruction(sat):
    rows = []
    base, edges = essential_copy([] if sat else CUBE)
    for shuffle in (None, SHUFFLE):
        raw, mapping = presentation(base, shuffle)
        cnf = physical_normalize(raw, Counter())
        work = Counter()
        assert discover(cnf, work, covered=True) is None and work['cover_no_support'] == 1
        assert binary_twins(cnf, work) is None and oracle(raw) == sat
        # Directly check in source coordinates that each new edge has exactly one witness.
        mapped = [(mapping[a], mapping[b], mapping[v]) for a, b, v in edges]
        links = defaultdict(set)
        for c in cnf:
            if len(c) == 2:
                for a, b in (c, c[::-1]):
                    links[-a].add(b)
        for a, b, y in mapped:
            assert links[a] & {-l for l in links[b]} == {y}
        assert not any({abs(t) for t in demands} >= {abs(y) for _, _, y in mapped}
                       for demands in links.values())
        result = trial(raw, sat, route)
        assert result['status'] == 'declined'
        rows.append(dict(sat=sat, shuffle=shuffle, sha256=source_hash(cnf), source_edges=mapped,
                         clauses=len(raw), union=result))
    return rows


def verify_example(row):
    raw, _ = presentation(redundant_coordinate([] if row['sat'] else CUBE, row['links'] == 3), row['shuffle'])
    work = Counter()
    cnf = physical_normalize(raw, work)
    assert source_hash(cnf) == row['sha256']
    cert = discover(cnf, work, covered=True)
    assert cert['excluded_ports'] == row['excluded_ports'] and cert['template_ports'] == row['template_ports']
    layer = replay(cnf, cert, work, covered=True)
    assert source_hash(layer.weak) == row['weak_sha256']
    if row['sat']:
        names = {abs(l) for c in raw for l in c}
        true = set(row['true_labels'])
        assert true <= names and holds(raw, {v: v in true for v in names})
    else:
        names = sorted({abs(l) for c in layer.weak for l in c})
        assert 1 << len(names) == row['weak_assignments_checked']
        assert all(not holds(layer.weak, dict(zip(names, bits)))
                   for bits in product((False, True), repeat=len(names)))


def matched():
    old = json.loads(PRIOR.read_bytes())
    rows = []
    for links, panel in ((2, 'remainder'), (3, 'distributed_edges')):
        for saved in old[panel]:
            sat, shuffle = saved['sat'], saved['shuffle']
            raw, _ = presentation(redundant_coordinate([] if sat else CUBE, links == 3), shuffle)
            work = Counter()
            cnf = physical_normalize(raw, work)
            assert source_hash(cnf) == saved['sha256'] and saved['union']['status'] == 'declined'
            before = trial(raw, sat, dominance_template_route, cutoff=True)
            after = trial(raw, sat, route, cutoff=True)
            assert before['answer'] == (None if links == 3 else sat)
            assert after['answer'] == sat and after['within_budget'] and after['work']['covered_groups'] == 1
            cert = discover(cnf, work, covered=True)
            layer = replay(cnf, cert, work, covered=True)
            row = dict(sat=sat, shuffle=shuffle, links=links, sha256=saved['sha256'], clauses=len(raw),
                       previous=before, union=after, template_ports=cert['template_ports'],
                       excluded_ports=cert['excluded_ports'], weak_sha256=source_hash(layer.weak),
                       strong_clauses=len(layer.strong), weak_clauses=len(layer.weak))
            if sat:
                _, model = route(raw, Counter())
                row['true_labels'] = sorted(v for v, value in model.items() if value)
            else:
                row['weak_assignments_checked'] = 1 << len({abs(l) for c in layer.weak for l in c})
            verify_example(row)
            rows.append(row)
    return rows


def census():
    counts = Counter()
    for mask in range(256):
        seed = [c for i, c in enumerate(CUBE) if mask & (1 << i)]
        sat = mask != 255
        base = redundant_coordinate(seed, split=True)
        for shuffle in (None, SHUFFLE):
            raw, _ = presentation(base, shuffle)
            cnf = physical_normalize(raw, Counter())
            assert discover(cnf, Counter(), templates=True) is None and binary_twins(cnf, Counter()) is None
            answer = trial(raw, sat, route, cutoff=True)
            assert answer['answer'] == sat and answer['within_budget'] and answer['work']['covered_groups'] == 1
            counts['SAT' if sat else 'UNSAT'] += 1
            counts['max_cpu_seconds'] = max(counts['max_cpu_seconds'], answer['cpu_seconds'])
    return counts


def optional_layer(seed):
    raw = repeated_layer(seed)
    top = max(abs(l) for c in raw for l in c)
    a, b, y = top + 22, top + 23, top + 24
    for i, demands in enumerate(((a, b), (-a, -b), (a, -b), (-a, b), (a, b), (a, y), (-a, -y))):
        table = tuple(range(top + 3*i+1, top + 3*i+4))
        raw.append(tuple(-s for s in table))
        raw.extend((-s, t) for s in table for t in demands)
    return raw


def scaling():
    rows = []

    def record(raw, sat, axis, size, shuffle, omitted):
        source, mapping = presentation(raw, shuffle)
        result = trial(source, sat, route, cutoff=True)
        assert result['answer'] == sat and result['within_budget']
        assert result['work']['covered_omitted_coordinates'] == omitted and not result['work']['previous_fallbacks']
        cnf = physical_normalize(source, Counter())
        if axis != 'depth':
            # The signed generator map enters only after independent source discovery.
            cert = discover(cnf, Counter(), covered=True)
            witness, = (s for s in cert['template_ports'] if s is not None)
            layer = replay(cnf, cert, Counter(), covered=True)
            twins = 2*size+2 if axis == 'packing' else 10
            assert {abs(l) for l in layer.demands[witness]} == {abs(mapping[v]) for v in range(1, twins+1)}
        rows.append(dict(axis=axis, size=size, sat=sat, shuffle=shuffle, clauses=len(raw),
                         sha256=source_hash(cnf), union=result))
        return result['work']

    for sat in (True, False):
        for r in (3, 4, 8, 16, 32):
            raw = distributed_copy([] if sat else CUBE, r)
            for shuffle in (None, SHUFFLE):
                record(raw, sat, 'packing', r, shuffle, r-2)
        for side in (3, 7, 18):
            record(distributed_copy(prism_seed(side, sat), 4), sat, 'prism_side', side, SHUFFLE, 2)
        for width in (3, 4, 5):
            cube = list(product(*[(i, -i) for i in range(1, width+1)]))
            record(distributed_copy(cube[1:] if sat else cube, 4, width=width), sat, 'width', width, SHUFFLE, 2)
        raw = [(1,)] if sat else [(1,), (-1,)]
        for depth in (1, 2, 3):
            raw = optional_layer(raw)
            work = record(raw, sat, 'depth', depth, SHUFFLE, depth)
            assert work['bound_strong_layers'] == depth and work['covered_groups'] == depth
    return rows


def historical():
    prior_bytes = PRIOR.read_bytes()
    prior = json.loads(prior_bytes)['historical']
    baseline_bytes = HISTORICAL_ROWS.read_bytes()
    assert sha256(baseline_bytes).hexdigest() == prior['baseline_rows_sha256']
    baseline = json.loads(baseline_bytes)['historical']
    data = REPORT.read_bytes()
    assert sha256(data).hexdigest() == baseline['archive_sha256'] == prior['archive_sha256']
    cases = json.loads(data)['cases']
    stats = dict(archive_sha256=prior['archive_sha256'], previous_sha256=sha256(prior_bytes).hexdigest())
    for panel in ('archive', 'random'):
        work = Counter()
        for row in baseline[panel]:
            i = row['id']
            raw = cases[i]['source'] if panel == 'archive' else scaling_source(100, i)
            cnf = physical_normalize(raw, work)
            assert discover(cnf, work, covered=True) is None and binary_twins(cnf, work) is None
        stats[panel] = dict(cases=len(baseline[panel]), union_decided=prior[panel]['union_decided'],
                           new_decisions=0, additional_scan_work=work)
    return stats


SECTIONS = dict(matched=matched, census=census, scaling=scaling, historical=historical,
                obstruction_sat=partial(obstruction, True), obstruction_unsat=partial(obstruction, False))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--section', choices=SECTIONS)
    mode.add_argument('--verify-examples', action='store_true')
    args = parser.parse_args()
    if args.verify_examples:
        rows = json.loads(RESULT.read_bytes())['matched']
        assert len(rows) == 8 and {(r['links'], r['sat'], r['shuffle']) for r in rows} == set(
            product((2, 3), (False, True), (None, HELD_OUT)))
        for row in rows:
            verify_example(row)
        print('Replayed four source models and four exhaustive weak-kernel refutations.')
    else:
        out = SECTIONS[args.section]() if args.section else {
            'cpu_seconds_per_arm': CPU_BUDGET, **{k: f() for k, f in SECTIONS.items()}}
        print(json.dumps(out, indent=1, sort_keys=True))
