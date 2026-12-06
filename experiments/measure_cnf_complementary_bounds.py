"""Verify complementary private assignments on original guarded CNFs and the earlier remainder."""
import argparse
from collections import Counter, defaultdict
from functools import partial
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path

from experiments.claude_growing_guarded_packing import HELD_OUT, growing_copy
from experiments.claude_selector_conflicts import normalize
from experiments.cnf_residual_dag import holds
from experiments.cnf_selector_projection import binary_twins, lift_model, replay_step
from experiments.cnf_two_center_router import discover, layer_route, physical_normalize, replay
from experiments.measure_cnf_one_bit_bounds import (
    CPU_BUDGET, CUBE, REPORT, oracle, presentation, prism_seed, repeated_layer, scaling_source, source_hash)
from experiments.measure_cnf_one_type_repair import (
    PREVIOUS as HISTORICAL_ROWS, RESULT as PRIOR, repaired, trial, two_flips)

RESULT = Path('experiments/results/cnf-complementary-bounds/summary.json')
PACKING = Path('experiments/results/cnf-growing-guarded-packing/summary.json')
route = partial(layer_route, templates=True)


def verify_example(row):
    raw, _ = presentation(two_flips([] if row['sat'] else CUBE), row['shuffle'])
    cnf = physical_normalize(raw, Counter())
    assert source_hash(cnf) == row['sha256']
    cert = discover(cnf, Counter(), templates=True)
    assert cert['excluded_ports'] == row['excluded_ports']
    assert cert['template_ports'] == row['template_ports']
    layer = replay(cnf, cert, Counter(), templates=True)
    assert source_hash(layer.weak) == row['weak_sha256']
    if row['sat']:
        names = {abs(l) for c in raw for l in c}
        labels = set(row['true_labels'])
        assert labels <= names and holds(raw, {v: v in labels for v in names})
    else:
        names = sorted({abs(l) for c in layer.weak for l in c})
        assert 1 << len(names) == row['weak_assignments_checked']
        assert all(not holds(layer.weak, dict(zip(names, assignment)))
                   for assignment in product((False, True), repeat=len(names)))


def matched():
    rows = []
    for old in json.loads(PRIOR.read_bytes())['remainder']:
        sat, shuffle = old['sat'], old['shuffle']
        raw, _ = presentation(two_flips([] if sat else CUBE), shuffle)
        cnf = physical_normalize(raw, Counter())
        assert old['sha256'] == source_hash(cnf) and old['union']['status'] == 'declined'
        before = trial(raw, sat, repaired, cutoff=True)
        after = trial(raw, sat, route, cutoff=True)
        assert before['answer'] is None and after['answer'] == sat and after['within_budget']
        cert = discover(cnf, Counter(), templates=True)
        layer = replay(cnf, cert, Counter(), templates=True)
        row = dict(sat=sat, shuffle=shuffle, clauses=len(raw), sha256=old['sha256'],
                   previous=before, union=after, template_ports=cert['template_ports'],
                   excluded_ports=cert['excluded_ports'], weak_sha256=source_hash(layer.weak),
                   weak_clauses=len(layer.weak), strong_clauses=len(layer.strong))
        if sat:
            _, model = route(raw, Counter())
            row['true_labels'] = sorted(v for v, value in model.items() if value)
        else:
            row['weak_assignments_checked'] = 1 << len({abs(l) for c in layer.weak for l in c})
        verify_example(row)
        rows.append(row)
    return rows


