"""Measure universal-port bounds against exact two-center decoding on original CNFs."""
import argparse
from collections import Counter, defaultdict
from functools import partial
from hashlib import sha256
from itertools import product
import gzip
import json
from pathlib import Path
from time import process_time

from experiments.cnf_residual_dag import holds
from experiments.cnf_two_center_router import discover, layer_route, one_bit_bounds, physical_normalize, replay
from experiments.measure_cnf_occurrence_elimination import pivot_gains
from experiments.measure_cnf_two_centers import (
    CERTIFICATES, CPU_BUDGET, CUBE, REPORT, matching_copy, oracle, presentation, prism_seed, scaling_source,
    restricted_connector_copy, timed, wrap)

PREVIOUS = Path('experiments/results/cnf-two-centers/summary.json')
RESULT = Path('experiments/results/cnf-one-bit-bounds')
bounded = partial(layer_route, bounds=True)


def raw_example(sat):
    return presentation(matching_copy([] if sat else CUBE, 3), 42913)[0]


def source_hash(cnf):
    return sha256(json.dumps(cnf, separators=(',', ':')).encode()).hexdigest()


def measure_clock(raw, sat, solver):
    start = process_time()
    trial = timed(raw, sat, solver)
    # Includes the harness's extra complete model check, after the timed router returns.
    trial['cpu_seconds_including_harness_check'] = round(process_time() - start, 6)
    return trial


def matched():
    old = {r['sat']: r for r in json.loads(PREVIOUS.read_bytes())['controls'] if r.get('holes') == 3}
    rows = []
    for sat in (True, False):
        raw = raw_example(sat)
        assert oracle(raw) == sat and len(raw) == old[sat]['clauses']
        before = measure_clock(raw, sat, layer_route)
        after = measure_clock(raw, sat, bounded)
        assert before['answer'] is old[sat]['union']['answer'] is None
        assert after['within_budget'] and after['answer'] == sat
        work = Counter()
        cnf = physical_normalize(raw, work)
        layer = replay(cnf, discover(cnf, work, bounds=True), work, bounds=True)
        rows.append(dict(sat=sat, clauses=len(raw), source_sha256=source_hash(cnf),
                         strong=len(layer.strong), weak=len(layer.weak), same_kernel=layer.strong == layer.weak,
                         previous=before, union=after))
    return rows


def census():
    counts = Counter()
    for mask in range(256):
        seed = [c for i, c in enumerate(CUBE) if mask & (1 << i)]
        sat = mask != 255
        raw = matching_copy(seed, 3)
        for shuffle in (None, 207921):
            source, _ = presentation(raw, shuffle)
            trial = timed(source, sat, bounded)
            assert trial['answer'] == sat and trial['within_budget'] and trial['work']['bound_groups']
            counts['SAT' if sat else 'UNSAT'] += 1
            counts['bound_groups'] += trial['work']['bound_groups']
            counts['inner_checked_type_pairs'] += trial['work']['inner_checked_type_pairs']
            counts['inner_certified_port_pairs'] += trial['work']['inner_certified_port_pairs']
            counts['bound_type_pairs'] += trial['work']['bound_type_pairs']
            counts['bound_uncompressed_port_pairs'] += trial['work']['bound_uncompressed_port_pairs']
            counts['outer_checked_ports'] += trial['work']['outer_checked_ports']
    return counts


def repeated_layer(seed, holes=3, twins=4):
    names = sorted({abs(l) for c in seed for l in c})
    pads = [row for v in names for _ in range(holes) for row in ((v, -v, v), (-v, v, -v))]
    raw = wrap([*seed, *pads], twins)
    first = len(names)*twins + sum(max(3, len(c)) for c in seed) + 1
    remove = set()
    for i, _ in enumerate(names):
        for j in range(holes):
            positive = first + 6*(holes*i+j)
            for k in range(twins):
                target = i*twins+k+1
                if (k-j) % twins < twins//2:
                    remove.add((-(positive+3), -target))
                else:
                    remove.add((-positive, target))
    return [c for c in raw if len(c) != 2 or tuple(c) not in remove]


