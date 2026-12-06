"""Measure checked conflict-center routing on damaged selector encodings and controls."""
import argparse
from collections import Counter, defaultdict
from functools import partial
from hashlib import sha256
from itertools import combinations, product
import gzip
import json
from pathlib import Path

from experiments.cnf_conflict_centers import discover_centers
from experiments.claude_probe_scaling import run_depth, source as scaling_source
from experiments.claude_signed_twins import clause_expr, zvars
from experiments.cnf_selector_projection import lift_model, physical_normalize, project_kernel, replay_step, selector_route
from experiments.measure_cnf_selector_projection import (
    CERTIFICATES, CPU_BUDGET, REPORT, damaged_copy, oracle, presentation, prism_seed, timed, verify_example, wrap)
from experiments.measure_cnf_occurrence_elimination import pivot_gains
from experiments.cnf_residual_dag import components, holds

PREVIOUS = Path('experiments/results/cnf-selector-projection/summary.json')
RESULT = Path('experiments/results/cnf-conflict-centers')
CUBE = list(product((1, -1), (2, -2), (3, -3)))
extended = partial(selector_route, conflicts=True)


def missing_pair_copy(seed, twins=10, *, width=3):
    """Split two full connector ports across disjoint halves in each group."""
    if twins % 2:
        raise ValueError('This control needs two equal halves')
    raw = damaged_copy(seed, twins, twins+1, width=width)
    targets = defaultdict(list)
    for c in raw:
        if len(c) == 2:
            neg_selector, t = c
            targets[-neg_selector].append(t)
    full = defaultdict(list)
    for s, ts in targets.items():
        if len(ts) == twins:
            group = (abs(ts[0])-1) // twins
            full[group, ts[0] > 0].append(s)
    groups = sorted({g for g, _ in full})
    positive = {max(full[g, True]) for g in groups}
    negative = {max(full[g, False]) for g in groups}
    out = []
    for c in raw:
        if len(c) == 2:
            s, t = -c[0], c[1]
            first_half = (abs(t)-1) % twins < twins//2
            if (s in positive and first_half) or (s in negative and not first_half):
                continue
        out.append(c)
    return out


def matched():
    rows = []
    for sat, seed in ((True, []), (False, CUBE)):
        for shuffle in (None, 42):
            source, _ = presentation(damaged_copy(seed), shuffle)
            assert oracle(source) == sat
            old = timed(source, sat, selector_route)
            new = timed(source, sat, extended)
            assert old['answer'] is None and new['answer'] == sat
            rows.append(dict(sat=sat, shuffle=shuffle, clauses=len(source), previous=old, union=new))
    return rows


def obstruction():
    rows = []
    for sat, seed in ((True, []), (False, CUBE)):
        source, _ = presentation(missing_pair_copy(seed), 42817)
        assert oracle(source) == sat and len(components(source, Counter())) == 1
        cnf = physical_normalize(source, Counter())
        kernel, steps = project_kernel(cnf, Counter(), conflicts=True)
        assert not steps and kernel == cnf
        # Both routes dispatch to exactly the same terminal on this unchanged kernel.
        trial = timed(source, sat, extended)
        assert trial['answer'] is None
        rows.append(dict(sat=sat, clauses=len(source), variables=len({abs(l) for c in source for l in c}),
                         union=trial))
    return rows


def archive():
    previous = json.loads(PREVIOUS.read_bytes())['archive']
    data = REPORT.read_bytes()
    cert = json.loads(CERTIFICATES.read_bytes())
    assert sha256(data).hexdigest() == previous['archive_sha256'] == cert['archive_sha256']
    truths = {r['case']: 'true_labels' in r for r in cert['sources']}
    cases = json.loads(data)['cases']
    rows = []
    for old in previous['rows']:
        case = old['case']
        sat = truths[case]
        trial = timed(cases[case]['source'], sat, extended)
        assert old['union']['answer'] is None or old['union']['answer'] == trial['answer']
        rows.append(dict(case=case, sat=sat, previous=old['union']['answer'], union=trial))
    assert {r['case'] for r in rows} == truths.keys() and len(rows) == 87
    return dict(archive_sha256=previous['archive_sha256'], previous_sha256=sha256(PREVIOUS.read_bytes()).hexdigest(),
                rows=rows)