def packing():
    rows = []
    saved = json.loads(PACKING.read_bytes())
    for old in saved['guarded'] + saved['missing_positive']:
        sat, r, shuffle = old['verdict_sat'], old['r'], old['shuffle']
        name = old.get('seed', 'missing_positive')
        seed = [(-1, -2, -3)] if name == 'missing_positive' else ([] if sat else CUBE)
        raw, plan, _, _ = growing_copy(seed, r)
        raw, mapping = presentation(raw, shuffle)
        assert source_hash(normalize(raw)) == old['source_sha256']
        work = Counter()
        cnf = physical_normalize(raw, work)
        assert (discover(cnf, work, repair=True) is None) == (r > 1)
        cert = discover(cnf, Counter(), templates=True)
        assert set(cert['excluded_ports']) == {mapping[s] for s, _ in plan}
        after = trial(raw, sat, route, cutoff=True)
        assert after['answer'] == sat and after['within_budget'] and not after['work']['previous_fallbacks']
        rows.append(dict(seed=name, r=r, shuffle=shuffle, sat=sat, clauses=len(raw),
                         source_sha256=old['source_sha256'], excluded_ports=cert['excluded_ports'],
                         previous_repair_candidates=work['repair_candidates'], union=after))
    return rows


def census():
    counts = Counter()
    for mask in range(256):
        seed = [c for i, c in enumerate(CUBE) if mask & (1 << i)]
        sat = mask != 255
        base = two_flips(seed)
        for shuffle in (None, HELD_OUT):
            raw, _ = presentation(base, shuffle)
            work = Counter()
            assert discover(physical_normalize(raw, work), work, repair=True) is None
            result = trial(raw, sat, route, cutoff=True)
            assert result['answer'] == sat and result['within_budget']
            assert result['work']['template_types_excluded'] == 2 and not result['work']['previous_fallbacks']
            counts['SAT' if sat else 'UNSAT'] += 1
            counts['max_cpu_seconds'] = max(counts['max_cpu_seconds'], result['cpu_seconds'])
    return counts


def redundant_coordinate(seed, split=False):
    """Add a fresh coordinate whose cross conflicts already have old witnesses."""
    raw = two_flips(seed)
    types = defaultdict(set)
    for c in raw:
        if len(c) == 2 and abs(c[1]) <= 10:
            types[-c[0]].add(c[1])
    positives = [(s, ts) for s, ts in types.items() if len(ts) < 10 and min(ts) > 0]
    negatives = [(s, {-l for l in ts}) for s, ts in types.items() if len(ts) < 10 and max(ts) < 0]
    if split:
        # Both new conflicts exist, but no old bit witnesses both.
        a, c, b = next((a, c, b) for (a, p), (c, q) in combinations(positives, 2)
                       for b, n in negatives if p & n and q & n and not p & q & n)
        plus = [a, c]
    else:
        a, b = next((a, b) for a, p in positives for b, n in negatives if p & n)
        plus = [a]
    bit = max(abs(l) for c in raw for l in c) + 1
    return [*raw, *((-s, bit) for s in plus), (-b, -bit)]


def remainder(split=False):
    rows = []
    for sat in (True, False):
        base = redundant_coordinate([] if sat else CUBE, split)
        for shuffle in (None, HELD_OUT):
            raw, _ = presentation(base, shuffle)
            work = Counter()
            cnf = physical_normalize(raw, work)
            assert discover(cnf, work, templates=True) is None and work['template_no_full_demand'] == 1
            assert (binary_twins(cnf, Counter()) is None) == split
            assert oracle(raw) == sat
            # Run through the fallback, so a natural decline is distinguished from timeout.
            after = trial(raw, sat, route)
            assert after['status'] == 'declined'
            rows.append(dict(sat=sat, shuffle=shuffle, clauses=len(raw), sha256=source_hash(cnf), union=after))
    return rows


def dominance_first():
    """Isolate whether moving an existing exact substitution before template discovery suffices."""
    def compose(raw, work):
        cnf = physical_normalize(raw, work)
        reduction = binary_twins(cnf, work)
        if reduction is None:
            return None, None
        kernel, step = reduction
        assert replay_step(cnf, step, work) == kernel
        answer, model = route(kernel, work)
        if answer:
            model = lift_model(raw, model, [step], work)
        return answer, model

    rows = []
    for split, sat, shuffle in product((False, True), (True, False), (None, HELD_OUT)):
        base = redundant_coordinate([] if sat else CUBE, split)
        raw, _ = presentation(base, shuffle)
        result = trial(raw, sat, compose, cutoff=True)
        assert result['answer'] == (None if split else sat) and result['within_budget']
        rows.append(dict(links=3 if split else 2, sat=sat, shuffle=shuffle, diagnostic=result))
    return rows