def staircase_copy(seed, size, copies=5):
    """Require one coordinate for P_i and the opposite of the first j coordinates for Q_j."""
    supports = [(set(range(i*copies, (i+1)*copies)), set(range((i+1)*copies))) for i in range(size)]
    return restricted_connector_copy(seed, size*copies, supports)


def scaling():
    rows = []
    for sat in (True, False):
        def record(raw, axis, size):
            source, _ = presentation(raw, 91037)
            trial = timed(source, sat, bounded)
            assert trial['answer'] == sat and trial['within_budget'] and trial['work']['bound_groups']
            assert oracle(source) == sat
            rows.append(dict(axis=axis, size=size, sat=sat, clauses=len(source),
                             variables=len({abs(l) for c in source for l in c}), union=trial))
            return trial

        for holes in (3, 5, 9, 15):
            raw = matching_copy([] if sat else CUBE, holes, max(10, holes+1))
            record(raw, 'holes', holes)
        for size in (3, 6, 12):
            record(staircase_copy([] if sat else CUBE, size), 'staircase', size)
        for side in (3, 7, 18):
            record(matching_copy(prism_seed(side, sat), 3), 'prism_side', side)
        for width in (3, 4, 5):
            cube = list(product(*[(i, -i) for i in range(1, width+1)]))
            record(matching_copy(cube[1:] if sat else cube, 3, width=width), 'table_width', width)
        raw = [(1,)] if sat else [(1,), (-1,)]
        for depth in (1, 2, 3):
            raw = repeated_layer(raw)
            trial = record(raw, 'depth', depth)
            assert trial['work']['bound_strong_layers'] == depth
    return rows


def crown(sat, size=3, *, force_negative=True):
    """Clone each role three times; force P0 and optionally Q0 (SAT) or Q1 (UNSAT)."""
    blocks = [tuple(range(3*i+1, 3*i+4)) for i in range(2*size)]
    required = {0}
    if force_negative:
        required.add(size if sat else size+1)
    raw = [b if i in required else tuple(-s for s in b) for i, b in enumerate(blocks)]
    bit = 6*size
    for i in range(size):
        for j in range(size):
            if i != j:
                bit += 1
                raw.extend((-s, bit) for s in blocks[i])
                raw.extend((-s, -bit) for s in blocks[size+j])
    return raw


def separate_lanes():
    # Keep only P0 required in the crown. Its outer kernel has a unit; its inner kernel is true.
    base = crown(True, force_negative=False)
    rows = []
    for sat in (True, False):
        raw = list(base)
        if not sat:
            # Independently force conflicting singleton roles. This contradiction
            # survives the relaxation although the crown's unit disappears.
            raw.extend([(25, 26, 27), (28, 29, 30)])
            raw.extend((-s, 31 if s < 28 else -31) for s in range(25, 31))
        source, _ = presentation(raw, 91037)
        cnf = physical_normalize(source, Counter())
        layer = replay(cnf, discover(cnf, Counter(), bounds=True), Counter(), bounds=True)
        assert layer.strong != layer.weak and oracle(source) == sat
        trial = timed(source, sat, bounded)
        work = trial['work']
        assert trial['answer'] == sat and not work['previous_fallbacks']
        assert work['bound_strong_layers'] == 1 and work['bound_weak_layers'] == int(not sat)
        rows.append(dict(sat=sat, strong=layer.strong, weak=layer.weak, union=trial))
    return rows


def triangle_copy(seed, *, width=3):
    """Reverse one demand of an ordinary negative nonhub connector port."""
    raw = matching_copy(seed, 3, width=width)
    targets = defaultdict(list)
    for c in raw:
        if len(c) == 2 and -10 <= c[1] < 0:
            targets[-c[0]].append(c[1])
    port = max(s for s, ts in targets.items() if len(ts) == 10)
    assert (-port, -1) in raw
    return [(-port, 1) if tuple(c) == (-port, -1) else c for c in raw]


