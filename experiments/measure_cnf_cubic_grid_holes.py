"""Reproduce signed grid counts with missing rectangles and overlapping controls."""
from argparse import ArgumentParser
from functools import partial
from itertools import product
from math import comb, prod
from pathlib import Path
from random import Random
import json

from .cnf_cubic_block_counts import _plane_supports, _relations, count_products as current_counter
from .cnf_cubic_complete_grid import grid_incidence, rectangular_holes
from .cnf_cubic_grid_holes import hole_grid_plan
from .cnf_cubic_plane_covers import cover_choices
from .cnf_palette_cyclic_minor import binary_basis, coordinates
from .measure_cnf_cubic_block_counts import exhaustive, profile
from .measure_cnf_cubic_plane_covers import grid_system, signed_profile
from .measure_cnf_cubic_response_planes import encode, spaces_of


count_products = partial(current_counter, grid_boundaries=False)


def binomial_signs(size, odd):
    return [sum((-1)**k * comb(odd, k) * comb(size-odd, j-k)
                for k in range(max(0, j+odd-size), min(j, odd)+1)) for j in range(size+1)]


def convolution(a, b, limit):
    result = [0] * min(limit+1, len(a)+len(b)-1)
    for i, x in enumerate(a):
        for j in range(min(len(b), len(result)-i)):
            result[i+j] += x * b[j]
    return result


def coefficient(factors, degree):
    serial = [1]
    for factor in factors:
        serial = convolution(serial, factor, degree)
    level = factors
    while len(level) > 1:
        level = [convolution(level[i], level[i+1], degree) if i+1 < len(level) else level[i]
                 for i in range(0, len(level), 2)]
    assert serial == level[0]
    return serial[degree]


def physical_reference(h, w, cells, targets, side, rectangles):
    """Count in the planted physical-bit description by eliminating the selector bits."""
    row_neigh = [0] * h
    col_degrees = [0] * w
    row_parity = [(side >> (1+i)) & 1 for i in range(h)]
    col_parity = [(side >> (1+h+j)) & 1 for j in range(w)]
    common = side & 1
    for (i, j), target in zip(cells, targets):
        row_neigh[i] |= 1 << j
        col_degrees[j] += 1
        row_parity[i] ^= 1 ^ ((target >> 1) & 1)
        col_parity[j] ^= 1 ^ (target >> 2)
        common ^= 1 ^ (target & 1)

    def row_weight(degree, picked, parity):
        return (3**(degree-picked) + (-1)**(parity+picked)) // 2

    if w <= 12 or rectangles is None:
        odd = sum(p << j for j, p in enumerate(col_parity))
        total = sum((-1)**((mask & odd).bit_count()) *
                    prod(row_weight(neigh.bit_count(), (mask & neigh).bit_count(), p)
                         for neigh, p in zip(row_neigh, row_parity))
                    for mask in range(1 << w))
    if rectangles is not None:
        unused_rows, unused_cols = set(range(h)), set(range(w))
        groups = []
        for rows, cols in rectangles:
            unused_rows -= set(rows)
            unused_cols -= set(cols)
            groups.append((rows, cols))
        groups.extend([(unused_rows, ()), ((), unused_cols)])
        signed = [binomial_signs(len(cols), sum(col_parity[c] for c in cols)) for _, cols in groups]
        grouped_total = 0
        for j in range(w+1):
            factors = []
            for (rows, cols), signs in zip(groups, signed):
                degree = w - len(cols)
                local = []
                for k in range(min(len(cols), j)+1):
                    if j-k > degree:
                        local.append(0)
                    else:
                        local.append(signs[k] * prod(row_weight(degree, j-k, row_parity[r]) for r in rows))
                factors.append(local)
            grouped_total += coefficient(factors, j)
        if w <= 12:
            assert grouped_total == total
        total = grouped_total
    disjoint, remainder = divmod(total, 1 << w)
    assert remainder == 0
    all_active = (all(p == (n.bit_count() & 1) for p, n in zip(row_parity, row_neigh))
                  and all(p == d % 2 for p, d in zip(col_parity, col_degrees)))
    bias = (disjoint + (1 - 2*common)*all_active) << (len(cells)-1)
    width = 3*len(cells) - h - w - 1
    return ((1 << width) - bias) // 2


