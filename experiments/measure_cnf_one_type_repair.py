"""Measure checked strong/weak selector bounds after deleting one demand type per private group."""
import argparse
from collections import Counter, defaultdict
from functools import partial
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path
import signal
from time import process_time

from experiments.claude_odd_cycle_packing import connected, disjoint_triangles, min_transversal, type_graph
from experiments.claude_selector_conflicts import groups, normalize
from experiments.cnf_residual_dag import holds
from experiments.cnf_two_center_router import discover, layer_route, lift, physical_normalize, replay
from experiments.measure_cnf_one_bit_bounds import (
    CPU_BUDGET, CUBE, REPORT, bounded, oracle, presentation, prism_seed, repeated_layer,
    scaling_source, source_hash, triangle_copy)

PREVIOUS = Path('experiments/results/cnf-one-bit-bounds/summary.json')
RESULT = Path('experiments/results/cnf-one-type-repair/summary.json')
repaired = partial(layer_route, repair=True)


def trial(raw, truth, route, *, cutoff=False):
    """Time the original-input route including an independent check of a returned model."""
    def expired(signum, frame):
        raise TimeoutError('CPU budget')

    work = Counter()
    if cutoff:
        handler = signal.signal(signal.SIGPROF, expired)
        signal.setitimer(signal.ITIMER_PROF, CPU_BUDGET)
    start = process_time()
    try:
        answer, model = route(raw, work)
        assert answer is None or answer == truth
        if answer:
            assert holds(raw, model) and set(model) == {abs(l) for c in raw for l in c}
        status = 'declined' if answer is None else 'decided'
    except TimeoutError:
        if not cutoff:
            raise
        answer, status = None, 'budget'
    finally:
        if cutoff:
            signal.setitimer(signal.ITIMER_PROF, 0)
            signal.signal(signal.SIGPROF, handler)
    elapsed = process_time() - start
    return dict(answer=answer, status=status, cpu_seconds=round(elapsed, 6),
                within_budget=elapsed <= CPU_BUDGET and status != 'budget', work=work)


def verify_witness(row, raw, source):
    assert source_hash(source) == row['sha256']
    cert = discover(source, Counter(), repair=True)
    assert cert['excluded_ports'] == row['excluded'] and len(row['excluded']) == 1
    layer = replay(source, cert, Counter(), repair=True)
    assert (len(layer.strong), len(layer.weak)) == (row['strong'], row['weak'])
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
    old = {(r['sat'], r['shuffle']): r for r in json.loads(PREVIOUS.read_bytes())['controls']
           if r['kind'] == 'one_flipped_link'}
    rows = []
    for (sat, shuffle), prev in old.items():
        raw, _ = presentation(triangle_copy([] if sat else CUBE), shuffle)
        source = physical_normalize(raw, Counter())
        assert len(raw) == prev['clauses'] and prev['union']['answer'] is None
        before = trial(raw, sat, bounded, cutoff=True)
        after = trial(raw, sat, repaired, cutoff=True)
        assert before['answer'] is None and after['answer'] == sat and after['within_budget']
        cert = discover(source, Counter(), repair=True)
        layer = replay(source, cert, Counter(), repair=True)
        assert len(cert['excluded_ports']) == 1 and oracle(source) == sat
        row = dict(sat=sat, shuffle=shuffle, clauses=len(raw), sha256=source_hash(source),
                   excluded=cert['excluded_ports'], previous=before, union=after,
                   strong=len(layer.strong), weak=len(layer.weak))
        if sat:
            _, model = repaired(raw, Counter())
            row['true_labels'] = sorted(v for v, value in model.items() if value)
        else:
            row['weak_assignments_checked'] = 1 << len({abs(l) for c in layer.weak for l in c})
        verify_witness(row, raw, source)
        rows.append(row)
    return rows


def census():
    counts = Counter()
    for mask in range(256):
        seed = [c for i, c in enumerate(CUBE) if mask & (1 << i)]
        sat = mask != 255
        raw = triangle_copy(seed)
        for shuffle in (None, 207921):
            case, _ = presentation(raw, shuffle)
            assert discover(physical_normalize(case, Counter()), Counter(), bounds=True) is None
            result = trial(case, sat, repaired)
            work = result['work']
            assert result['answer'] == sat and result['within_budget']
            assert work['repaired_groups'] == 1 and not work['previous_fallbacks']
            counts['SAT' if sat else 'UNSAT'] += 1
            counts['max_candidates'] = max(counts['max_candidates'], work['repair_candidates'])
            counts['max_seconds'] = max(counts['max_seconds'], result['cpu_seconds'])
            counts['repair_candidates'] += work['repair_candidates']
    return counts