def triangle_witness(raw, mapping, source):
    demands = defaultdict(set)
    for c in raw:
        if len(c) == 2 and abs(c[1]) <= 10:
            demands[-c[0]].add(c[1])
    changed, = [s for s, ts in demands.items() if 1 in ts and -2 in ts]
    positive = min(s for s, ts in demands.items() if {1, 2} <= ts)
    negative = min(s for s, ts in demands.items() if {-1, -2} <= ts)
    ports = [mapping[s] for s in (changed, positive, negative)]
    # Each edge is backed by two actual implications in the signed raw input.
    clashes = [(0, 1, -mapping[2]), (0, 2, mapping[1]), (1, 2, mapping[2])]
    binaries = {frozenset(c) for c in source if len(c) == 2}
    for i, j, target in clashes:
        assert frozenset((-ports[i], target)) in binaries
        assert frozenset((-ports[j], -target)) in binaries
    return dict(ports=ports, clashes=clashes)


def pivot_control():
    rows = []
    for sat in (True, False):
        cnf = physical_normalize(triangle_copy([] if sat else CUBE), Counter())
        gains = pivot_gains(cnf)
        frequency = Counter(l for c in cnf for l in c)
        selectors = {abs(l) for c in cnf if len(c) == 3 for l in c}
        expected = Counter()
        for v in {abs(l) for l in frequency}:
            a, b = frequency[v], frequency[-v]
            expected[a+b-8 if v in selectors else a*b-a-b] += 1
        assert gains == expected and min(gains) == 1
        rows.append(dict(sat=sat, first_pivot_gains=gains))
    return rows


def controls():
    rows = []
    for sat in (True, False):
        source, _ = presentation(crown(sat), 927)
        work = Counter()
        cnf = physical_normalize(source, work)
        cert = discover(cnf, work, bounds=True)
        layer = replay(cnf, cert, work, bounds=True)
        assert not oracle(layer.strong) and oracle(layer.weak) and oracle(source) == sat
        assert all(not rects[1][0] and not rects[1][1] for _, rects in cert['groups'])
        run = timed(source, sat, bounded)
        assert run['work']['previous_fallbacks'] and run['answer'] == sat
        rows.append(dict(kind='no_universal_ports', sat=sat, strong=layer.strong, weak=layer.weak, union=run))
        for shuffle in (None, 42913):
            raw = triangle_copy([] if sat else CUBE)
            source, mapping = presentation(raw, shuffle)
            witness = triangle_witness(raw, mapping, source)
            work = Counter()
            assert discover(physical_normalize(source, work), work, bounds=True) is None
            assert oracle(source) == sat
            run = timed(source, sat, bounded)
            assert run['answer'] is None
            rows.append(dict(kind='one_flipped_link', shuffle=shuffle, sat=sat, clauses=len(source),
                             triangle=witness, union=run))
    return rows


def graph_census():
    m, n = 3, 4
    counts = Counter()
    for mask in range(1 << (m*n)):
        graph = {v: set() for v in range(m+n)}
        for i in range(m):
            for j in range(n):
                if mask >> (i*n+j) & 1:
                    graph[i].add(m+j)
                    graph[m+j].add(i)
        outer, inner = one_bit_bounds(graph)
        def edge_masks(edges):
            return [(1 << a) | (1 << b) for a,b in edges]
        original_edges = edge_masks((v, w) for v in graph for w in graph[v] if v < w)
        strong_edges = edge_masks(product(*outer))
        weak_edges = edge_masks(product(*inner))
        for subset in range(1 << (m+n)):
            def independent(edges):
                return all(subset & pair != pair for pair in edges)
            assert independent(strong_edges) <= independent(original_edges) <= independent(weak_edges)
        counts['graphs'] += 1
        counts['boundary_assignments'] += 1 << (m+n)
        counts['equal_graphs'] += len(strong_edges) == len(weak_edges)
        counts['empty_inner_graphs'] += not weak_edges
    return counts


