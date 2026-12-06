"""Measure the raw and extended structural routers on the same CNFs."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

from experiments.claude_probe_scaling import RESULT as SCALING, run_depth, source as scaling_source
from experiments.cnf_affine_boundary_panel import parity
from experiments.cnf_occurrence_elimination import elimination_route, physical_normalize
from experiments.cnf_residual_dag import components, holds
from experiments.cnf_selector_projection import binary_twins, lift_model, project_kernel, replay_step, selector_route
from experiments.measure_cnf_binary_block_join import presentation
from experiments.measure_cnf_binary_block_projection import CPU_BUDGET
from experiments.measure_cnf_horn_boundary_hull import oracle
from experiments.measure_cnf_occurrence_elimination import pivot_gains, prism_seed, protected_selectors
from experiments.measure_cnf_one_pin_bridge import timed
from experiments.verify_cnf_frontier_certificates import CERTIFICATES, REPORT

PREVIOUS = Path('experiments/results/cnf-occurrence-elimination/summary.json')


def compare(raw, truth):
    return {name: timed(raw, truth, solver)
            for name, solver in (('previous', elimination_route), ('union', selector_route))}


def equal_twins_then_previous(raw, work):
    """Isolate one equality batch before the previous elimination router."""
    cnf = physical_normalize(raw, work)
    target, step = binary_twins(cnf, work, dominance=False)
    assert replay_step(cnf, step, work) == target
    work['clauses_after_twin_merge'] = len(target)
    answer, model = elimination_route(target, work)
    return answer, lift_model(raw, model, [step], work) if answer else None


def one_copy():
    """Test the one-copy image directly and after merging each original presentation."""
    cube = list(product((1, -1), (2, -2), (3, -3)))
    rows = []
    for sat, seed in ((True, []), (False, cube)):
        one_copy_size = len(protected_selectors(seed, 1))
        for twins in (1, 5, 7):
            for shuffle in (None, 42, 7, 2026):
                raw, _ = presentation(protected_selectors(seed, twins), shuffle)
                assert oracle(raw) == sat
                if twins == 1:
                    arms = compare(raw, sat)
                else:
                    run = timed(raw, sat, equal_twins_then_previous)
                    assert run['work']['clauses_after_twin_merge'] == one_copy_size
                    arms = {'merge_then_previous': run}
                assert all(arm['answer'] == sat for arm in arms.values())
                rows.append(dict(sat=sat, twins=twins, shuffle=shuffle, clauses=len(raw), arms=arms))
    return rows


def archive():
    base_bytes = PREVIOUS.read_bytes()
    base = json.loads(base_bytes)['archive']
    data = REPORT.read_bytes()
    cert = json.loads(CERTIFICATES.read_bytes())
    assert sha256(data).hexdigest() == base['archive_sha256'] == cert['archive_sha256']
    cases = json.loads(data)['cases']
    truths = {r['case']: 'true_labels' in r for r in cert['sources']}
    rows = []
    for old in base['rows']:
        i = old['case']
        source = cases[i]['source']
        arms = compare(source, truths[i])
        before, after = arms['previous']['answer'], arms['union']['answer']
        assert before == old['arms']['union']['answer'] and (before is None or before == after)
        row = dict(case=i, sat=truths[i], **arms)
        if before is None and after is True:
            _, model = selector_route(source, Counter())
            assert holds(source, model)
            row['true_labels'] = sorted(v for v, value in model.items() if value)
        rows.append(row)
    assert len(rows) == len(truths) == 87 and {r['case'] for r in rows} == truths.keys()
    return dict(archive_sha256=base['archive_sha256'], previous_sha256=sha256(base_bytes).hexdigest(), rows=rows)


def damaged_copy(seed, twins=6, repetitions=7, *, anchor=False, width=3):
    """Distinguish center twins by removing different positive connector links."""
    raw = protected_selectors(seed, twins, repetitions, width=width)
    positive = defaultdict(list)
    for c in raw:
        if len(c) == 2 and c[1] > 0:
            s, twin = c
            positive[twin].append(s)
    missing = set()
    for twin, selectors in positive.items():
        offset = (twin - 1) % twins
        if offset or not anchor:
            assert len(selectors) >= twins
            missing.add((selectors[-(offset + 1)], twin))
    return [c for c in raw if tuple(c) not in missing]


def panel():
    cube = list(product((1, -1), (2, -2), (3, -3)))
    rows = []
    for sat in (True, False):
        for kind, seed, raw in (
            ('protected5', [] if sat else cube, protected_selectors([] if sat else cube, 5)),
            ('protected7', [] if sat else cube, protected_selectors([] if sat else cube, 7)),
            ('prism3', prism_seed(3, sat), protected_selectors(prism_seed(3, sat))),
            ('anchor', [] if sat else cube, damaged_copy([] if sat else cube, anchor=True)),
            ('damaged', [] if sat else cube, damaged_copy([] if sat else cube))):
            for variant in (None, 42):
                source, _ = presentation(raw, variant)
                assert oracle(source) == sat and len(components(source, Counter())) == 1
                cnf = physical_normalize(source, Counter())
                kernel, steps = project_kernel(cnf, Counter())
                arms = compare(source, sat)
                assert arms['previous']['answer'] is None
                if kind in ('anchor', 'damaged'):
                    arms['equality_only'] = timed(source, sat, selector_route, dominance=False)
                    assert arms['equality_only']['answer'] is None
                if kind == 'damaged':
                    assert not steps and kernel == cnf and arms['union']['answer'] is None
                else:
                    assert arms['union']['answer'] == sat
                rows.append(dict(kind=kind, sat=sat, presentation=variant, seed_clauses=len(seed),
                                 variables=len({abs(l) for c in source for l in c}), clauses=len(cnf),
                                 kernel_clauses=len(kernel), **arms))
    return rows


def wrap(seed, fanout, *, odd=True):
    """Wrap a nonempty seed; repeat a port to represent clauses shorter than three."""
    names = sorted({abs(l) for c in seed for l in c})
    centers = {v: tuple(range(i*fanout + 1, (i+1)*fanout + 1)) for i, v in enumerate(names)}
    last = len(names) * fanout
    raw = []
    for c in seed:
        ports = list(c) + [c[0]] * max(0, 3-len(c))
        selectors = tuple(range(last + 1, last + len(ports) + 1))
        last += len(ports)
        raw.extend(parity(selectors, 1) if odd else [selectors])
        for s, lit in zip(selectors, ports):
            raw.extend((-s, t if lit > 0 else -t) for t in centers[abs(lit)])
    return raw


def scaling():
    rows = []
    for kind, size in [('depth', k) for k in (1, 2, 3)] + [('width', k) for k in (3, 6, 12, 24)]:
        for sat in (True, False):
            if kind == 'depth':
                seed = prism_seed(3, sat)
                raw = seed
                for _ in range(size):
                    raw = wrap(raw, 2)
            else:
                # The units force every literal of the wide clause except its last;
                # the final unit chooses the verdict. The wide table is one clause.
                seed = [tuple(range(1, size+1)), *((-v,) for v in range(1, size)),
                        (size if sat else -size,)]
                raw = wrap(seed, 3, odd=False)
            source, _ = presentation(raw, 917)
            result = timed(source, sat, selector_route)
            assert result['answer'] == sat and result['within_budget'] and oracle(source) == sat
            rows.append(dict(kind=kind, size=size, sat=sat, clauses=len(source),
                             variables=len({abs(l) for c in source for l in c}), union=result))
    return rows


def census():
    cube = list(product((1, -1), (2, -2), (3, -3)))
    counts = Counter()
    for mask in range(256):
        seed = [c for i, c in enumerate(cube) if mask & (1 << i)]
        sat = mask != 255
        raw = protected_selectors(seed)
        for variant in (None, 42):
            source, _ = presentation(raw, variant)
            result = timed(source, sat, selector_route)
            assert result['within_budget'] and result['answer'] == sat
            counts['sat' if sat else 'unsat'] += 1
            counts['lifted_entries'] += result['work']['lift_entries']
    return counts


def obstruction():
    rows = []
    cube = list(product((1, -1), (2, -2), (3, -3)))
    for twins, sat in product((6, 8), (True, False)):
        source, _ = presentation(damaged_copy([] if sat else cube, twins, twins+1), 917)
        cnf = physical_normalize(source, Counter())
        assert oracle(cnf) == sat
        kernel, steps = project_kernel(cnf, Counter())
        assert kernel == cnf and not steps
        # Independently generate all resolvents and remove every subsumed clause.
        gains = pivot_gains(cnf)
        incidence = Counter(l for c in cnf for l in c)
        selectors = {abs(l) for c in cnf if len(c) == 3 for l in c}
        expected = Counter()
        for v in {abs(l) for l in incidence}:
            a, b = incidence[v], incidence[-v]
            gain = a+b-8 if v in selectors else a*b-a-b
            expected[gain] += 1
        assert gains == expected and min(gains) == twins-5
        rows.append(dict(twins=twins, sat=sat, clauses=len(cnf), pivot_growth=gains))
    return rows


def probing():
    """Probe the complete protected image at k=d+2, and route the same raw clauses."""
    rows = []
    for width in (3, 4):
        seed = list(product(*[(i, -i) for i in range(1, width+1)]))
        raw, _ = presentation(protected_selectors(seed, width=width), 917)
        assert not oracle(raw)
        depth = width - 2
        trial = run_depth(raw, depth, 3_000_000)
        assert trial['outcome'] == 'fixed_point'
        direct = timed(raw, False, selector_route)
        assert direct['answer'] is False and direct['within_budget']
        rows.append(dict(width=width, depth=depth, variables=len({abs(l) for c in raw for l in c}),
                         clauses=len(raw), probing=trial, union=direct))
    return rows


def interfaces():
    """Compare independent pair terms with their exact boundary-only CNF."""
    rows = []
    for width in (3, 4, 5, 8, 12):
        pairs = [(2*i+1, 2*i+2) for i in range(width)]
        clauses = list(product(*pairs))
        # One distinct maximal false assignment per choice of zero in each pair.
        assert len(set(clauses)) == len(clauses) == 2**width
        checked = 0
        if width <= 5:
            for bits in product((False, True), repeat=2*width):
                model = dict(enumerate(bits, 1))
                terms = any(model[a] and model[b] for a, b in pairs)
                assert holds(clauses, model) == terms
                checked += 1
        rows.append(dict(width=width, factor_literals=2*width, boundary_clauses=len(clauses),
                         boundary_literals=width*len(clauses), assignments_checked=checked))
    return rows


def random_controls():
    archive = json.loads(SCALING.read_bytes())
    # Last round's two UNSAT holdouts and the first two SAT draws of their size.
    labels = {r['draw']: r['sat'] for r in archive['rows'] if r['n'] == 100}
    draws = [i for i in sorted(labels) if labels[i]][:2] + [38, 109]
    rows = []
    for draw in draws:
        raw = scaling_source(100, draw)
        sat = labels[draw]
        assert oracle(raw) == sat
        rows.append(dict(draw=draw, sat=sat, **compare(raw, sat)))
    return rows


def example_source(sat):
    seed = [] if sat else list(product((1, -1), (2, -2), (3, -3)))
    raw, _ = presentation(damaged_copy(seed, anchor=True), 42)
    return raw


def verify_example(raw, item):
    cnf = physical_normalize(raw, Counter())
    digest = sha256(json.dumps(cnf, separators=(',', ':')).encode()).hexdigest()
    if digest != item['source_sha256']:
        raise ValueError('Different source clauses')
    for kind, data in item['steps']:
        recipe = dict(data) if kind in ('twins', 'columns') else data
        cnf = replay_step(cnf, (kind, recipe), Counter())
    if cnf != tuple(tuple(c) for c in item['kernel']):
        raise ValueError('Different replayed kernel')
    if item['sat']:
        true = set(item['true_labels'])
        names = {abs(l) for c in raw for l in c}
        if not true <= names or not holds(raw, {v: v in true for v in names}):
            raise ValueError('Invalid original-label witness')
    else:
        names = sorted({abs(l) for c in cnf for l in c})
        if len(names) != 3 or any(holds(cnf, dict(zip(names, values)))
                                  for values in product((False, True), repeat=3)):
            raise ValueError('Kernel is not a refuted three-variable example')


def examples():
    rows = []
    for sat in (True, False):
        raw = example_source(sat)
        cnf = physical_normalize(raw, Counter())
        kernel, steps = project_kernel(cnf, Counter())
        stored = [(kind, data if kind == 'selectors' else sorted(data.items())) for kind, data in steps]
        digest = sha256(json.dumps(cnf, separators=(',', ':')).encode()).hexdigest()
        row = dict(sat=sat, source_sha256=digest, steps=stored, kernel=kernel)
        if sat:
            assert not kernel
            model = lift_model(raw, {}, steps, Counter())
            row['true_labels'] = sorted(v for v, value in model.items() if value)
        verify_example(raw, row)
        rows.append(row)
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    sections = dict(archive=archive, panel=panel, scaling=scaling, census=census, interfaces=interfaces,
                    obstruction=obstruction, probing=probing, examples=examples,
                    random_controls=random_controls, one_copy=one_copy)
    parser.add_argument('--section', choices=sections)
    parser.add_argument('--verify-examples', action='store_true', help='Check the two saved certificates without search')
    args = parser.parse_args()
    if args.verify_examples:
        saved = json.loads(Path('experiments/results/cnf-selector-projection/summary.json').read_bytes())
        assert [r['sat'] for r in saved['examples']] == [True, False]
        for row in saved['examples']:
            verify_example(example_source(row['sat']), row)
        print('Replayed both signed containment examples, checked the full model and refuted the eight kernel rows.')
        raise SystemExit(0)
    output = sections[args.section]() if args.section else {
        'cpu_seconds_per_arm': CPU_BUDGET, **{k: run() for k, run in sections.items()}}
    print(json.dumps(output, indent=1, sort_keys=True))