def random_controls():
    rows = []
    for old in json.loads(PREVIOUS.read_bytes())['random_controls']:
        raw = scaling_source(100, old['draw'])
        sat = oracle(raw)
        assert sat == old['sat']
        trial = timed(raw, sat, extended)
        rows.append(dict(draw=old['draw'], sat=sat, previous=old['union']['answer'], union=trial))
    return rows


def census():
    counts = Counter()
    for mask in range(256):
        seed = [c for i, c in enumerate(CUBE) if mask & (1 << i)]
        sat = mask != 255
        raw = damaged_copy(seed)
        for shuffle in (None, 90221):
            source, _ = presentation(raw, shuffle)
            trial = timed(source, sat, extended)
            assert trial['within_budget'] and trial['answer'] == sat
            counts['SAT' if sat else 'UNSAT'] += 1
            counts['conflict_groups'] += trial['work']['center_projected_components']
    return counts


def damaged_layer(seed, *, repeatable=False):
    """Each of three inner bits misses a different port, independent of its sign."""
    m = 3
    if repeatable:
        # Duplicate a clause with a unique signed occurrence before encoding.
        # After losing one port, each inner bit still occurs at both polarities.
        counts = Counter(l for c in seed for l in c)
        assert all(counts[-l] for l in counts)
        seed = [copy for c in seed for copy in ([c, c] if any(counts[l] == 1 for l in c) else [c])]
    raw = wrap(seed, m)
    ports = defaultdict(list)
    for c in raw:
        if len(c) == 2:
            ports[abs(c[1])].append(c)
    assert min(map(len, ports.values())) >= m
    missing = {cs[(v-1) % m] for v, cs in ports.items()}
    return [c for c in raw if len(c) != 2 or c not in missing]


def scaling():
    rows = []
    for axis, values in (('depth', (1, 2, 3)), ('repeatable_depth', (3,)),
                         ('width', (3, 4, 5)), ('prism_side', (3, 7, 18))):
        for size in values:
            for sat in (True, False):
                if axis == 'width':
                    cube = list(product(*[(i, -i) for i in range(1, size+1)]))
                    source = damaged_copy(cube[1:] if sat else cube, width=size)
                elif axis in ('depth', 'repeatable_depth'):
                    source = prism_seed(3, sat)
                    for _ in range(size):
                        source = damaged_layer(source, repeatable=axis == 'repeatable_depth')
                else:
                    source = damaged_copy(prism_seed(size, sat))
                source, _ = presentation(source, 7026)
                trial = timed(source, sat, extended)
                assert trial['answer'] == sat and trial['work']['center_projected_components']
                if axis in ('depth', 'repeatable_depth'):
                    assert trial['work']['centers_applications'] == size
                # Truth follows from the construction and the seed; also check with Z3 on the raw CNF.
                assert oracle(source) == sat
                rows.append(dict(axis=axis, size=size, sat=sat, clauses=len(source),
                                 variables=len({abs(l) for c in source for l in c}), union=trial))
    return rows