def historical():
    prior_bytes = PREVIOUS.read_bytes()
    prior = json.loads(prior_bytes)['historical']
    data = REPORT.read_bytes()
    cert = json.loads(CERTIFICATES.read_bytes())
    digest = sha256(data).hexdigest()
    assert digest == prior['archive_sha256'] == cert['archive_sha256']
    truths = {r['case']: 'true_labels' in r for r in cert['sources']}
    cases = json.loads(data)['cases']
    assert len(truths) == 87 and truths.keys() == {r['id'] for r in prior['archive']}
    panels = {}
    for panel in ('archive','random'):
        rows = []
        for old in prior[panel]:
            ident = old['id']
            if panel == 'archive':
                source, sat = cases[ident]['source'], truths[ident]
            else:
                source = scaling_source(100, ident)
                sat = oracle(source)
            assert sat == old['sat']
            trial = timed(source, sat, bounded)
            rows.append(dict(id=ident, sat=sat, previous=old['union'], union=trial['answer'],
                             within_budget=trial['within_budget'], bound_layers=trial['work'].get('bound_strong_layers',0)))
            assert trial['answer'] == old['union']
        panels[panel] = rows
    return dict(archive_sha256=digest, previous_sha256=sha256(prior_bytes).hexdigest(), **panels)


def verify_example(row):
    raw = raw_example(row['sat'])
    work = Counter()
    cnf = physical_normalize(raw, work)
    assert source_hash(cnf) == row['source_sha256']
    layer = replay(cnf, row['certificate'], work, bounds=True)
    if row['sat']:
        true = set(row['true_labels'])
        model = {abs(l): abs(l) in true for c in raw for l in c}
        assert true <= model.keys() and holds(raw, model)
    else:
        vs = sorted({abs(l) for c in layer.weak for l in c})
        assert len(vs) == 11
        assert all(not holds(layer.weak, dict(zip(vs, b))) for b in product((False,True),repeat=len(vs)))
    return len(layer.strong), len(layer.weak)


def save_examples():
    rows = []
    for sat in (True,False):
        raw = raw_example(sat)
        work = Counter()
        cnf = physical_normalize(raw, work)
        row = dict(sat=sat, source_sha256=source_hash(cnf), certificate=discover(cnf, work, bounds=True))
        answer, model = bounded(raw, work)
        assert answer == sat
        if sat:
            row['true_labels'] = sorted(v for v,val in model.items() if val)
        verify_example(row)
        rows.append(row)
    RESULT.mkdir(exist_ok=True, parents=True)
    (RESULT/'examples.json.gz').write_bytes(gzip.compress(json.dumps(rows, separators=(',', ':')).encode(), mtime=0))


SECTIONS = dict(matched=matched, graphs=graph_census, controls=controls, separate_lanes=separate_lanes,
                pivot_control=pivot_control, census=census, scaling=scaling, historical=historical)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--section', choices=SECTIONS)
    modes.add_argument('--save-examples', action='store_true')
    modes.add_argument('--verify-examples', action='store_true')
    args = parser.parse_args()
    if args.save_examples:
        save_examples()
    elif args.verify_examples:
        rows = json.loads(gzip.decompress((RESULT/'examples.json.gz').read_bytes()))
        assert [r['sat'] for r in rows] == [True, False]
        print('Replayed both original inputs, checked the SAT witness and exhausted the weak UNSAT kernel.',
              list(map(verify_example, rows)))
    else:
        result = SECTIONS[args.section]() if args.section else {
            'cpu_seconds_per_arm': CPU_BUDGET, **{k: run() for k, run in SECTIONS.items()}}
        print(json.dumps(result, indent=1, sort_keys=True))
