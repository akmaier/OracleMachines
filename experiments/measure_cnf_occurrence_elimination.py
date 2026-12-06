"""Measure checked occurrence elimination against raw routing and greedy resolution."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path

from experiments.cnf_affine_boundary_panel import parity
from experiments.cnf_occurrence_elimination import (
    check_batch, elimination_route, greedy_route, occurrence_kernel, physical_normalize)
from experiments.cnf_one_pin_bridge import one_pin_bridge
from experiments.cnf_residual_dag import components, holds
from experiments.cnf_variable_elimination import check_elimination
from experiments.measure_cnf_binary_block_join import presentation
from experiments.measure_cnf_horn_boundary_hull import oracle, occurrence_copy
from experiments.measure_cnf_binary_block_projection import CPU_BUDGET
from experiments.measure_cnf_one_pin_bridge import guarded_network, hard_copy, timed
from experiments.verify_cnf_frontier_certificates import CERTIFICATES, REPORT

PREVIOUS = Path('experiments/results/cnf-one-pin-bridge/summary.json')


def compare(raw, truth):
    results = {}
    for key, solver, options in (('raw', one_pin_bridge, {}), ('greedy', greedy_route, {}),
                                 ('batch', elimination_route, {'fallback': False}),
                                 ('union', elimination_route, {})):
        results[key] = timed(raw, truth, solver, **options)
    return results


def archive():
    base_bytes = PREVIOUS.read_bytes()
    base = json.loads(base_bytes)['archive']
    data = REPORT.read_bytes()
    cert = json.loads(CERTIFICATES.read_bytes())
    assert sha256(data).hexdigest() == base['archive_sha256'] == cert['archive_sha256']
    cases = json.loads(data)['cases']
    truth = {r['case']: 'true_labels' in r for r in cert['sources']}
    rows = []
    for old in base['records']:
        i = old['case']
        arms = compare(cases[i]['source'], truth[i])
        assert arms['raw']['answer'] == old['union']['answer']
        row = dict(case=i, sat=truth[i], arms=arms)
        if arms['raw']['answer'] is None and arms['union']['answer'] is True:
            source = cases[i]['source']
            answer, model = elimination_route(source, Counter())
            assert answer and holds(source, model)
            row['true_labels'] = sorted(v for v, value in model.items() if value)
        rows.append(row)
    assert len(rows) == len(truth) == 87 and {row['case'] for row in rows} == truth.keys()
    return dict(archive_sha256=base['archive_sha256'], previous_sha256=sha256(base_bytes).hexdigest(), rows=rows)


def protected_selectors(seed, twins=5, repetitions=3, *, width=3):
    """Odd parity chooses a nonempty subset of eligible literals in each seed clause."""
    if width < 3 or any(len(c) != width or len({abs(l) for l in c}) != width for c in seed):
        raise ValueError('Each seed clause needs the specified width and distinct variables')
    names = {abs(l) for c in seed for l in c}
    first = max(names, default=0) + 1
    locks = [tuple(range(first + width*i, first + width*(i+1))) for i in range(2)]
    names.update(range(first, first + 2*width))
    h, p = first + 2*width, first + 2*width + 1
    guards = tuple(range(p+1, p+width-2))
    connectors = []
    for v in sorted(names):
        c = (h, p, v, *guards)
        connectors.extend((c, tuple(-l for l in c)))
    clauses = [*seed, *locks, *locks, *(connectors * repetitions)]
    center_names = names | {h, p, *guards}
    centers = {v: tuple(range(1 + j*twins, 1 + (j+1)*twins))
               for j, v in enumerate(sorted(center_names))}
    last = len(centers)*twins
    raw = []
    for c in clauses:
        selectors = tuple(range(last + 1, last + width + 1))
        last += width
        raw.extend(parity(selectors, 1))
        for s, lit in zip(selectors, c):
            raw.extend((-s, t if lit > 0 else -t) for t in centers[abs(lit)])
    return raw


def subdivide(raw, depth):
    """Represent each binary (a OR b) by a path of depth implications from -a to b."""
    last = max(abs(l) for c in raw for l in c)
    result = []
    for c in raw:
        if len(c) != 2:
            result.append(c)
            continue
        a, b = c
        path = [-a, *range(last + 1, last + depth), b]
        last += depth - 1
        result.extend((-u, v) for u, v in zip(path, path[1:]))
    return result


def audit_batch(cnf, steps):
    """Check that the extensional result equals ordinary single-variable resolution."""
    work = Counter()
    for choices in steps:
        target = check_batch(cnf, choices, work)
        for v in sorted(choices):
            # Other pure choices may already have removed every occurrence.
            if any(v in c or -v in c for c in cnf):
                cnf = check_elimination(cnf, {'variable': v}, work, pair_limit=len(cnf))
        assert physical_normalize(cnf, work) == target
        cnf = target
    return work


def old_census():
    cube = list(product((1, -1), (2, -2), (3, -3)))
    counts = {arm: Counter() for arm in ('raw', 'greedy', 'batch', 'union')}
    examples = []
    for mask in range(256):
        seed = [c for i, c in enumerate(cube) if mask & (1 << i)]
        truth = mask != 255
        raw = hard_copy(seed, 2)
        assert oracle(raw) == truth
        arms = compare(raw, truth)
        assert arms['raw']['answer'] is None
        for arm, result in arms.items():
            status = {True: 'sat', False: 'unsat', None: 'open'}[result['answer']]
            counts[arm][status] += 1
            counts[arm]['over_budget'] += int(not result['within_budget'])
        cnf = physical_normalize(raw, Counter())
        kernel, steps = occurrence_kernel(cnf, Counter())
        audit_batch(cnf, steps)
        if mask in (0, 255):
            examples.append(dict(mask=mask, kernel=kernel, arms=arms))
    return dict(counts=counts, examples=examples)


def prism_seed(side, sat):
    """Vertex parities on a connected cubic prism; their XOR must be zero."""
    cycles = [[i + 1 + layer * side for i in range(side)] for layer in (0, 1)]
    seed = []
    for layer, edges in enumerate(cycles):
        for i in range(side):
            seed.extend(parity((edges[i-1], edges[i], 2*side+i+1),
                               int(not sat and layer == 0 and i == 0)))
    return seed


def panels():
    rows = []
    for truth in (True, False):
        for side, depth in ((3, 1), (3, 2), (3, 4), (5, 2), (12, 8)):
            seed = prism_seed(side, truth)
            direct, _ = one_pin_bridge(seed, Counter())
            assert direct == truth
            for name in (None, 42):
                raw, mapping = presentation(subdivide(occurrence_copy(seed, one_way=True), depth), name)
                work = Counter()
                kernel, steps = occurrence_kernel(physical_normalize(raw, work), work)
                expected = [[mapping[abs(l)] if l > 0 else -mapping[-l] for l in c] for c in seed]
                assert kernel == physical_normalize(expected, Counter()) and len(steps) == depth
                assert oracle(raw) == truth
                result = timed(raw, truth, elimination_route, fallback=False)
                assert result['answer'] == truth and result['within_budget']
                rows.append(dict(kind='path', side=side, depth=depth, sat=truth, presentation=name,
                                 clauses=len(raw), batch=result))
        for kind, raw in (('wrapped_prism', hard_copy(prism_seed(3, truth), 2)),
                          ('guarded', guarded_network(1, 3, truth, one_way=True))):
            for name in (None, 42):
                source, _ = presentation(raw, name)
                assert oracle(source) == truth
                arms = compare(source, truth)
                rows.append(dict(kind=kind, sat=truth, presentation=name, clauses=len(raw), arms=arms))
    return rows


def pivot_gains(cnf):
    """Count clauses after exact DP and full subsumption on the normalized control."""
    clauses = set(map(frozenset, cnf))
    positions = defaultdict(set)
    for c in clauses:
        for literal in c:
            positions[literal].add(c)
    gains = Counter()
    for v in sorted({abs(l) for l in positions}):
        rest = clauses - positions[v] - positions[-v]
        for a in positions[v]:
            for b in positions[-v]:
                result = (a - {v}) | (b - {-v})
                if all(-l not in result for l in result):
                    rest.add(result)
        kept = sum(not any(frozenset(part) in rest
                           for width in range(len(c)) for part in combinations(c, width))
                   for c in rest)
        gains[kept - len(clauses)] += 1
    return gains


def protected_panel():
    cube = list(product((1, -1), (2, -2), (3, -3)))
    rows = []
    for truth, twins, name in product((False, True), (5, 7), (None, 42)):
        raw, _ = presentation(protected_selectors([] if truth else cube, twins), name)
        cnf = physical_normalize(raw, Counter())
        assert len(components(cnf, Counter())) == 1 and oracle(raw) == truth
        kernel, steps = occurrence_kernel(cnf, Counter())
        assert not steps and cnf == kernel
        gains = pivot_gains(cnf)
        signed_counts = Counter(l for c in cnf for l in c)
        selectors = {abs(l) for c in cnf if len(c) == 3 for l in c}
        expected = Counter()
        for v in {abs(l) for l in signed_counts}:
            positive, negative = signed_counts[v], signed_counts[-v]
            gain = twins - 4 if v in selectors else positive * negative - positive - negative
            expected[gain] += 1
        assert gains == expected and min(gains) == twins - 4
        arms = compare(raw, truth)
        assert all(result['answer'] is None for result in arms.values())
        assert arms['raw']['work']['tested_pivots'] == sum(gains.values())
        rows.append(dict(sat=truth, twins=twins, presentation=name, clauses=len(cnf),
                         first_pivot_growth=gains, arms=arms))
    return rows


if __name__ == '__main__':
    sections = dict(archive=archive, old_census=old_census, panels=panels, protected=protected_panel)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--section', choices=sections)
    args = parser.parse_args()
    output = sections[args.section]() if args.section else {
        'cpu_seconds_per_arm': CPU_BUDGET, **{name: run() for name, run in sections.items()}}
    print(json.dumps(output, indent=1, sort_keys=True))