def graphs():
    ports = tuple(range(1, 6))
    pairs = list(combinations(ports, 2))
    # Enumerate every direct one-bit representation independently of the recognizer.
    representable = {sum(1 << i for i, (a, b) in enumerate(pairs) if sides[a-1]*sides[b-1] == -1)
                     for sides in product((-1, 0, 1), repeat=5)}
    accepted = assignments = 0
    for mask in range(1 << len(pairs)):
        edges = [e for i, e in enumerate(pairs) if mask & (1 << i)]
        raw = [(*ports, 6), *((-p, x) for p in ports for x in (7, 8))]
        for x, (a, b) in enumerate(edges, 9):
            raw.extend(((-a, x), (-b, -x)))
        cnf = physical_normalize(raw, Counter())
        projection = discover_centers(cnf, Counter())
        assert (projection is not None) == (mask in representable)
        if projection is None:
            continue
        accepted += 1
        child, step = projection
        assert replay_step(cnf, step, Counter()) == child
        rep = min(step[1][0][0])
        for bits in product((False, True), repeat=5):
            boundary = dict(zip(ports, bits)) | {6: True}
            feasible = all(not (boundary[a] and boundary[b]) for a, b in edges)
            models = [boundary | {rep: value} for value in (False, True) if holds(child, boundary | {rep: value})]
            assert bool(models) == feasible
            for model in models:
                lifted = lift_model(raw, model, [step], Counter())
                assert holds(raw, lifted) and all(lifted[v] == val for v, val in boundary.items())
            assignments += 1
    return dict(graphs=1 << len(pairs), accepted=accepted, checked_boundary_assignments=assignments)