def with_optional_triangle(seed):
    """Wrap one layer and add three optional tables with pairwise incompatible port types."""
    raw = repeated_layer(seed)
    top = max(abs(l) for c in raw for l in c)
    a, b = top + 10, top + 11
    for i, demands in enumerate(((a, b), (-a, b), (-b,))):
        ports = tuple(range(top + 3*i + 1, top + 3*i + 4))
        raw.append(tuple(-s for s in ports))
        raw.extend((-s, t) for s in ports for t in demands)
    return raw


def scaling():
    rows = []

    def record(raw, sat, axis, size):
        case, _ = presentation(raw, 137291)
        result = trial(case, sat, repaired)
        assert result['answer'] == sat and result['within_budget']
        assert result['work']['repaired_groups'] >= 1 and not result['work']['previous_fallbacks']
        rows.append(dict(axis=axis, size=size, sat=sat, clauses=len(raw), union=result))
        return result

    for sat in (True, False):
        for size in (3, 7, 18):
            record(triangle_copy(prism_seed(size, sat)), sat, 'prism_side', size)
        for width in (3, 4, 5):
            cube = list(product(*[(i, -i) for i in range(1, width + 1)]))
            record(triangle_copy(cube[1:] if sat else cube, width=width), sat, 'table_width', width)
        raw = [(1,)] if sat else [(1,), (-1,)]
        for depth in (1, 2, 3):
            raw = with_optional_triangle(raw)
            result = record(raw, sat, 'depth', depth)
            assert result['work']['bound_strong_layers'] == depth
            assert result['work']['repaired_groups'] == depth
    return rows


def two_flips(seed):
    raw = triangle_copy(seed)
    demands = defaultdict(set)
    for c in raw:
        if len(c) == 2 and abs(c[1]) <= 10:
            demands[-c[0]].add(c[1])
    other = max(s for s, ts in demands.items() if ts == set(range(-10, 0)))
    return [(-other, 2) if tuple(c) == (-other, -2) else c for c in raw]


def triangle_packing(source, private):
    """Check two disjoint triangles on distinct demand types using physical signed clauses."""
    demands = defaultdict(set)
    for c in source:
        if len(c) == 2:
            for a, t in (c, c[::-1]):
                if abs(t) in private:
                    demands[-a].add(t)
    members = {frozenset(ts): s for s, ts in sorted(demands.items())}
    triangles = []
    for types in combinations(members, 3):
        if all(any(-t in b for t in a) for a, b in combinations(types, 2)):
            for earlier in triangles:
                if set(earlier).isdisjoint(types):
                    return [[members[t] for t in tri] for tri in (earlier, types)]
            triangles.append(types)
    raise AssertionError('No two type-disjoint triangles')


def remainder():
    rows = []
    for sat in (True, False):
        raw = two_flips([] if sat else CUBE)
        for shuffle in (None, 42913):
            source, mapping = presentation(raw, shuffle)
            assert oracle(source) == sat
            witnesses = triangle_packing(source, {abs(mapping[t]) for t in range(1, 11)})
            work = Counter()
            assert discover(physical_normalize(source, work), work, repair=True) is None
            # Run to natural completion to distinguish a decline from a timeout.
            result = trial(source, sat, repaired)
            assert result['status'] == 'declined'
            rows.append(dict(sat=sat, shuffle=shuffle, clauses=len(source), triangles=witnesses,
                             candidates=work['repair_candidates'], sha256=source_hash(physical_normalize(source, Counter())),
                             union=result))
    return rows


def historical():
    prior_bytes = PREVIOUS.read_bytes()
    old = json.loads(prior_bytes)['historical']
    data = REPORT.read_bytes()
    assert sha256(data).hexdigest() == old['archive_sha256']
    cases = json.loads(data)['cases']
    rows = {}
    for panel in ('archive', 'random'):
        counts = Counter(roots_recognized=0)
        for row in old[panel]:
            ident = row['id']
            raw = cases[ident]['source'] if panel == 'archive' else scaling_source(100, ident)
            # If discovery declines at the root, the code calls the exact previous router.
            work = Counter()
            cert = discover(physical_normalize(raw, work), work, repair=True)
            answer = row['union']
            if cert is not None:
                result = trial(raw, row['sat'], repaired)
                answer = result['answer']
                counts['roots_recognized'] += 1
            counts['cases'] += 1
            counts['previous_decided'] += row['union'] is not None
            counts['union_decided'] += answer is not None
            counts['new_decisions'] += row['union'] is None and answer is not None
        rows[panel] = counts
    return dict(previous_sha256=sha256(prior_bytes).hexdigest(), archive_sha256=old['archive_sha256'], **rows)


