"""Reproduce the plane-incidence cover experiment from shuffled final factor masks."""
from argparse import ArgumentParser
from functools import partial
from itertools import product
from math import comb, prod
from pathlib import Path
from random import Random
import json

from .cnf_cubic_block_counts import _group_plan, _plan, _plane_supports, count_products as current_counter
from .cnf_cubic_plane_covers import cheapest_cover, cover_choices
from .cnf_palette_cyclic_minor import binary_basis
from .measure_cnf_cubic_block_counts import exhaustive, profile
from .measure_cnf_cubic_block_interfaces import fold, verify_certificate
from .measure_cnf_cubic_response_planes import check_archives, encode, fixture, spaces_of
from .measure_cnf_cubic_short_relations import membership


# Reproduce the original complete-grid experiment after adding the hole counter.
count_products = partial(current_counter, grid_holes=False)


def signed_profile(blocks, side):
    """Signed primal syndrome sums, forgetting completed checks and retaining the global bit."""
    last = {}
    for j, (axes, _) in enumerate(blocks):
        used = axes[0] | axes[1] | axes[2]
        while used:
            bit = used & -used
            last[bit] = j
            used ^= bit
    retire = [0] * len(blocks)
    for bit, j in last.items():
        if bit != 1:
            retire[j] |= bit
    counts = {0: 1}
    peak = 1
    for (axes, target), ended in zip(blocks, retire):
        a, b, c = axes
        syndromes = (0, a, b, a ^ b, c, a ^ c, b ^ c, a ^ b ^ c)
        next_counts = {}
        for label, delta in enumerate(syndromes):
            sign = 1 - 2 * (label == target)
            for state, weight in counts.items():
                new = state ^ delta
                if not (new ^ side) & ended:
                    key = new & ~ended
                    next_counts[key] = next_counts.get(key, 0) + sign * weight
        counts = next_counts
        peak = max(peak, len(counts))
    return [counts.get(0, 0), counts.get(1, 0)], peak


def grid_system(shapes, pattern, marked, side, seed):
    rng = Random(seed)
    checks, targets, row_ids, col_ids, profiles = [], [], [], [], []
    bit = 1  # bit zero is the common parity between all rectangles
    peak = 0
    for k, (height, width) in enumerate(shapes):
        rows = [1 << (bit + i) for i in range(height)]
        bit += height
        cols = []
        if marked:
            diagonal = 1 << bit
            bit += 1
        for j in range(width):
            if j < marked:
                cols.append(rows[j] ^ diagonal)
            else:
                cols.append(1 << bit)
                bit += 1
        cells = list(product(range(height), range(width)))
        if height < width:
            cells.sort(key=lambda c: (c[1], c[0]))
        local = []
        for i, j in cells:
            if pattern == "holes" and j == i % width:
                continue
            if pattern == "diagonal-only" and i < j < marked:
                continue
            axes = (1, rows[i], cols[j])
            target = rng.randrange(8)
            checks.append(axes)
            targets.append(target)
            row_ids.append((k, i))
            col_ids.append((k, j))
            local.append((axes, target))
        signed, local_peak = signed_profile(local, side)
        profiles.append(signed)
        peak = max(peak, local_peak)
    assert 0 <= side < (1 << bit)
    n, blocks, order = encode(checks, targets, side, seed)
    assert n == 3*len(blocks) - bit
    expected = ((1 << n) - fold(profiles)[side & 1]) // 2
    return n, blocks, [row_ids[i] for i in order], [col_ids[i] for i in order], expected, peak


def canonical(groups):
    return tuple(sorted(tuple(sorted(g)) for g in groups))