def lower_bound():
    rows = []
    for k in (2, 4, 8, 16, 32):
        left, right = range(1, k+1), range(k+1, 2*k+1)
        raw = [(*left, *right, 2*k+1)]
        needs = {}
        for i, (p, q) in enumerate(zip(left, right)):
            needs[p] = {2*k+2+i}
            needs[q] = {-v for v in range(2*k+2, 2*k+3+i)}
        raw.extend((-s, t) for s, terms in needs.items() for t in terms)
        # All singleton rows extend. The k diagonal conflicts are pairwise
        # incompatible in any biclique because the lower triangle is missing.
        for i, p in enumerate(left):
            for j, q in enumerate(right):
                assert bool(needs[p] & {-t for t in needs[q]}) == (i <= j)
        assert discover_centers(physical_normalize(raw, Counter()), Counter()) is None
        rows.append(dict(k=k, ports=2*k, links=sum(map(len, needs.values())),
                         conflict_edges=k*(k+1)//2, minimum_direct_centers=k))
    return rows


def probing():
    rows = []
    for width in (3, 4):
        seed = list(product(*[(i, -i) for i in range(1, width+1)]))
        raw, _ = presentation(damaged_copy(seed, width=width), 7026)
        depth = width-2
        probe = run_depth(raw, depth, 6_000_000)
        trial = timed(raw, False, extended)
        assert probe['outcome'] == 'fixed_point' and trial['answer'] is False
        rows.append(dict(width=width, depth=depth, clauses=len(raw), probing=probe, union=trial))
    return rows


def pivot_control():
    results = []
    for sat, seed in ((True, []), (False, CUBE)):
        cnf = physical_normalize(missing_pair_copy(seed), Counter())
        counts = pivot_gains(cnf)
        assert min(counts) == 1 and sum(counts.values()) == len({abs(l) for c in cnf for l in c})
        results.append(dict(sat=sat, first_pivot_gains=counts))
    return results


def missing_pair_witness():
    import z3

    raw = missing_pair_copy([])
    first_group = set(range(1, 11))
    needs = defaultdict(set)
    for c in raw:
        if len(c) == 2 and abs(c[1]) in first_group:
            needs[-c[0]].add(c[1])
    p, = [s for s, terms in needs.items() if len(terms) == 5 and min(terms) > 0]
    q, = [s for s, terms in needs.items() if len(terms) == 5 and max(terms) < 0]
    assert not needs[p] & {-t for t in needs[q]}
    symbols = zvars(raw, {})
    solver = z3.Solver()
    solver.add([clause_expr(symbols, c) for c in raw])
    solver.add(symbols[p], symbols[q])
    assert solver.check() == z3.sat
    # Keep one reproducible source witness even if preceding runs changed Z3's state.
    model = {}
    for v in sorted(symbols):
        trial = solver.check(z3.Not(symbols[v]))
        assert trial in (z3.sat, z3.unsat)
        model[v] = trial == z3.unsat
        solver.add(symbols[v] == model[v])
    assert holds(raw, model) and model[p] and model[q]
    # A uniform center would have both implications even after deleting the private bits.
    center = max(model)+1
    assert not any(holds([(-p, center), (-q, -center)], model | {center: b}) for b in (True, False))
    return dict(positive_port=p, negative_port=q, positive_demands=sorted(needs[p]), negative_demands=sorted(needs[q]),
                source_true_labels=sorted(v for v, val in model.items() if val))


def check_missing_pair_witness(row):
    raw = missing_pair_copy([])
    p, q = row['positive_port'], row['negative_port']
    true = set(row['source_true_labels'])
    model = {abs(l): abs(l) in true for c in raw for l in c}
    if not true <= model.keys() or not (model[p] and model[q] and holds(raw, model)):
        raise ValueError('Invalid source model for the missing pair')
    demands = {s: {c[1] for c in raw if len(c) == 2 and c[0] == -s} for s in (p, q)}
    if (demands[p] != set(row['positive_demands']) or demands[q] != set(row['negative_demands'])
            or not demands[p] or not demands[q] or min(demands[p]) <= 0 or max(demands[q]) >= 0
            or demands[p] & {-t for t in demands[q]}):
        raise ValueError('Invalid opposing demands')


def example(sat):
    return presentation(damaged_copy([] if sat else CUBE), 42817)[0]


def make_examples():
    rows = []
    for sat in (True, False):
        raw = example(sat)
        cnf = physical_normalize(raw, Counter())
        kernel, steps = project_kernel(cnf, Counter(), conflicts=True)
        stored = [(kind, sorted(data.items()) if kind in ('twins', 'columns') else data) for kind, data in steps]
        digest = sha256(json.dumps(cnf, separators=(',', ':')).encode()).hexdigest()
        row = dict(sat=sat, source_sha256=digest, steps=stored, kernel=kernel)
        if sat:
            assert not kernel
            model = lift_model(raw, {}, steps, Counter())
            row['true_labels'] = sorted(v for v, b in model.items() if b)
        verify_example(raw, row)
        rows.append(row)
    return rows


SECTIONS = dict(matched=matched, obstruction=obstruction, archive=archive, census=census, scaling=scaling,
                graphs=graphs, lower_bound=lower_bound, pivot_control=pivot_control, random_controls=random_controls,
                missing_pair_witness=missing_pair_witness, probing=probing)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--section', choices=SECTIONS)
    modes.add_argument('--save-examples', action='store_true')
    modes.add_argument('--verify-examples', action='store_true')
    args = parser.parse_args()
    examples_path = RESULT / 'examples.json.gz'
    if args.save_examples:
        RESULT.mkdir(parents=True, exist_ok=True)
        examples_path.write_bytes(gzip.compress(json.dumps(make_examples(), separators=(',', ':')).encode(), mtime=0))
        raise SystemExit(0)
    if args.verify_examples:
        examples = json.loads(gzip.decompress(examples_path.read_bytes()))
        assert [r['sat'] for r in examples] == [True, False]
        for row in examples:
            verify_example(example(row['sat']), row)
        check_missing_pair_witness(json.loads((RESULT / 'summary.json').read_bytes())['missing_pair_witness'])
        print('Replayed both projections, the SAT model, the eight UNSAT kernel rows and the missing-pair witness.')
        raise SystemExit(0)
    output = SECTIONS[args.section]() if args.section else {
        'cpu_seconds_per_arm': CPU_BUDGET, **{k: run() for k, run in SECTIONS.items()}}
    print(json.dumps(output, indent=1, sort_keys=True))
