"""Reproduce the complete-pair sign experiment from shuffled physical affine masks."""
from argparse import ArgumentParser
from collections import Counter
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from itertools import combinations, product
from math import comb, prod
from pathlib import Path
from random import Random
from time import perf_counter
import json

from .cnf_cubic_block_counts import count_products as current_counter
from .cnf_cubic_pair_signs import pair_incidence, pair_sign_plan
from .measure_cnf_cubic_block_counts import profile
from .measure_cnf_cubic_grid_holes import binomial_signs, inspect_incidence, physical_reference
from .measure_cnf_cubic_response_planes import encode


CAP = 4096
# Preserve the published baseline before point-class routing.
count_products = partial(current_counter, point_classes=False, matched_pairs=False, cross_components=False)


def physical_classes(k, pair_phase, point_phase, common, groups):
    """Project the planted physical column parities, grouped by certified point classes."""
    pairs = list(combinations(range(k), 2))
    m = len(pairs)
    assert sorted(v for group in groups for v in group) == list(range(k))
    owner = {v: i for i, group in enumerate(groups) for v in group}
    parity = {}
    for j, (a, b) in enumerate(pairs):
        key = tuple(sorted((owner[a], owner[b])))
        p = ((pair_phase >> j) ^ (k-2)) & 1
        assert parity.setdefault(key, p) == p
    weights = [binomial_signs(len(group), sum(((point_phase >> v) ^ (m-k+1)) & 1 for v in group))
               for group in groups]
    total = 0
    for chosen in product(*(range(len(group)+1) for group in groups)):
        picked = sum(chosen)
        value = prod(ws[x] for ws, x in zip(weights, chosen))
        for (u, v), p in parity.items():
            a, b = chosen[u], chosen[v]
            c, d = len(groups[u])-a, len(groups[v])-b
            multiplicities = (comb(c, 2), a*c, comb(a, 2)) if u == v else (c*d, a*d+b*c, a*b)
            for hits, copies in enumerate(multiplicities):
                if copies:
                    active = picked - hits
                    value *= ((3**(k-2-active) + (-1)**(p+active)) // 2)**copies
        total += value
    disjoint, remainder = divmod(total, 1 << k)
    assert remainder == 0
    cells = m * (k-2)
    all_active = not (point_phase or pair_phase)
    bias = (disjoint + (-1)**((common+cells) % 2)*all_active) << (cells-1)
    return ((1 << (3*cells - 1-k-m)) - bias) // 2


def enumerate_points(k, masks, point_phase, pair_phase, common, cap=None):
    """Fair enumeration baseline. Visit each point subset once and batch equal products."""
    labels = 1 << k
    # One histogram update per label, three Gray-code updates per flip, two final channels.
    work = labels + 3*(labels - 1) + 2
    if cap is not None and work > cap:
        return None, None, work
    neighbors = [0] * k
    for j, pair in enumerate(masks):
        if (pair_phase >> j) & 1:
            a, b = (pair & -pair).bit_length()-1, pair.bit_length()-1
            neighbors[a] |= 1 << b
            neighbors[b] |= 1 << a
    hist = Counter()
    subset = induced = degrees = 0
    for index in range(labels):
        if index:
            bit = index & -index
            ns = neighbors[bit.bit_length()-1]
            change = -1 if subset & bit else 1
            induced += change * (ns & subset).bit_count()
            degrees += change * ns.bit_count()
            subset ^= bit
        hist[subset.bit_count(), degrees-2*induced, induced] += (-1)**((point_phase & ~subset).bit_count())
    for i, _, _ in hist:
        classes = sum(n > 0 for n in (comb(k-i, 2), i*(k-i), comb(i, 2)))
        work += 3*classes + 1
    if cap is not None and work > cap:
        return None, len(hist), work
    scalar = 0
    negative = pair_phase.bit_count()
    for (i, one, two), signed in hist.items():
        counts = (comb(k-i, 2), i*(k-i), comb(i, 2))
        exceptions = (negative-one-two, one, two)
        for d, (n, e) in enumerate(zip(counts, exceptions)):
            if n:
                power = (-3)**(i-d)
                signed *= (power + 1)**(n-e) * (power - 1)**e
        scalar += signed
    if not (point_phase or pair_phase):
        scalar += (1-2*common) << (k+len(masks))
    cells = len(masks)*(k-2)
    bias, rem = divmod((-2)**cells * scalar, 1 << (1+k+len(masks)))
    assert rem == 0
    return ((1 << (3*cells-1-k-len(masks))) - bias)//2, len(hist), work


@dataclass
class PairFixture:
    width: int
    blocks: list
    cells: list
    absent: set
    axis_phases: tuple
    reference_cells: list
    reference_targets: list
    reference_side: int
    pair_phase: int
    original_masks: list


def pair_fixture(k, exceptions, negative_background, point_phase, common, seed, transpose=False,
                 zero_targets=False, mutate=False):
    pairs = list(combinations(range(k), 2))
    m = len(pairs)
    pair_phase = sum(1 << j for j, pair in enumerate(pairs) if pair in exceptions)
    if negative_background:
        pair_phase ^= (1 << m) - 1
    original_masks = [(1 << a) | (1 << b) for a, b in pairs]
    masks = original_masks.copy()
    if mutate:
        # Keep every degree but duplicate two pair neighborhoods and remove two others.
        masks[pairs.index((0, 1))] = masks[pairs.index((0, 2))]
        masks[pairs.index((2, 3))] = masks[pairs.index((1, 3))]
    absent = {(j, i) for j, mask in enumerate(masks) for i in range(k) if mask & (1 << i)}
    cells = [(j, i) for j in range(m) for i in range(k) if (j, i) not in absent]
    rng = Random(9337 + k)
    targets = [0 if zero_targets else rng.randrange(8) for _ in cells]
    phase = common | (pair_phase << 1) | (point_phase << (m+1))

    def recipe(labels, sizes, phase, values):
        h, _ = sizes
        checks = [(1, 2 << a, 2 << (h+b)) for a, b in labels]
        side = phase
        for axes, target in zip(checks, values):
            for d, axis in enumerate(axes):
                if target & (1 << d):
                    side ^= axis
        return checks, side

    checks, side = recipe(cells, (m, k), phase, targets)
    reference_cells, reference_targets, reference_side = cells, targets, side
    axis_phases = (pair_phase, point_phase)
    if transpose:
        cells = [(b, a) for a, b in cells]
        absent = {(b, a) for a, b in absent}
        targets = [(x & 1) | ((x & 2) << 1) | ((x & 4) >> 1) for x in targets]
        axis_phases = (point_phase, pair_phase)
        checks, side = recipe(cells, (k, m), common | (point_phase << 1) | (pair_phase << (1+k)), targets)
    n, blocks, order = encode(checks, targets, side, seed)
    return PairFixture(n, blocks, [cells[j] for j in order], absent, axis_phases,
                       reference_cells, reference_targets, reference_side, pair_phase, original_masks)


def check(k, exceptions, negative_background, point_phase, common, name, seed=5119, groups=None,
          timed=False, mutate=False, transpose=False, zero_targets=False):
    fixture = pair_fixture(k, exceptions, negative_background, point_phase, common, seed, transpose,
                           zero_targets, mutate)
    n, blocks = fixture.width, fixture.blocks
    original_masks, pair_phase = fixture.original_masks, fixture.pair_phase
    m = len(original_masks)
    timings = {}

    def run(label, action):
        if timed:
            value, timings[label] = profile(action)
            return value
        return action()

    expected = None
    if groups is not None:
        expected = run("physical_classes", lambda: physical_classes(k, pair_phase, point_phase, common, groups))
    if k <= 13 or expected is None:
        other = run("physical_subsets", lambda: physical_reference(
            m, k, fixture.reference_cells, fixture.reference_targets, fixture.reference_side, None))
        assert expected is None or expected == other
        expected = other
    chart = run("recover_and_check_chart", lambda: inspect_incidence(blocks, fixture.cells,
                                                                     fixture.absent, fixture.axis_phases))
    assert chart is not None
    assert (pair_incidence(*chart) is None) == mutate
    plan = run("recognize_and_price_signs", lambda: pair_sign_plan(*chart))
    old = run("previous", lambda: count_products(n, blocks, max_states=CAP, pair_signs=False))
    fit = run("default", lambda: count_products(n, blocks, max_states=CAP))
    assert fit.states_needed <= old.states_needed
    for result in (old, fit):
        assert result.count == (expected if result.states_needed <= CAP else None)

    record = dict(points=k, pairs=m, pattern=name, sign_background=-1 if negative_background else 1,
                  original_exceptions=len(exceptions), encoding_seed=seed, transposed=transpose, blocks=len(blocks),
                  physical_width=n, point_phase=point_phase, pair_phase=pair_phase, common=common,
                  earlier_states=old.states_needed, states=fit.states_needed, visited=fit.states_visited,
                  route=fit.route, expected=expected, checked_by_classes=groups is not None, timings=timings)
    if not mutate:
        record["enumeration_labels"] = 1 << k
        admitted, _, price = enumerate_points(k, original_masks, point_phase, pair_phase, common, CAP)
        assert admitted == (expected if price <= CAP else None)
        record["enumeration_fits"] = admitted is not None
        if k <= 16:
            answer, terms, work = run("batched_enumeration", lambda: enumerate_points(
                k, original_masks, point_phase, pair_phase, common))
            assert answer == expected
            record["enumeration_classes"] = terms
            record["enumeration_steps"] = work
    if plan is not None:
        assert ((1 << n) - run("count_in_chart", plan.bias))//2 == expected
        if fit.count is None:
            exact = count_products(n, blocks, max_states=fit.states_needed)
            assert exact.count == expected and exact.states_visited == fit.states_needed
        depths = []
        for step in plan.steps:
            depths.append(1 + max((depths[j] for j in step.inputs), default=0))
        record.update(selected_background=plan.background, exceptional_edges=plan.exceptions,
                      price=plan.states, messages=len(plan.steps), depth=max(depths, default=0),
                      width=max((len(step.boundary) for step in plan.steps), default=0),
                      peak_table_entries=plan.metrics[1])
    else:
        assert fit == old
    return record


def large_chart(k):
    """Verify large integer answers without expanding millions of physical factor masks."""
    pairs = [(1 << a) | (1 << b) for a, b in combinations(range(k), 2)]
    m = len(pairs)
    points = (1 << k) // 3
    phase = 2 | (points << (m+1))  # pair (0,1) is the sole negative pair
    start = perf_counter()
    plan = pair_sign_plan(m, k, phase, pairs)
    compiled = perf_counter()
    n = 3*m*(k-2) - k - m - 1
    answer = ((1 << n) - plan.bias()) // 2
    counted = perf_counter()
    assert answer == physical_classes(k, 1, points, 0, [(0, 1), range(2, k)])
    checked = perf_counter()
    assert plan.states == 37*k - 11
    digest = sha256(answer.to_bytes((answer.bit_length()+7)//8, "big")).hexdigest()
    return dict(points=k, pairs=m, physical_width=n, answer_bits=answer.bit_length(), sha256=digest,
                states=plan.states, messages=len(plan.steps), peak_table_entries=plan.metrics[1],
                seconds=dict(recognition=compiled-start, count=counted-compiled, verify=checked-counted))


def archived_cases():
    path = Path(__file__).parent / "results/cnf-cubic-grid-boundaries/build.json"
    archive = json.loads(path.read_text())
    recovered = []
    for row in archive["clique_subdivisions"] + archive["nonuniform_clique_signs"]:
        k = row["k"]
        exceptions = {pair for j, pair in enumerate(combinations(range(k), 2)) if row["edge_phase"] >> j & 1}
        result = check(k, exceptions, False, row["vertex_phase"], row["common"], "archive",
                       seed=7727+k, zero_targets=True)
        assert result["expected"] == row["expected"] and result["earlier_states"] == row["steps"]
        recovered.append(dict(points=k, point_phase=row["vertex_phase"], pair_phase=row["edge_phase"],
                              common=row["common"], earlier_states=row["steps"], states=result["states"],
                              visited=result["visited"]))
    return recovered


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cases = []
    for k in (4, 6, 8, 10, 12, 14):
        path = {(i, i+1) for i in range(k-1)}
        tree = {((i-1)//2, i) for i in range(1, k)}
        for negative in (False, True):
            phase = (1 << k)//3
            for name, edges in (("path", path), ("branching tree", tree), ("cycle", path | {(0, k-1)})):
                cases.append(check(k, edges, negative, phase, int(negative), name,
                                   timed=(k, name, negative) == (12, "path", True)))
    for k in (8, 12, 16, 20):
        phase = (1 << k)//3
        cases.append(check(k, set(), True, phase, 1, "uniform negative", groups=[range(k)]))
        cases.append(check(k, {(0, 1)}, False, phase, 0, "single pair", groups=[(0, 1), range(2, k)]))
    for k in (5, 8, 12, 16):
        for name, edges in (("adjacent", {(0, 1), (0, 2)}), ("disjoint", {(0, 1), (2, 3)})):
            groups = [(0,), (1, 2), range(3, k)] if name == "adjacent" else [(0, 1), (2, 3), range(4, k)]
            cases.append(check(k, edges, False, 0, 0, name, groups=groups))
        assert cases[-1]["expected"] != cases[-2]["expected"]
    for bit in (0, 1):
        cases.append(check(10, set(), False, 0, bit, "uniform positive", groups=[range(10)]))
    # Both colors have unbounded width, while a two-class planted physical reference stays cheap.
    for k in (8, 12, 16):
        cut = k//2
        cases.append(check(k, set(combinations(range(cut), 2)), False, (1 << k)//3, 0, "clique exceptions",
                           groups=[range(cut), range(cut, k)]))
        assert "price" not in cases[-1]
    cases.append(check(8, set(), False, 0, 0, "duplicate pair neighborhoods", mutate=True))
    cases.append(check(5, set(combinations(range(4), 2)), False, 7, 0, "complementary star"))
    assert cases[-1]["selected_background"] == -1
    cases.append(check(6, set(combinations(range(4), 2)), False, 7, 0, "larger exception graph"))
    assert cases[-1]["selected_background"] == -1 and cases[-1]["exceptional_edges"] == 9
    reencoded = [check(10, {(i, i+1) for i in range(9)}, True, 341, 1, "fixed path",
                       seed=seed, transpose=transpose) for seed in (13, 31, 5119) for transpose in (False, True)]
    assert len({q["expected"] for q in reencoded}) == 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    report = dict(cap=CAP, cases=cases, reencodings=reencoded, archived=archived_cases(),
                  supplied_charts=[large_chart(k) for k in (32, 64, 111, 112)])
    args.output.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