def physical_grid_reference(height, width, targets, side):
    """Sum over the first bits, then count disjoint supports of the other two bit matrices."""
    cells = height * width
    a = side & 1
    row_parities = [(side >> (1+i)) & 1 for i in range(height)]
    col_parities = [(side >> (1+height+j)) & 1 for j in range(width)]
    for k, target in enumerate(targets):
        i, j = divmod(k, width)
        a ^= 1 ^ (target & 1)
        row_parities[i] ^= 1 ^ ((target >> 1) & 1)
        col_parities[j] ^= 1 ^ (target >> 2)
    # A translated 1 bit now means its factor matches the target.
    # Forbid simultaneous 1s on the row-bit and column-bit matrices.
    odd = sum(col_parities)
    total = 0
    for j in range(width + 1):
        coefficient = sum((-1)**k * comb(odd, k) * comb(width-odd, j-k)
                          for k in range(max(0, j+odd-width), min(j, odd)+1))
        total += coefficient * prod((3**(width-j) + (-1)**(p+j)) // 2 for p in row_parities)
    disjoint, remainder = divmod(total, 1 << width)
    assert remainder == 0
    all_active = all(p == width % 2 for p in row_parities) and all(p == height % 2 for p in col_parities)
    bias = (disjoint + (1 - 2*a) * all_active) << (cells-1)
    n = 3*cells - height - width - 1
    return ((1 << n) - bias) // 2


def compressed_cases():
    cases = []
    for h, w in ((2, 2), (3, 4), (8, 8), (16, 16), (32, 32), (8, 64)):
        rng = Random(9337 + h)
        targets = [rng.randrange(8) for _ in range(h*w)]
        checks = [(1, 1 << (1+i), 1 << (1+h+j)) for i in range(h) for j in range(w)]
        aligned = 0
        for target, (_, row, col) in zip(targets, checks):
            if target & 2:
                aligned ^= row
            if target & 4:
                aligned ^= col
        for side in sorted({aligned, aligned ^ 1, aligned ^ 2}):
            n, blocks, _ = encode(checks, targets, side, 9337+h)
            expected = physical_grid_reference(h, w, targets, side)
            metrics = {}
            if h == w == 32 and side == aligned:
                fit, metrics = profile(lambda: count_products(n, blocks, max_states=4096))
            else:
                fit = count_products(n, blocks, max_states=4096)
            assert fit.count == expected
            if h >= 8:
                assert fit.route == "grid_weights"
            if h == 2:
                assert exhaustive(n, blocks, 0, 0) == expected
            if h <= 8 and w <= 8:
                states = count_products(n, blocks, max_states=16384, compressed_grids=False)
                assert states.count == expected
            entry = dict(shape=[h,w], physical_width=n, side=side, expected=expected,
                         weight_pairs=(h+1)*(w+1), states=fit.states_visited, route=fit.route, timing=metrics)
            if h == w == 32 and side == aligned:
                flat = count_products(n, blocks, max_states=4096, compressed_grids=False)
                old = count_products(n, blocks, max_states=4096, plane_covers=False)
                assert flat.states_visited == old.states_visited == 0
                assert flat.states_needed == 65 << 33 and old.states_needed == 1 << 65
                entry.update(flat_estimate=flat.states_needed, earlier_estimate=old.states_needed)
            cases.append(entry)
    return cases


def reference_covers(count, supports):
    """Small-control oracle that branches on every support of the first remaining block."""
    masks = [sum(1 << j for j in g) for g in supports]
    incident = [[mask for mask in masks if mask >> j & 1] for j in range(count)]
    def visit(remaining):
        if not remaining:
            return 1
        j = (remaining & -remaining).bit_length() - 1
        return sum(visit(remaining ^ mask) for mask in incident[j] if mask & remaining == mask)
    return visit((1 << count) - 1)


def balanced_cuts(height, width):
    n, blocks, rows, cols, _, _ = grid_system([(height, width)], "complete", 0, 0, 3023)
    row_cells = [sum(1 << j for j, r in enumerate(rows) if r == (0, i)) for i in range(height)]
    col_cells = [sum(1 << j for j, c in enumerate(cols) if c == (0, i)) for i in range(width)]
    full = (1 << len(blocks)) - 1
    histogram = {}
    for left in range(1, 1 << (len(blocks) - 1)):
        if not len(blocks) <= 3 * left.bit_count() <= 2 * len(blocks):
            continue
        right = full ^ left
        split = sum(bool(g & left and g & right) for g in row_cells + col_cells)
        ranks = [len(binary_basis(v for j, (factors, _) in enumerate(blocks) if (mask >> j) & 1
                                  for v in factors)) for mask in (left, right)]
        crossing = sum(ranks) - n
        assert crossing == 1 + split
        histogram[crossing] = histogram.get(crossing, 0) + 1
    assert min(histogram) == 1 + min(height, width)
    return dict(shape=[height, width], distinct_balanced_cuts=sum(histogram.values()), ranks=histogram)


def raw_cover(blocks):
    spaces = spaces_of(blocks)
    supports = _plane_supports(spaces)
    choices = cover_choices(len(spaces), supports)
    if choices.status != "resolved":
        return supports, choices, None
    rows = [v for factors, _ in blocks for v in factors]
    masks = [7 << (3*j) for j in range(len(blocks))]
    pivots = binary_basis(rows)
    whole = _plan(rows, masks, 0, pivots, False)

    def price(group):
        p = _group_plan(whole, group, True)
        return len(p.pivots), p.states

    return supports, choices, cheapest_cover(choices, price, len(pivots))


def check(shapes, pattern, marked, side, seed, cap, timed=False):
    n, blocks, rows, cols, expected, reference_peak = grid_system(shapes, pattern, marked, side, seed)
    planted = (canonical(membership(rows)), canonical(membership(cols)))
    timings = {}
    def measure(name, action):
        if timed:
            result, timings[name] = profile(action)
            return result
        return action()

    supports, choices, cover = measure("discover_and_price_covers", lambda: raw_cover(blocks))
    old = measure("without_covers", lambda: count_products(n, blocks, max_states=cap, plane_covers=False))
    fit = measure("flat_covers", lambda: count_products(n, blocks, max_states=cap, compressed_grids=False))
    hinted = [measure(name, lambda: count_products(n, blocks, partition=p, max_states=cap))
              for name, p in zip(("supplied_rows", "supplied_columns"), planted)]
    for result in (old, fit, *hinted):
        assert result.count == (expected if result.states_needed <= cap else None)
    compressed = measure("default", lambda: count_products(n, blocks, max_states=cap))
    assert compressed.states_needed <= fit.states_needed
    if len(shapes) == 1 and not marked and pattern == "complete":
        assert compressed.route == "grid_weights" and compressed.count == expected
    else:
        assert compressed.route != "grid_weights" and compressed.count == fit.count
    assert fit.states_needed <= old.states_needed
    record = dict(shapes=shapes, pattern=pattern, marked=marked, side=side, seed=seed, width=n,
                  blocks=len(blocks), expected=expected, cap=cap, earlier_states=old.states_needed,
                  flat_states=fit.states_needed, flat_visited=fit.states_visited, flat_route=fit.route,
                  states=compressed.states_needed, visited=compressed.states_visited, route=compressed.route,
                  supplied_states=[r.states_needed for r in hinted], supports=len(supports),
                  status=choices.status, discarded=choices.discarded, covers=choices.cover_count,
                  reference_peak_entries=reference_peak, timings=timings)
    if pattern == "all-marked":
        assert choices.status == "unresolved" and cover is None
        record["reference_covers"] = reference_covers(len(blocks), supports)
        assert record["reference_covers"] == 3
        return record
    assert choices.cover_count == 1 << len(shapes)
    # Check the two exact incidence shores separately on every rectangle, up to orientation.
    by_component = {}
    for p in planted:
        for group in p:
            by_component.setdefault(rows[group[0]][0], []).append(group)
    for left, right in choices.alternatives:
        k = rows[left[0][0]][0]
        assert sorted(left + right) == sorted(by_component[k])
        assert all(len({rows[j] for j in g}) == 1 for g in left) != all(len({rows[j] for j in g}) == 1 for g in right)
    if marked == 0:
        high = sum(max(shape) for shape in shapes)
        low = sum(min(shape) for shape in shapes)
        assert cover.states == (1 + 2*high) << (1 + low)
        assert cover.optimal_covers == 1 << sum(h == w for h, w in shapes)
    record.update(cover_states=cover.states, optimal_covers=cover.optimal_covers, dp_peak_ranks=cover.peak_ranks)
    if fit.interface:
        labels = [0] * len(blocks)
        for k, group in enumerate(fit.interface.groups):
            for j in group:
                labels[j] = k
        rank = measure("check_interface", lambda: verify_certificate(n, blocks, fit.interface, labels))
        record.update(crossing_rank=len(fit.interface.equations), verified_cut_rank=rank)
    if len(shapes) == 1:
        assert fit.states_needed == min(old.states_needed, *(r.states_needed for r in hinted))
        if fit.states_needed < old.states_needed:
            assert canonical(fit.interface.groups) == cover.groups
    return record


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cap = 4096
    cases = []
    for shape in ((4, 4), (8, 4), (4, 8), (16, 4), (32, 4), (63, 4), (64, 4), (8, 8)):
        for pattern in ("complete", "holes"):
            for seed in (3023, 5119):
                for side in (0, 9):
                    timed = (shape, pattern, seed, side) == ((32, 4), "complete", 3023, 9)
                    cases.append(check([shape], pattern, 0, side, seed, cap, timed))
    cases.append(check([(256, 4)], "complete", 0, 9, 5119, 16416))
    for pattern, shape, marked in (("diagonal-only", (12, 4), 3), ("complete", (12, 4), 3),
                                   ("diagonal-only", (16, 6), 3), ("complete", (12, 6), 3),
                                   ("all-marked", (4, 4), 4), ("all-marked", (8, 8), 8)):
        for side in (0, 9):
            cases.append(check([shape], pattern, marked, side, 3023, cap))
    multi = []
    for k in (2, 4, 8, 16, 32):
        shapes = [(4, 5), (5, 4)] * (k // 2)
        multi.append(check(shapes, "complete", 0, 9, 5119, cap))
    multi.append(check([(4, 4)] * 16, "complete", 0, 9, 3023, cap))
    tiny = 0
    for marked in (0, 2):
        for side in range(8):
            n, blocks, _, _, expected, _ = grid_system([(2, 2)], "complete", marked, side, 5119)
            assert expected == exhaustive(n, blocks, 0, 0) == count_products(n, blocks).count
            tiny += 1
    root = Path(__file__).parent / "results"
    prior = json.loads((root / "cnf-cubic-response-planes/build.json").read_text())
    recovered = 0
    for row in prior["positive"] + prior["grids"]:
        n, blocks, _, _, expected = fixture(row["groups"], row["blocks_per_group"], row["pattern"],
                                           row["crossing_rank"], row["side"], row["seed"])
        fit = count_products(n, blocks, max_states=cap)
        assert fit.count == expected == row["expected"] and fit.states_visited <= row["discovered_states"]
        recovered += row["visited"] == 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(dict(cases=cases, multiple_rectangles=multi, exhaustive_cases=tiny,
                                          previous_plane_queries=len(prior["positive"] + prior["grids"]),
                                          previous_declines_recovered=recovered,
                                          balanced_cuts=[balanced_cuts(*s) for s in ((2, 3), (3, 3), (3, 4), (4, 4))],
                                          compressed=compressed_cases(),
                                          older_counts_checked=check_archives(cap, count_products)), indent=2) + "\n")


if __name__ == "__main__":
    main()