def historical():
    prior_bytes = PRIOR.read_bytes()
    previous = json.loads(prior_bytes)['historical']
    old_bytes = HISTORICAL_ROWS.read_bytes()
    assert sha256(old_bytes).hexdigest() == previous['previous_sha256']
    old = json.loads(old_bytes)['historical']
    data = REPORT.read_bytes()
    assert sha256(data).hexdigest() == previous['archive_sha256'] == old['archive_sha256']
    cases = json.loads(data)['cases']
    stats = dict(archive_sha256=previous['archive_sha256'],
                 previous_results_sha256=sha256(prior_bytes).hexdigest(),
                 baseline_rows_sha256=previous['previous_sha256'])
    for panel in ('archive', 'random'):
        work = Counter()
        assert previous[panel]['roots_recognized'] == 0
        for row in old[panel]:
            i = row['id']
            raw = cases[i]['source'] if panel == 'archive' else scaling_source(100, i)
            assert discover(physical_normalize(raw, work), work, templates=True) is None
        stats[panel] = dict(cases=len(old[panel]), new_decisions=0, root_scan_work=work,
                           union_decided=sum(row['union'] is not None for row in old[panel]))
        if panel == 'random':
            stats[panel]['sources'] = [{k: row[k] for k in ('id', 'sat', 'union')} for row in old[panel]]
    return stats


def scaling():
    rows = []

    def record(raw, sat, axis, size, mixed):
        source, _ = presentation(raw, HELD_OUT)
        after = trial(source, sat, route, cutoff=True)
        work = after['work']
        assert after['answer'] == sat and after['within_budget'] and not work['previous_fallbacks']
        assert work['template_types_excluded'] >= mixed
        rows.append(dict(axis=axis, size=size, sat=sat, clauses=len(raw), union=after))
        return work

    for sat in (True, False):
        for side in (3, 7, 18):
            record(growing_copy(prism_seed(side, sat), 4)[0], sat, 'prism_side', side, 4)
        for width in (3, 4, 5):
            cube = list(product(*[(i, -i) for i in range(1, width+1)]))
            raw = growing_copy(cube[1:] if sat else cube, 4, width=width)[0]
            record(raw, sat, 'table_width', width, 4)
        raw = [(1,)] if sat else [(1,), (-1,)]
        for depth in (1, 2, 3):
            raw = repeated_layer(raw)
            top = max(abs(l) for c in raw for l in c)
            a, b = top + 16, top + 17
            # Five optional tables give four full types, with one repeated.
            for i, demands in enumerate(((a, b), (-a, -b), (a, -b), (-a, b), (a, b))):
                table = tuple(range(top + 3*i+1, top + 3*i+4))
                raw.append(tuple(-s for s in table))
                raw.extend((-s, t) for s in table for t in demands)
            work = record(raw, sat, 'depth', depth, 2*depth)
            assert work['bound_strong_layers'] == depth and work['template_groups'] == depth
    return rows


SECTIONS = dict(matched=matched, packing=packing, census=census, scaling=scaling,
                historical=historical, remainder=remainder, distributed_edges=partial(remainder, split=True),
                dominance_first=dominance_first)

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
            verify_example(row)
        print('Replayed both original SAT models and both exhaustive weak-kernel refutations.')
    else:
        out = SECTIONS[args.section]() if args.section else {
            'cpu_seconds_per_arm': CPU_BUDGET, **{name: run() for name, run in SECTIONS.items()}}
        print(json.dumps(out, indent=1, sort_keys=True))
