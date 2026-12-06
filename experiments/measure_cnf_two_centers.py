"""Measure checked two-center bounds on the preceding missing-conflict remainder."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import gzip
import json
from pathlib import Path

from experiments.cnf_residual_dag import holds
from experiments.cnf_two_center_router import discover, layer_route, physical_normalize, replay, two_rectangles
from experiments.measure_cnf_conflict_centers import (
    CERTIFICATES, CPU_BUDGET, CUBE, REPORT, damaged_copy, missing_pair_copy, oracle, presentation,
    prism_seed, scaling_source, timed, wrap)

PREVIOUS = Path('experiments/results/cnf-conflict-centers/summary.json')
RESULT = Path('experiments/results/cnf-two-centers')


def describe(raw, sat):
    work = Counter()
    cnf = physical_normalize(raw, work)
    cert = discover(cnf, work)
    layer = replay(cnf, cert, work) if cert else None
    trial = timed(raw, sat, layer_route)
    return dict(clauses=len(raw), variables=len({abs(l) for c in raw for l in c}), sat=sat,
                strong=len(layer.strong) if layer else None, weak=len(layer.weak) if layer else None,
                two_center_groups=work['two_center_groups'], union=trial)


def restricted_connector_copy(seed, twins, supports, *, width=3):
    """Replace the last fully linked connector pairs by the specified positive/negative supports."""
    count = len(supports)
    if not count:
        raise ValueError('Need at least one pair of connector supports')
    raw = damaged_copy(seed, twins, twins+count, width=width)
    links = defaultdict(list)
    for c in raw:
        if len(c) == 2:
            links[-c[0]].append(c[1])
    full = defaultdict(list)
    for s, targets in links.items():
        if len(targets) == twins:
            full[(abs(targets[0])-1)//twins, targets[0] > 0].append(s)
    retained = {}
    for (_, positive), ports in full.items():
        # The last fully linked ports are connector occurrences.
        assert len(ports) >= count
        for s, (pos, neg) in zip(sorted(ports)[-count:], supports):
            retained[s] = pos if positive else neg
    return [c for c in raw if len(c) != 2 or -c[0] not in retained
            or (abs(c[1])-1) % twins in retained[-c[0]]]


def matching_copy(seed, holes, twins=10, *, width=3):
    """Choose distinct half-size supports for positive ports and complements for their mates."""
    if not 1 <= holes < twins or twins % 2:
        raise ValueError('Need even multiplicity and fewer missing edges than copies')
    all_bits = set(range(twins))
    halves = [{j for j in all_bits if (j-i) % twins < twins//2} for i in range(holes)]
    return restricted_connector_copy(seed, twins, [(half, all_bits-half) for half in halves], width=width)


def repeat_layer(seed):
    """Damage just two ports in tautological padding per target, preserving every seed port."""
    names = sorted({abs(l) for c in seed for l in c})
    padded = [*seed, *(c for v in names for c in ((v, -v, v), (-v, v, -v)))]
    raw = wrap(padded, 2)
    start = len(names)*2 + sum(max(3, len(c)) for c in seed) + 1
    # In each pair of padding blocks, the first port of each block is exceptional.
    missing = {(start + 6*i, 2*i+1) for i in range(len(names))}
    missing.update((start + 6*i+3, -(2*i+2)) for i in range(len(names)))
    return [c for c in raw if len(c) != 2 or (-c[0], c[1]) not in missing]


def ambiguous(sat):
    # The first two blocks force one positive and one compatible negative exception.
    # An ordinary port of either sign then clashes; an isolated port still extends.
    rows = [(1, 2, 3), (4, 5, 6), (7, 8, 9)]
    needs = [(10,)]*3 + [(-11,)]*3 + [(10, 11), (-10, -11), (12,) if sat else (10, 11)]
    return rows + [(-p, t) for p, ts in enumerate(needs, 1) for t in ts]


def controls():
    rows = []
    for sat in (True, False):
        source = ambiguous(sat)
        work = Counter()
        cnf = physical_normalize(source, work)
        layer = replay(cnf, discover(cnf, work), work)
        assert not oracle(layer.strong) and oracle(layer.weak) and oracle(source) == sat
        row = describe(source, sat)
        assert row['union']['work']['previous_fallbacks'] == 1
        rows.append(dict(kind='inconclusive_bounds', **row))
        for holes in (1, 2, 3):
            raw, _ = presentation(matching_copy([] if sat else CUBE, holes), 42913)
            assert oracle(raw) == sat
            row = describe(raw, sat)
            if holes <= 2:
                assert row['two_center_groups'] and row['union']['answer'] == sat and row['union']['within_budget']
            else:
                assert row['strong'] is None and row['union']['answer'] is None
            rows.append(dict(kind='missing_matching', holes=holes, **row))
    return rows


def example(sat):
    return presentation(missing_pair_copy([] if sat else CUBE), 42817)[0]


def recover_saved_pair():
    """Keep the original selector assignment which disproved a one-bit replacement."""
    row = json.loads(PREVIOUS.read_bytes())['missing_pair_witness']
    raw = missing_pair_copy([])
    true = set(row['source_true_labels'])
    original = {abs(l): abs(l) in true for c in raw for l in c}
    assert holds(raw, original)
    work = Counter()
    cnf = physical_normalize(raw, work)
    layer = replay(cnf, discover(cnf, work), work)
    active = [s for s in layer.terms if original[abs(s)] == (s > 0)]
    bits = {}
    for s in active:
        for t in layer.terms[s]:
            assert bits.setdefault(abs(t), t > 0) == (t > 0)
    p, q = row['positive_port'], row['negative_port']
    assert p in active and q in active
    requirements = [layer.terms[p], layer.terms[q]]
    assert all(len(ts) == 1 for ts in requirements)
    assert abs(requirements[0][0]) != abs(requirements[1][0])
    return dict(ports=[p, q], center_requirements=requirements, enabled_ports=len(active),
                checked_original_clauses=len(raw), compatible_center_values=bits)


def matched():
    old = json.loads(PREVIOUS.read_bytes())['obstruction']
    rows = []
    for prev in old:
        sat = prev['sat']
        raw = example(sat)
        row = describe(raw, sat)
        assert len(raw) == prev['clauses'] and prev['union']['answer'] is None
        assert oracle(raw) == sat and row['union']['within_budget'] and row['union']['answer'] == sat
        rows.append(dict(previous_answer=None, previous_within_budget=prev['union']['within_budget'], **row))
    return rows


def census():
    counts = Counter()
    for mask in range(256):
        seed = [c for i, c in enumerate(CUBE) if mask & (1 << i)]
        sat = mask != 255
        raw = missing_pair_copy(seed)
        for shuffle in (None, 90221):
            source, _ = presentation(raw, shuffle)
            trial = timed(source, sat, layer_route)
            assert trial['answer'] == sat and trial['within_budget'] and trial['work']['two_center_groups']
            counts['SAT' if sat else 'UNSAT'] += 1
            counts['two_center_groups_checked'] += trial['work']['two_center_groups']
            counts['checked_port_pairs'] += trial['work']['checked_port_pairs']
    return counts


def graph_census():
    m, n = 3, 4
    rectangles = {sum(1 << (i*n+j) for i in range(m) for j in range(n)
                      if rows >> i & 1 and cols >> j & 1)
                  for rows in range(1 << m) for cols in range(1 << n)}
    representable = {r | s for r in rectangles for s in rectangles}
    counts = Counter()
    for mask in range(1 << (m*n)):
        g = {v: set() for v in range(m+n)}
        for i in range(m):
            for j in range(n):
                if mask >> (i*n+j) & 1:
                    g[i].add(m+j)
                    g[m+j].add(i)
        cover = two_rectangles(g)
        assert (cover is not None) == (mask in representable)
        if cover is not None:
            edges = {tuple(sorted((a, b))) for left, right in cover for a in left for b in right}
            assert edges == {(i, j) for i in g for j in g[i] if i < j}
        counts['declined' if cover is None else str(len(cover))] += 1
    return counts


def scaling():
    rows = []
    for sat in (True, False):
        raw = CUBE[1:] if sat else CUBE
        for depth in (1, 2, 3):
            raw = repeat_layer(raw)
            source, _ = presentation(raw, 731)
            row = describe(source, sat)
            assert row['union']['answer'] == sat and row['union']['within_budget']
            assert row['union']['work']['strong_layers'] == depth and oracle(source) == sat
            rows.append(dict(axis='depth', size=depth, **row))
        for width in (3, 4, 5):
            cube = list(product(*[(i, -i) for i in range(1, width+1)]))
            raw, _ = presentation(missing_pair_copy(cube[1:] if sat else cube, width=width), 731)
            row = describe(raw, sat)
            assert row['union']['answer'] == sat and row['union']['within_budget'] and oracle(raw) == sat
            rows.append(dict(axis='width', size=width, **row))
        for side in (3, 7, 18):
            raw, _ = presentation(missing_pair_copy(prism_seed(side, sat)), 731)
            row = describe(raw, sat)
            assert row['union']['answer'] == sat and row['union']['within_budget'] and oracle(raw) == sat
            rows.append(dict(axis='prism_side', size=side, **row))
    return rows


def historical():
    previous = json.loads(PREVIOUS.read_bytes())
    data = REPORT.read_bytes()
    cert = json.loads(CERTIFICATES.read_bytes())
    digest = sha256(data).hexdigest()
    assert digest == previous['archive']['archive_sha256'] == cert['archive_sha256']
    truths = {r['case']: 'true_labels' in r for r in cert['sources']}
    cases = json.loads(data)['cases']
    assert len(truths) == 87 and truths.keys() == {r['case'] for r in previous['archive']['rows']}
    panels = {}
    for key, old_rows in [('archive', previous['archive']['rows']), ('random', previous['random_controls'])]:
        rows = []
        for old in old_rows:
            if key == 'archive':
                ident = old['case']
                raw, sat = cases[ident]['source'], truths[ident]
            else:
                ident = old['draw']
                raw = scaling_source(100, ident)
                sat = oracle(raw)
            assert sat == old['sat']
            trial = timed(raw, sat, layer_route)
            assert trial['answer'] == old['union']['answer']
            rows.append(dict(id=ident, sat=sat, previous=old['union']['answer'], union=trial['answer'],
                             within_budget=trial['within_budget'], scan_literals=trial['work']['layer_scan_literals'],
                             decoded_layers=trial['work'].get('strong_layers', 0)))
        panels[key] = rows
    return dict(archive_sha256=digest, previous_sha256=sha256(PREVIOUS.read_bytes()).hexdigest(), **panels)


def verify_example(row):
    raw = example(row['sat'])
    work = Counter()
    cnf = physical_normalize(raw, work)
    assert row['source_sha256'] == sha256(json.dumps(cnf, separators=(',', ':')).encode()).hexdigest()
    layer = replay(cnf, row['certificate'], work)
    if row['sat']:
        true = set(row['true_labels'])
        model = {abs(l): abs(l) in true for c in raw for l in c}
        assert true <= model.keys() and holds(raw, model)
    else:
        vs = sorted({abs(l) for c in layer.weak for l in c})
        assert len(vs) <= 11
        assert all(not holds(layer.weak, dict(zip(vs, bits))) for bits in product((False, True), repeat=len(vs)))
    return len(layer.strong), len(layer.weak)


def save_examples():
    rows = []
    for sat in (True, False):
        raw = example(sat)
        work = Counter()
        cnf = physical_normalize(raw, work)
        row = dict(sat=sat, source_sha256=sha256(json.dumps(cnf, separators=(',', ':')).encode()).hexdigest(),
                   certificate=discover(cnf, work))
        answer, model = layer_route(raw, work)
        assert answer == sat
        if sat:
            row['true_labels'] = sorted(v for v, value in model.items() if value)
        verify_example(row)
        rows.append(row)
    RESULT.mkdir(exist_ok=True, parents=True)
    (RESULT/'examples.json.gz').write_bytes(gzip.compress(json.dumps(rows, separators=(',', ':')).encode(), mtime=0))


SECTIONS = dict(matched=matched, saved_pair=recover_saved_pair, graphs=graph_census, controls=controls,
                census=census, scaling=scaling, historical=historical)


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
        print('Replayed both original inputs and checked the SAT model and exhaustive UNSAT kernel.', list(map(verify_example, rows)))
    else:
        result = SECTIONS[args.section]() if args.section else {
            'cpu_seconds_per_arm': CPU_BUDGET, **{k: run() for k, run in SECTIONS.items()}}
        print(json.dumps(result, indent=1, sort_keys=True))
