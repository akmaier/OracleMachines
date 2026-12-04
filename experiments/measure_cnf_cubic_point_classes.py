"""Recover signed point classes from shuffled cubic masks and test their counting boundary."""
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
from itertools import combinations
from math import comb, prod
from pathlib import Path
from random import Random
from time import perf_counter
import json

from .cnf_cubic_block_counts import count_products as current_counter
from .cnf_cubic_pair_signs import pair_incidence, pair_sign_plan
from .cnf_cubic_point_classes import point_class_plan
from .measure_cnf_cubic_block_counts import profile
from .measure_cnf_cubic_grid_holes import inspect_incidence, physical_reference
from .measure_cnf_cubic_pair_signs import CAP, enumerate_points, pair_fixture, physical_classes


# Preserve the published portfolio before matched-pair routing.
count_products = partial(current_counter, matched_pairs=False, cross_components=False)


def independent_partition(k, edges):
    """Test every individual transposition directly against the planted signs."""
    def sign(a, b):
        return (min(a, b), max(a, b)) in edges

    groups = []
    remaining = set(range(k))
    while remaining:
        a = min(remaining)
        group = {b for b in remaining if all(sign(a, c) == sign(b, c) for c in range(k) if c not in (a, b))}
        groups.append(tuple(sorted(group)))
        remaining -= group
    return groups


