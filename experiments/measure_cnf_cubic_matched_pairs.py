"""Measure hidden signed matchings, phase orbits and equal-input controls."""
from argparse import ArgumentParser
from collections import Counter
from functools import partial
from itertools import combinations
from math import comb, prod
from pathlib import Path
from random import Random
from time import perf_counter
import json

from .cnf_cubic_block_counts import count_products as current_counter
from .cnf_cubic_matched_pairs import matched_pair_plan
from .cnf_cubic_pair_signs import pair_incidence
from .cnf_cubic_point_classes import signed_neighbors
from .measure_cnf_cubic_block_counts import profile
from .measure_cnf_cubic_grid_holes import binomial_signs, inspect_incidence, physical_reference
from .measure_cnf_cubic_pair_signs import CAP, enumerate_points, pair_fixture
from .measure_cnf_cubic_point_classes import digest, paired_reference, panel_edges


# Freeze this archive at the portfolio that introduced matching recovery.
count_products = partial(current_counter, cross_components=False)


def physical_product(k, picked, negatives, one, two, weight):
    counts = (comb(k-picked, 2), picked*(k-picked), comb(picked, 2))
    for hits, (copies, neg) in enumerate(zip(counts, (negatives-one-two, one, two))):
        if copies:
            active = picked-hits
            power = 3**(k-2-active)
            sign = (-1)**((k-2+active) % 2)
            weight *= ((power+sign)//2)**(copies-neg) * ((power-sign)//2)**neg
    return weight


def physical_answer(k, total):
    pairs = comb(k, 2)
    cells = pairs*(k-2)
    disjoint, rem = divmod(total, 1 << k)
    assert rem == 0
    # The panels contain both pair signs, so the common-one physical channel vanishes.
    return ((1 << (3*cells-1-k-pairs)) - (disjoint << (cells-1)))//2


def physical_matching(left, right, matched, phase, invert):
    """Independent coefficient DP in the planted physical projector. The matching is supplied."""
    k = left+right
    pairs = comb(k, 2)
    phase ^= ((1 << k)-1) if (pairs-k+1) % 2 else 0
    hist = {(0, 0, 0): 1}
    updates = peak = 0
    for v in range(matched):
        s = 1-2*((phase >> v) & 1)
        t = 1-2*((phase >> (left+v)) & 1)
        following = Counter()
        for (a, b, both), w in hist.items():
            following[a, b, both] += w
            following[a+1, b, both] += s*w
            following[a, b+1, both] += t*w
            following[a+1, b+1, both+1] += s*t*w
        updates += 4*len(hist)
        peak = max(peak, len(hist)+len(following))
        hist = {p: w for p, w in following.items() if w}
    unmatched = [range(matched, left), range(left+matched, k)]
    free_l, free_r = [binomial_signs(len(g), sum((phase >> v) & 1 for v in g)) for g in unmatched]
    e = comb(left, 2)+matched
    total = visits = 0
    for (a, b, both), w in hist.items():
        for u, wu in enumerate(free_l):
            for v, wv in enumerate(free_r):
                if not wu or not wv:
                    continue
                chosen = a+b+u+v
                selected_left = a+u
                two = comb(selected_left, 2)+both
                one = selected_left*(left-selected_left)+a+b-2*both
                if invert:
                    total += physical_product(k, chosen, pairs-e, chosen*(k-chosen)-one,
                                              comb(chosen, 2)-two, w*wu*wv)
                else:
                    total += physical_product(k, chosen, e, one, two, w*wu*wv)
                visits += 1
    return physical_answer(k, total), dict(updates=updates, peak_histogram_entries=peak, evaluations=visits)


def make_edges(left, right, matched, control):
    edges = set(combinations(range(left), 2)) | {(i, left+i) for i in range(matched)}
    if control == "extra cross":
        edges.add((0, left+1))
    elif control == "wrong interior":
        edges.add((left, left+1))
    elif control == "long cycle":
        edges.update((i, left+(i+1) % right) for i in range(left))
    elif control == "squares":
        edges.update((i, left+(i ^ 1)) for i in range(left))
    elif control:
        raise ValueError(control)
    return edges


def physical_cross_walk(left, right, edges, phase, *, invert=False):
    """Independent physical sum on cross paths and cycles, given the two shores."""
    k = left+right
    inside = set(combinations(range(left), 2))
    assert inside <= edges
    cross = edges-inside
    adjacent = [set() for _ in range(k)]
    for a, b in cross:
        assert a < left <= b
        adjacent[a].add(b)
        adjacent[b].add(a)
    assert all(len(ns) <= 2 for ns in adjacent)
    remaining = set(range(k))
    phase ^= ((1 << k)-1) if (comb(k, 2)-k+1) % 2 else 0
    histogram = {(0, 0, 0, 0): 1}
    lengths = []
    transitions = peak = boundary = 0
    for start in sorted(remaining, key=lambda a: (len(adjacent[a]), a)):
        if start not in remaining:
            continue
        order = [start]
        remaining.remove(start)
        while following := adjacent[order[-1]] & remaining:
            v = min(following)
            remaining.remove(v)
            order.append(v)
        cycle = len(order) > 2 and start in adjacent[order[-1]]
        lengths.append(len(order))
        boundary = max(boundary, 2 if cycle else int(len(order) > 1))
        live = {(*stats, 0, 0): w for stats, w in histogram.items()}
        for index, v in enumerate(order):
            next_table = Counter()
            sign = 1-2*((phase >> v) & 1)
            for (a, b, degree, both, first, last), w in live.items():
                for select in (0, 1):
                    head = select if cycle and index == 0 else first
                    neighbors_selected = last + (head if cycle and index == len(order)-1 else 0)
                    key = (a+select*(v < left), b+select*(v >= left), degree+select*len(adjacent[v]),
                           both+select*neighbors_selected, head, select)
                    next_table[key] += w*(sign if select else 1)
            transitions += 2*len(live)
            peak = max(peak, len(live)+len(next_table))
            live = {q: w for q, w in next_table.items() if w}
        histogram = Counter()
        for (a, b, degree, both, _, _), w in live.items():
            histogram[a, b, degree, both] += w

    total = 0
    for (a, b, degree, both), w in histogram.items():
        one = a*(left-a) + degree-2*both
        two = comb(a, 2) + both
        chosen = a+b
        edge_count = len(edges)
        if invert:
            edge_count = comb(k,2)-edge_count
            one = chosen*(k-chosen)-one
            two = comb(chosen,2)-two
        total += physical_product(k, chosen, edge_count, one, two, w)
    return physical_answer(k, total), dict(component_lengths=lengths, boundary_bits=boundary,
                                          transitions=transitions, peak_entries=peak, evaluations=len(histogram))


def cross_controls(rows):
    results = []
    for r in rows:
        if r["control"] == "wrong interior":
            continue
        l, n, m = r["left"], r["right"], r["matched"]
        edges = make_edges(l, n, m, r["control"])
        count, stats = physical_cross_walk(l, n, edges, r["phase"])
        assert count == int(r["expected_hex"], 16)
        results.append(dict(left=l, right=n, control=r["control"], sha256=digest(count), **stats))
    return results


def resources(plan):
    return dict(steps=plan.states, profiles=plan.profiles, background=plan.background,
                outer_clique=plan.outer_clique, layers=len(plan.layers),
                slices=sum(len(layer.slices) for layer in plan.layers),
                batched_layers=sum(bool(layer.columns) for layer in plan.layers),
                binomial_entries=plan.coefficients, retained_binomial_entries=plan.retained_coefficients,
                peak_batch_entries=max((sum(map(len, layer.columns)) for layer in plan.layers), default=0),
                free_profiles=max(1, len(plan.free)))


def raw_case(left, right, matched, phase, control=None, seed=5119, rename=None, transpose=False, invert=False,
             timed=False):
    k = left+right
    edges = make_edges(left, right, matched, control)
    perm = list(range(k)) if rename is None else Random(rename).sample(range(k), k)
    permuted = {tuple(sorted((perm[a], perm[b]))) for a, b in edges}
    point_phase = sum(((phase >> i) & 1) << p for i, p in enumerate(perm))
    timings = {}

    def run(label, action):
        if timed:
            value, timings[label] = profile(action)
        else:
            start = perf_counter()
            value = action()
            timings[label] = dict(seconds=perf_counter()-start)
        return value

    f = run("encode", lambda: pair_fixture(k, permuted, invert, point_phase, 0, seed, transpose))
    m = comb(k, 2)
    expected = dp = None
    if not control:
        expected, dp = run("physical_matching", lambda: physical_matching(left, right, matched, phase, invert))
        if left == right == matched and phase == 0 and not invert:
            assert expected == paired_reference(left)[0]
    if k <= 12 or control:
        direct = run("physical_subsets", lambda: physical_reference(
            m, k, f.reference_cells, f.reference_targets, f.reference_side, None))
        assert expected is None or expected == direct
        expected = direct

    chart, names = run("recover_and_check_chart", lambda: inspect_incidence(
        f.blocks, f.cells, f.absent, f.axis_phases, with_names=True))
    points, phase_chart, masks, signs = pair_incidence(*chart)
    rows = signed_neighbors(points, masks, signs)
    plan = run("recover_and_price_matching", lambda: matched_pair_plan(rows, phase_chart, 0))
    assert (plan is None) == bool(control)
    if plan is not None:
        labels = names[0] if chart[0] == k else names[1]
        assert {labels[v] for v in range(k) if plan.clique & (1 << v)} == set(perm[:left])
        assert {(labels[a], labels[b]) for a, b in plan.pairs} == {(perm[i], perm[left+i]) for i in range(matched)}
        assert plan.background == (-1 if invert else 1)
        assert ((1 << f.width)-run("matching_count_in_chart", plan.bias))//2 == expected
    old = run("previous_dispatch", lambda: count_products(f.width, f.blocks, matched_pairs=False, max_states=CAP))
    fit = run("current_dispatch", lambda: count_products(f.width, f.blocks, max_states=CAP))
    assert fit.states_needed <= old.states_needed
    for result in (old, fit):
        assert result.count == (expected if result.states_needed <= CAP else None)

    gray, _, price = enumerate_points(k, f.original_masks, point_phase, f.pair_phase, 0, CAP)
    assert gray == (expected if price <= CAP else None)
    if k <= 16:
        gray, _, price = run("gray_chart", lambda: enumerate_points(k, f.original_masks, point_phase, f.pair_phase, 0))
        assert gray == expected
    return dict(left=left, right=right, matched=matched, phase=phase, control=control, seed=seed, rename=rename,
                transposed=transpose, inverted=invert, blocks=len(f.blocks), physical_bits=f.width,
                plan=resources(plan) if plan else None, previous_route=old.route, previous_steps=old.states_needed,
                route=fit.route, steps=fit.states_needed, visited=fit.states_visited,
                gray_steps=price, gray_exact=k <= 16, supplied_physical_dp=dp, expected_hex=hex(expected),
                sha256=digest(expected), timings=timings)


def orbit_phase(h, types):
    flags = [t for t, n in enumerate(types) for _ in range(n)]
    return sum(((t & 1) << v) | ((t >> 1) << (h+v)) for v, t in enumerate(flags))


def physical_spectrum(h, edges=None):
    """Walsh transform of literal physical subset weights over every point phase at once."""
    k = 2*h
    if edges is None:
        edges = make_edges(h, h, h, None)
    pairs = list(combinations(range(k), 2))
    rows = [((1 << a) | (1 << b), tuple((3**(k-2-j) + (-1)**(int((a, b) in edges)+k-2+j))//2
                                         for j in range(k-1))) for a, b in pairs]
    spectrum = []
    for mask in range(1 << k):
        n = mask.bit_count()
        spectrum.append(prod(values[n-(mask & ends).bit_count()] for ends, values in rows))
    for v in range(k):
        offset = 1 << v
        for base in range(0, len(spectrum), 2*offset):
            for index in range(base, base+offset):
                a, b = spectrum[index], spectrum[index+offset]
                spectrum[index], spectrum[index+offset] = a+b, a-b
    return spectrum


def census(h):
    k = 2*h
    edges = make_edges(h, h, h, None)
    neighbors = [0]*k
    for a, b in edges:
        neighbors[a] |= 1 << b
        neighbors[b] |= 1 << a
    width = 3*comb(k, 2)*(k-2)-comb(k, 2)-k-1
    results, answers = [], {}
    for a in range(h+1):
        for b in range(h-a+1):
            for c in range(h-a-b+1):
                types = (a, b, c, h-a-b-c)
                phase = orbit_phase(h, types)
                plan = matched_pair_plan(neighbors, phase, 0)
                count = ((1 << width)-plan.bias())//2
                assert physical_matching(h, h, h, phase, False)[0] == count
                ways = comb(h, a)*comb(h-a, b)*comb(h-a-b, c)
                answers[types] = count
                results.append(dict(types=types, labeled=ways, profiles=plan.profiles, steps=plan.states,
                                    sha256=digest(count)))
    assert sum(r["labeled"] for r in results) == 1 << k
    if h == 8:
        spectrum = physical_spectrum(h)
        shift = ((1 << k)-1) if (comb(k, 2)-k+1) % 2 else 0
        for phase in range(1 << k):
            types = [0]*4
            for v in range(h):
                types[((phase >> v) & 1) | (2*((phase >> (h+v)) & 1))] += 1
            assert physical_answer(k, spectrum[phase ^ shift]) == answers[tuple(types)]
    return dict(matched=h, labeled=1 << k, admitted=sum(r["labeled"] for r in results if r["steps"] <= CAP),
                types=len(results), admitted_types=sum(r["steps"] <= CAP for r in results),
                literal_phases=(1 << k) if h == 8 else 0, cases=results)


def replay():
    prior = json.loads((Path(__file__).parent / "results/cnf-cubic-point-classes/build.json").read_text())
    out = []
    for r in prior["cases"]:
        k = r["points"]
        edges = panel_edges(k, r["pattern"], r["cross_flips"])
        f = pair_fixture(k, edges, r["inverted"], r["point_phase"], 0, r["seed"], r["transposed"])
        fit = count_products(f.width, f.blocks, max_states=CAP)
        assert fit.states_needed <= r["steps"]
        assert fit.count == (int(r["expected_hex"], 16) if fit.states_needed <= CAP else None)
        out.append(dict(points=k, pattern=r["pattern"], cross_flips=r["cross_flips"], previous=r["steps"],
                        price=fit.states_needed, visited=fit.states_visited, route=fit.route))
    return out


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cases = []
    for h in (4, 6, 8, 9):
        for phase in (0, (1 << (2*h))//3):
            cases.append(raw_case(h, h, h, phase, timed=h == 6 and phase == 0))
    for h, types in ((8, (1, 4, 2, 1)), (8, (2, 2, 2, 2)), (9, (0, 0, 2, 7)),
                     (10, (0, 0, 5, 5)), (12, (3, 3, 3, 3))):
        cases.append(raw_case(h, h, h, orbit_phase(h, types)))
    for left, right, m in ((4, 4, 1), (6, 6, 2), (8, 8, 2), (5, 7, 5), (7, 5, 5), (7, 8, 4)):
        for phase in (0, (1 << (left+right))//3):
            cases.append(raw_case(left, right, m, phase))
    controls = [raw_case(h, h, h, 0, control) for h in (4, 6, 8)
                for control in ("extra cross", "wrong interior", "long cycle", "squares")]
    for h in (4, 6, 8):
        same_degrees = [r for r in controls if r["left"] == h and r["control"] in ("long cycle", "squares")]
        assert same_degrees[0]["expected_hex"] != same_degrees[1]["expected_hex"]
    recoded = [raw_case(5, 7, 4, 1459, seed=seed, rename=perm, transpose=t, invert=sign)
               for seed, perm in ((5119, None), (43, 919)) for t in (False, True) for sign in (False, True)]
    for sign in (False, True):
        panel = [r for r in recoded if r["inverted"] == sign]
        assert len({(r["steps"], r["sha256"]) for r in panel}) == 1
    report = dict(cap=CAP, cases=cases, controls=controls, cross_walk=cross_controls(controls), reencodings=recoded,
                  phase_census=[census(h) for h in (4, 6, 8, 9, 10, 12)], archived=replay())
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