def graph_source(n, edges, required):
    """Clone each type into one three-port table, with a shared consistent demand for connectivity."""
    tables = [tuple(range(3*v+1, 3*v+4)) for v in range(n)]
    tag = 3*n+1
    raw = [table if v in required else tuple(-s for s in table) for v, table in enumerate(tables)]
    raw.extend((-s, tag) for table in tables for s in table)
    for bit, (a, b) in enumerate(edges, tag+1):
        raw.extend((-s, bit) for s in tables[a])
        raw.extend((-s, -bit) for s in tables[b])
    return raw


def graph_census():
    pairs = list(combinations(range(4), 2))
    counts = Counter()
    for edge_mask in range(1 << len(pairs)):
        edges = [e for i, e in enumerate(pairs) if edge_mask & (1 << i)]
        for required_mask in range(16):
            required = {v for v in range(4) if required_mask & (1 << v)}
            truth = all(a not in required or b not in required for a, b in edges)
            raw = graph_source(4, edges, required)
            work = Counter()
            source = physical_normalize(raw, work)
            cert = discover(source, work, repair=True)
            # K4 is the only four-vertex graph that stays nonbipartite after every deletion.
            if len(edges) == 6:
                assert cert is None
                counts['declined'] += 1
                continue
            layer = replay(source, cert, work, repair=True)
            (ids, _), = cert['groups']
            candidates = [{ids[0]: value} for value in (False, True)]
            models = [bits for bits in candidates if holds(layer.strong, bits)]
            weak_sat = any(holds(layer.weak, bits) for bits in candidates)
            assert bool(models) <= truth <= weak_sat
            for bits in models:
                assert holds(source, lift(layer, bits, work))
            counts['bounds_checked'] += 1
            counts['repaired'] += bool(cert['excluded_ports'])
            counts['bounds_inconclusive'] += not models and weak_sat
    return dict(graphs=64, table_masks=16, **counts)


def bridge_family():
    rows = []
    for r in range(1, 5):
        triangles = [edge for i in range(r) for edge in combinations(range(3*i, 3*i+3), 2)]
        bridges = [(3*i-1, 3*i) for i in range(1, r)]
        for sat in (True, False):
            raw = graph_source(3*r, triangles + bridges, {0} if sat else {0, 1})
            for shuffle in (None, 42913, 7):
                source, _ = presentation(raw, shuffle)
                cnf = normalize(source)
                (group, _), = groups(cnf)
                types, edges = type_graph(cnf, group[0])
                n = len(types)
                packing, number = disjoint_triangles(n, edges, r)
                assert n == 3*r and connected(n, edges) and packing and number == r
                cut_edges = sum(not connected(n, edges - {e}) for e in edges)
                assert cut_edges == r-1 and len(edges) == 4*r-1
                minimum, count, _, tested = min_transversal(n, edges, r)
                assert minimum == r and count == 3**r and oracle(source) == sat
                work = Counter()
                cert = discover(physical_normalize(source, work), work, repair=True)
                assert (cert is not None) == (r == 1)
                rows.append(dict(r=r, sat=sat, shuffle=shuffle, clauses=len(source), types=n,
                                 cut_edges=cut_edges, triangles=number, minimum=minimum,
                                 minimum_sets=count, tested=tested))
    return rows


SECTIONS = dict(matched=matched, census=census, scaling=scaling, remainder=remainder,
                historical=historical, graphs=graph_census, bridges=bridge_family)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--section', choices=SECTIONS)
    mode.add_argument('--verify-examples', action='store_true')
    args = parser.parse_args()
    if args.verify_examples:
        rows = json.loads(RESULT.read_bytes())['matched']
        assert len(rows) == 4 and {(r['sat'], r['shuffle']) for r in rows} == set(product((True, False), (None, 42913)))
        for row in rows:
            raw, _ = presentation(triangle_copy([] if row['sat'] else CUBE), row['shuffle'])
            verify_witness(row, raw, physical_normalize(raw, Counter()))
        print('Replayed both source models and both weak-kernel refutations.')
    else:
        out = SECTIONS[args.section]() if args.section else {
            'cpu_seconds_per_arm': CPU_BUDGET, **{name: fn() for name, fn in SECTIONS.items()}}
        print(json.dumps(out, indent=1, sort_keys=True))