def fixture(h, w, absent, rectangles, side_kind, seed, uniform, timed, encoding_seed=None):
    rng = Random(seed)
    cells = [(i,j) for i in range(h) for j in range(w) if (i,j) not in absent]
    checks = [(1, 1 << (1+i), 1 << (1+h+j)) for i, j in cells]
    targets = [0 if uniform else rng.randrange(8) for _ in cells]
    aligned = 0
    for target, (_, row, col) in zip(targets, checks):
        if target & 2:
            aligned ^= row
        if target & 4:
            aligned ^= col
    phase = rng.getrandbits(1+h+w) if side_kind == 3 else side_kind
    side = aligned ^ phase
    if timed:
        expected, reference_cost = profile(lambda: physical_reference(h, w, cells, targets, side, rectangles))
    else:
        expected = physical_reference(h, w, cells, targets, side, rectangles)
        reference_cost = None
    if w <= 8:
        signed, _ = signed_profile(list(zip(checks, targets)), side)
        n = 3*len(cells) - h - w - 1
        assert ((1 << n) - signed[side & 1]) // 2 == expected
    return (*encode(checks, targets, side, seed if encoding_seed is None else encoding_seed),
            cells, expected, side, reference_cost)


def inspect_incidence(blocks, original_cells, absent, axis_phases=None, *, with_names=False):
    """Compare the recovered memberships and missing edges with the withheld labels."""
    spaces = spaces_of(blocks)
    choices = cover_choices(len(blocks), _plane_supports(spaces))
    rows = [v for factors, _ in blocks for v in factors]
    pivots = binary_basis(rows)
    chart = grid_incidence(spaces, choices, len(rows) - len(pivots), allow_holes=True)
    if chart is None:
        return None
    r, c, basis, missing = chart
    left, right = choices.alternatives[0]
    dim = 0 if all(len({original_cells[j][0] for j in g}) == 1 for g in left) else 1
    left_names = [original_cells[g[0]][dim] for g in left]
    right_names = [original_cells[g[0]][1-dim] for g in right]
    for axis, groups, names in ((dim, left, left_names), (1-dim, right, right_names)):
        assert len(set(names)) == len(groups)
        assert all(original_cells[j][axis] == name for group, name in zip(groups, names) for j in group)
    inferred = {(left_names[i], right_names[j]) for i, mask in enumerate(missing)
                for j in range(c) if mask >> j & 1}
    assert (inferred if dim == 0 else {(b, a) for a, b in inferred}) == absent
    target = sum(value << (3*j) for j, (_, value) in enumerate(blocks))
    phase = sum(((rel & target).bit_count() & 1) << k for k, rel in enumerate(_relations(rows, pivots)))
    twist = coordinates(phase, basis)
    if axis_phases is not None:
        expected = [((axis_phases[dim] >> name) & 1) for name in left_names]
        expected.extend((axis_phases[1-dim] >> name) & 1 for name in right_names)
        assert twist >> 1 == sum(bit << j for j, bit in enumerate(expected))
    if with_names:
        return (r, c, twist, missing), (left_names, right_names)
    return r, c, twist, missing


def inspect(blocks, original_cells, absent):
    chart = inspect_incidence(blocks, original_cells, absent)
    if chart is None:
        return None
    r, c, phase, missing = chart
    holes = rectangular_holes(missing)
    return hole_grid_plan(r, c, phase, holes) if holes is not None else None