def paired_reference(h):
    """Sum the physical parity projector over four types of matched pairs, all point phases zero."""
    k = 2*h
    edges = comb(h, 2) + h
    total_pairs = comb(k, 2)
    total = visits = 0
    for both in range(h+1):
        for left in range(h-both+1):
            for right in range(h-both-left+1):
                visits += 1
                a, b = both+left, both+right
                picked = a+b
                n_two = comb(a, 2) + both
                n_one = a*(h-a) + left + right
                negatives = (edges-n_one-n_two, n_one, n_two)
                counts = (comb(k-picked, 2), picked*(k-picked), comb(picked, 2))
                term = comb(h, both)*comb(h-both, left)*comb(h-both-left, right)
                term *= (-1)**((total_pairs-k+1)*picked)
                for hits, (copies, neg) in enumerate(zip(counts, negatives)):
                    active = picked-hits
                    if copies:
                        power = 3**(k-2-active)
                        sign = (-1)**((k-2+active) % 2)
                        term *= ((power+sign)//2)**(copies-neg) * ((power-sign)//2)**neg
                total += term
    disjoint, remainder = divmod(total, 1 << k)
    assert remainder == 0 and visits == comb(h+3, 3)
    cells = total_pairs*(k-2)
    return ((1 << (3*cells-1-k-total_pairs)) - (disjoint << (cells-1)))//2, visits


def digest(answer):
    return sha256(answer.to_bytes((answer.bit_length()+7)//8, "big")).hexdigest()


def panel_edges(k, pattern, flips):
    half = k//2
    edges = set(combinations(range(half), 2))
    if pattern == "two cliques":
        edges.update(combinations(range(half, k), 2))
    elif pattern == "three groups":
        a, b = k//3, 2*k//3
        edges = {(u, v) for u, v in combinations(range(k), 2)
                 if v < a or b <= u or u < a <= v < b or a <= u < b <= v}
    elif pattern in ("path", "cycle"):
        edges = {(a, a+1) for a in range(k-1)}
        if pattern == "cycle":
            edges.add((0, k-1))
    elif pattern == "internal flip":
        edges.remove((0, 1))
    elif pattern == "cross flips":
        edges.update((a, half+a) for a in range(flips))
    elif pattern != "clique":
        raise ValueError(pattern)
    return edges


def measure(k, pattern, point_phase=0, flips=0, seed=5119, transpose=False, invert=False, timed=False,
            permutation_seed=None):
    half = k//2
    edges = panel_edges(k, pattern, flips)
    if permutation_seed is not None:
        permutation = Random(permutation_seed).sample(range(k), k)
        edges = {tuple(sorted((permutation[u], permutation[v]))) for u, v in edges}
        point_phase = sum(((point_phase >> v) & 1) << permutation[v] for v in range(k))
    start = perf_counter()
    groups = independent_partition(k, edges)
    checked_partition = perf_counter()
    # The direct physical and Gray references use the planted order, withheld from the counter.
    f = pair_fixture(k, edges, invert, point_phase, 0, seed, transpose)
    m = len(f.original_masks)
    timings = dict(reference_partition=dict(seconds=checked_partition-start),
                   encode_fixture=dict(seconds=perf_counter()-checked_partition))

    def run(label, action):
        if timed:
            value, timings[label] = profile(action)
            return value
        start = perf_counter()
        value = action()
        timings[label] = dict(seconds=perf_counter()-start)
        return value

    if pattern == "cross flips" and flips == half and k == 2*half and point_phase == 0 and not invert:
        expected, paired_profiles = run("physical_paired", lambda: paired_reference(half))
    else:
        expected = run("physical_classes", lambda: physical_classes(k, f.pair_phase, point_phase, 0, groups))
        paired_profiles = None
    if k <= 12:
        literal = run("physical_subsets", lambda: physical_reference(
            m, k, f.reference_cells, f.reference_targets, f.reference_side, None))
        assert literal == expected

    chart, names = run("recover_and_check_chart", lambda: inspect_incidence(
        f.blocks, f.cells, f.absent, f.axis_phases, with_names=True))
    points, phase, pairs, signs = run("recover_pair_incidence", lambda: pair_incidence(*chart))
    common = 0 if chart[2] >> 1 else (1-2*(chart[2] & 1)) << sum(chart[:2])
    plan = run("recognize_and_price_classes", lambda: point_class_plan(points, phase, pairs, signs, common))
    labels = names[0] if chart[0] < chart[1] else names[1]
    recovered = {tuple(sorted(v for i, v in enumerate(labels) if group & (1 << i))) for group in plan.groups}
    assert recovered == set(groups)
    old = run("previous_dispatch", lambda: count_products(f.width, f.blocks, max_states=CAP, point_classes=False))
    result = run("current_dispatch", lambda: count_products(f.width, f.blocks, max_states=CAP))
    for answer in (old, result):
        assert answer.count == (expected if answer.states_needed <= CAP else None)
    assert result.states_needed <= old.states_needed
    if plan.profiles <= 5000:
        assert ((1 << f.width) - run("class_count_in_chart", plan.bias))//2 == expected
    gray, _, price = enumerate_points(k, f.original_masks, point_phase, f.pair_phase, 0, CAP)
    assert gray == (expected if price <= CAP else None)
    gray_terms = None
    if k <= 16:
        gray, gray_terms, price = run("gray_count_in_chart", lambda: enumerate_points(
            k, f.original_masks, point_phase, f.pair_phase, 0))
        assert gray == expected
    exception = pair_sign_plan(*chart)
    return dict(points=k, pattern=pattern, cross_flips=flips, point_phase=point_phase, seed=seed,
                transposed=transpose, inverted=invert, permutation_seed=permutation_seed, blocks=len(f.blocks), physical_bits=f.width,
                groups=sorted(map(len, groups)), signed_supports=sorted(map(len, plan.supports)),
                possible_profiles=prod(len(g)+1 for g in groups), profiles=plan.profiles, class_steps=plan.states,
                quotient_terms=len(plan.interiors)+len(plan.crossings), coefficient_slots=sum(map(len, plan.supports)),
                gray_labels=1 << k, gray_terms=gray_terms, gray_steps=price, gray_price_exact=k <= 16,
                exception_steps=exception.states if exception else None, paired_profiles=paired_profiles,
                previous_route=old.route, previous_steps=old.states_needed, route=result.route,
                steps=result.states_needed, visited=result.states_visited, bits=expected.bit_length(),
                expected_hex=hex(expected), sha256=digest(expected), timings=timings)


def chart_only(k, mixed):
    pairs = list(combinations(range(k), 2))
    masks = [(1 << a) | (1 << b) for a, b in pairs]
    signs = sum(1 << j for j, (_, b) in enumerate(pairs) if b < k//2)
    phase = (1 << k)//3 if mixed else 0
    start = perf_counter()
    plan = point_class_plan(k, phase, masks, signs, 0)
    compiled = perf_counter()
    width = 3*len(pairs)*(k-2)-len(pairs)-k-1
    answer = ((1 << width)-plan.bias())//2
    counted = perf_counter()
    assert answer == physical_classes(k, signs, phase, 0, [range(k//2), range(k//2, k)])
    return dict(points=k, mixed=mixed, profiles=plan.profiles, steps=plan.states,
                bits=answer.bit_length(), sha256=digest(answer),
                seconds=dict(recognition=compiled-start, count=counted-compiled, verify=perf_counter()-counted))


def quotient_census():
    """All 64 signs on the cells of a three-part chart, with the planted order removed."""
    groups = [(0, 3, 5), (1, 4, 8, 10), (2, 6, 7, 9)]
    k = sum(map(len, groups))
    owner = {v: i for i, g in enumerate(groups) for v in g}
    cells = [(u, v) for u in range(3) for v in range(u, 3)]
    pairs = list(combinations(range(k), 2))
    Random(1159).shuffle(pairs)
    masks = [(1 << a) | (1 << b) for a, b in pairs]
    rows = []
    for pattern in range(1 << len(cells)):
        edges = {(a, b) for a, b in pairs
                 if pattern & (1 << cells.index(tuple(sorted((owner[a], owner[b])))))}
        signs = sum(1 << j for j, pair in enumerate(pairs) if pair in edges)
        phase = (1 << k)//3
        plan = point_class_plan(k, phase, masks, signs, 0)
        expected_groups = independent_partition(k, edges)
        assert set(plan.groups) == {sum(1 << v for v in g) for g in expected_groups}
        standard_signs = sum(1 << j for j, p in enumerate(combinations(range(k), 2)) if p in edges)
        expected = physical_classes(k, standard_signs, phase, 0, groups)
        width = 3*len(masks)*(k-2)-len(masks)-k-1
        assert ((1 << width)-plan.bias())//2 == expected
        rows.append(dict(signs=pattern, classes=len(plan.groups), profiles=plan.profiles, steps=plan.states,
                         sha256=digest(expected)))
    return rows


def replay_archive(rows):
    results = []
    for row in rows:
        k = row["points"]
        edges = {pair for j, pair in enumerate(combinations(range(k), 2)) if row["pair_phase"] & (1 << j)}
        f = pair_fixture(k, edges, False, row["point_phase"], row["common"], row["encoding_seed"],
                         transpose=row["transposed"], mutate=row["pattern"] == "duplicate pair neighborhoods")
        result = count_products(f.width, f.blocks, max_states=CAP)
        assert f.width == row["physical_width"] and len(f.blocks) == row["blocks"]
        assert result.states_needed <= row["states"]
        assert result.count == (row["expected"] if result.states_needed <= CAP else None)
        results.append(dict(points=k, pattern=row["pattern"], previous_steps=row["states"],
                            route=result.route, steps=result.states_needed, visited=result.states_visited))
    return results


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    prior = json.loads((Path(__file__).parent / "results/cnf-cubic-pair-signs/build.json").read_text())
    archive = {r["points"]: r for r in prior["cases"] if r["pattern"] == "clique exceptions"}
    cases = []
    for k in (8, 12, 16, 20):
        phase = (1 << k)//3
        row = measure(k, "clique", phase, timed=k == 12)
        if k in archive:
            old = archive[k]
            assert old["states"] == row["previous_steps"] and digest(old["expected"]) == row["sha256"]
            assert row["visited"] and old["visited"] == 0
        cases.append(row)
        cases.append(measure(k, "clique"))
    for k in (24, 25):
        cases.append(measure(k, "clique"))
    for name in ("two cliques", "three groups", "internal flip"):
        for k in (8, 12, 16):
            cases.append(measure(k, name, (1 << k)//3))
    for k in (8, 12, 16):
        for flips in (1, 2, k//2):
            cases.append(measure(k, "cross flips", flips=flips, timed=(k, flips) == (12, 6)))
    for k in (6, 8, 12):
        cases.append(measure(k, "path", (1 << k)//3))
    twins = measure(6, "two cliques")
    cycle = measure(6, "cycle")
    assert twins["sha256"] != cycle["sha256"] and twins["groups"] == [3, 3] and cycle["groups"] == [1]*6
    cases.extend((twins, cycle))
    reencodings = [measure(10, "two cliques", 277, seed=seed, transpose=t, invert=sign,
                           permutation_seed=51 if seed == 71 else None)
                   for sign in (False, True) for seed in (71, 5119) for t in (False, True)]
    for sign in (False, True):
        panel = [r for r in reencodings if r["inverted"] == sign]
        assert len({(r["sha256"], r["steps"]) for r in panel}) == 1
    charts = [chart_only(k, mixed) for k, mixed in
              ((24, False), (25, False), (26, True), (28, True), (46, True), (48, True), (52, True))]
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(dict(cap=CAP, cases=cases, reencodings=reencodings,
                                          three_class_charts=quotient_census(), supplied_charts=charts,
                                          archived=replay_archive(prior["cases"])),
                                      indent=2) + "\n")


if __name__ == "__main__":
    main()