def check(h, w, rectangles, side, seed, name, extra=None, timed=False, uniform=False):
    absent = set(extra or ())
    if rectangles is not None:
        absent.update(cell for rows, cols in rectangles for cell in product(rows, cols))
    n, blocks, order, cells, expected, syndrome, reference_cost = fixture(
        h, w, absent, rectangles, side, seed, uniform, timed)
    observed = [cells[j] for j in order]
    timings = {"physical_reference": reference_cost} if timed else {}

    def run(label, action):
        if timed:
            result, timings[label] = profile(action)
            return result
        return action()

    plan = run("inspect_chart", lambda: inspect(blocks, observed, absent))
    assert (plan is None) == (rectangles is None)
    old = run("previous", lambda: count_products(n, blocks, max_states=4096, grid_holes=False))
    fit = run("default", lambda: count_products(n, blocks, max_states=4096))
    for result in (fit, old):
        assert result.count == (expected if result.states_needed <= 4096 else None)
    assert fit.states_needed <= old.states_needed
    phase_name = ("aligned", "common bit flipped", "one row flipped", "mixed")[side]
    record = dict(shape=[h, w], pattern=name, phase=phase_name, syndrome=syndrome, seed=seed, uniform_targets=uniform,
                  blocks=len(blocks), missing=len(absent), physical_width=n, expected=expected,
                  earlier_states=old.states_needed, states=fit.states_needed, visited=fit.states_visited,
                  route=fit.route, timings=timings)
    if plan is not None:
        bias = run("count_in_chart", plan.bias)
        assert ((1 << n) - bias) // 2 == expected
        if fit.count is None:
            raised = count_products(n, blocks, max_states=fit.states_needed)
            assert raised.count == expected and raised.states_visited == fit.states_needed
        max_order = max(order for _, order, _ in plan._orders())
        record.update(rectangles=len(rectangles), outer=plan.outer, inner=plan.inner,
                      types=plan.types, hole_states=plan.states,
                      peak_quotient_entries=sum(min(d, max_order) for d, *_ in plan.types))
    if n <= 14:
        assert exhaustive(n, blocks, 0, 0) == expected
    return record


def matching(n, shift=0):
    return [((i,), ((i+shift) % n,)) for i in range(n)]


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cases = []
    for n in (3, 5, 8, 12, 16, 24, 32, 33, 34, 40):
        sides = (3,) if n in (33, 34) else (0, 1, 2, 3)
        for side in sides:
            row = check(n, n, matching(n, 1), side, 5119, "matching", timed=(n, side) == (32, 3))
            types = len(row["types"])
            assert row["hole_states"] == 3*n + 4 + (2*n + 4)*types + (1 + 3*types)*(n*n//4)
            if n in (32, 33, 34, 40) and side == 3:
                assert types == 4
            cases.append(row)
    for n in (8, 32, 64):
        stars = [(tuple(range(j, n, 4)), (j,)) for j in range(4)]
        for side in (0, 2, 3):
            cases.append(check(n, 4, stars, side, 3023, "column stars"))
            cases.append(check(4, n, [(c, r) for r, c in stars], side, 3023, "row stars"))
    for n in (8, 16, 32):
        mixed = [((i,), (i, i+1)) if i % 4 == 0 else ((i, i+1), (i,)) for i in range(0, n, 2)]
        rectangles = [((i, i+1), (i, i+1)) for i in range(0, n, 2)]
        for seed in (3023, 5119):
            side = 3 if seed == 3023 else 2
            cases.append(check(n, n, mixed, side, seed, "mixed stars"))
            cases.append(check(n, n, rectangles, side, seed, "two-by-two holes"))
    for n in (8, 16):
        axis = tuple(range(n - 3))
        cases.append(check(n, n, [(axis, axis)], 2, 5119, "one large rectangle"))
    pairs = [((0, 1), (0, 1)), ((2, 3), (2, 3))]
    cycle = {(i, i) for i in range(4)} | {(i, (i+1) % 4) for i in range(4)}
    grouped = check(6, 6, pairs, 0, 3023, "two squares", uniform=True)
    crossed = check(6, 6, None, 0, 3023, "eight-cycle", extra=cycle, uniform=True)
    assert grouped["expected"] != crossed["expected"]
    path = check(8, 8, None, 2, 5119, "three-edge path", extra={(0, 0), (0, 1), (1, 1)})
    cases.extend((grouped, crossed, path))
    prior = json.loads((Path(__file__).parent / "results/cnf-cubic-plane-covers/build.json").read_text())
    queries = prior["cases"] + prior["multiple_rectangles"]
    recovered = still_outside = 0
    for row in queries:
        n, blocks, _, _, expected, _ = grid_system(row["shapes"], row["pattern"], row["marked"],
                                                  row["side"], row["seed"])
        fit = count_products(n, blocks, max_states=row["cap"])
        assert expected == row["expected"] and fit.states_needed <= row["states"]
        assert fit.count == (expected if fit.states_needed <= row["cap"] else None)
        recovered += row["visited"] == 0 and fit.count is not None
        still_outside += fit.count is None
    args.output.parent.mkdir(parents=True, exist_ok=True)
    report = dict(cap=4096, cases=cases, prior_queries=len(queries),
                  prior_declines_recovered=recovered, prior_still_outside=still_outside)
    args.output.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
