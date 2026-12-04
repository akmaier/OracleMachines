"""Reproduce the crossing relations and exact counts from final restricted recipes alone."""
from argparse import ArgumentParser
from functools import partial, reduce
from operator import xor
from pathlib import Path
from random import Random
import json

from . import cnf_cubic_block_counts as counts
from .cnf_palette_cyclic_minor import binary_basis, coordinates
from .cnf_palette_subfield_witness import linear_tables, linear_image
from .measure_cnf_cubic_block_counts import exhaustive, expand, profile
from .measure_cnf_cubic_block_components import bridged_fixture


# Preserve the pairwise discovery policy used for the published interface panel.
count_products = partial(counts.count_products, three_block_relations=False, response_groups=False)
count_anf = partial(counts.count_anf, three_block_relations=False, response_groups=False)


def final_recipe(width, blocks, fixed, values):
    free = 0
    columns = []
    for i in range(width):
        if fixed & (1 << i):
            columns.append(0)
        else:
            columns.append(1 << free)
            free += 1
    tables = linear_tables(columns)
    observed = []
    for rows, target in blocks:
        offset = sum(((m & values).bit_count() & 1) << j for j, m in enumerate(rows))
        observed.append((tuple(linear_image(m, tables) for m in rows), target ^ offset))
    return free, observed


def fold(channels):
    def combine(a, b):
        return [sum(a[i] * b[i ^ j] for i in range(len(a))) for j in range(len(a))]
    serial = reduce(combine, channels)
    level = list(channels)
    while len(level) > 1:
        level = [combine(level[i], level[i + 1]) if i + 1 < len(level) else level[i]
                 for i in range(0, len(level), 2)]
    assert serial == level[0]
    return serial


def crossing_fixture(groups, crossings, side, ternary, seed):
    """Generate only the final affine masks. Reference counts use independent local labels."""
    rng = Random(seed)
    if ternary:
        # Each pair of spaces intersects trivially, but a+b+(a+b)=0 inside a group.
        local_width = 8
        local_blocks = [(1, 4, 8), (2, 16, 32), (3, 64, 128)]
        crossed = [2, 3][:crossings]
    else:
        local_width = 5
        local_blocks = [(1, 2, 4), (1, 8, 16)]
        crossed = [1, 2][:crossings]
    width = groups * local_width - crossings
    axes = [1 << i for i in rng.sample(range(width), width)]
    for _ in range(5 * width):
        i, j = rng.sample(range(width), 2)
        axes[i] ^= axes[j]
    free = iter(axes)
    labels = [[0 if g == 0 and j in crossed else next(free)
               for j in range(local_width)] for g in range(groups)]
    for j in crossed:
        labels[0][j] = reduce(xor, (group[j] for group in labels[1:]))
    recipes, channels = [], []
    for g, local_axes in enumerate(labels):
        targets = [rng.randrange(8) for _ in local_blocks]
        weights = [0] * (1 << crossings)
        for label in range(1 << local_width):
            channel = sum(((label >> j) & 1) << k for k, j in enumerate(crossed))
            sign = 1
            for rows, target in zip(local_blocks, targets):
                syndrome = sum(((m & label).bit_count() & 1) << j for j, m in enumerate(rows))
                if syndrome == target:
                    sign = -sign
            weights[channel] += sign
        channels.append(weights)
        for rows, target in zip(local_blocks, targets):
            masks = [reduce(xor, (p for j, p in enumerate(local_axes) if m & (1 << j))) for m in rows]
            if g == 0:
                affine = sum(((side >> k) & 1) << j for k, j in enumerate(crossed))
                target ^= sum(((affine & m).bit_count() & 1) << j for j, m in enumerate(rows))
            for _ in range(6):
                i, j = rng.sample(range(3), 2)
                masks[i] ^= masks[j]
                target ^= ((target >> j) & 1) << i
            recipes.append((g, (tuple(masks), target)))
    rng.shuffle(recipes)
    bias = fold(channels)[side]
    return width, [r for _, r in recipes], [g for g, _ in recipes], ((1 << width) - bias) // 2


def verify_certificate(width, blocks, interface, owners):
    groups, equations = interface.groups, interface.equations
    assert sorted(j for group in groups for j in group) == list(range(len(blocks)))
    assert len({owners[g[0]] for g in groups}) == len(groups)
    assert all(len({owners[j] for j in g}) == 1 for g in groups)
    spaces = [binary_basis(m for j in g for m in blocks[j][0]) for g in groups]
    rank = len(binary_basis(m for rows, _ in blocks for m in rows))
    assert sum(map(len, spaces)) - rank == len(equations)
    for eq in equations:
        assert reduce(xor, eq) == 0
        for m, basis in zip(eq, spaces):
            coordinates(m, basis)  # raises if this physical parity is outside the group's span
    assert len(binary_basis(sum(m << (width * j) for j, m in enumerate(eq)) for eq in equations)) == len(equations)

    participating = [j for j in range(len(groups)) if any(eq[j] for eq in equations)]
    left = set(participating[::2])
    ranks = [len(binary_basis(row for j, space in enumerate(spaces) if (j in left) == side
                              for row, _ in space.values())) for side in (False, True)]
    cut_width = sum(ranks) - rank
    assert cut_width == len(binary_basis(reduce(xor, (eq[j] for j in left), 0) for eq in equations))
    return cut_width


def check(width, blocks, owners, expected, cap):
    old = count_products(width, blocks, max_states=cap, split_interfaces=False)
    fit = count_products(width, blocks, max_states=cap)
    planted = {}
    for j, owner in enumerate(owners):
        planted.setdefault(owner, []).append(j)
    hinted = count_products(width, blocks, max_states=cap, partition=planted.values())
    for result in (old, fit, hinted):
        assert result.count == (expected if result.states_needed <= cap else None)
    assert hinted.count == expected
    record = dict(width=width, expected=expected, direct_sum=old.states_needed, states=fit.states_needed,
                  visited=fit.states_visited, route=fit.route, supplied_partition=hinted.states_needed)
    if fit.interface:
        record["crossing_rank"] = len(fit.interface.equations)
        record["verified_cut_width"] = verify_certificate(width, blocks, fit.interface, owners)
    return record


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cap = 4096
    archived = []
    for pairs in (2, 4, 8, 16, 32, 64, 128):
        for touched in sorted({i for i in (2, 3, 5, 10, 11, 12, pairs) if i <= pairs}):
            for seed in (1091, 2707):
                blocks, owners, fixed, values, pin, biases = bridged_fixture(pairs, touched, seed)
                for side in (None, 0, 1):
                    mask = fixed if side is None else fixed | pin
                    value = values | (pin if side == 1 else 0)
                    n, observed = final_recipe(6 * pairs, blocks, mask, value)
                    bias = sum(biases) if side is None else biases[side]
                    record = check(n, observed, owners, ((1 << n) - bias) // 2, cap)
                    assert record["visited"] and record.get("verified_cut_width", 1) == 1
                    record.update(pairs=pairs, touched=touched, side=side, seed=seed)
                    archived.append(record)

    controls = []
    for groups in (3, 8, 16, 32, 128):
        for q in (1, 2):
            for ternary in (False, True):
                for side in range(1 << q):
                    width, blocks, owners, expected = crossing_fixture(groups, q, side, ternary, 3529)
                    record = check(width, blocks, owners, expected, cap)
                    if record["route"] == "interface":
                        assert not ternary and record["verified_cut_width"] == record["crossing_rank"] == q
                    if not ternary and groups >= 8:
                        assert record["route"] == "interface" and record["visited"] == (2 * groups + 1) << q
                    if ternary and groups >= 16:
                        assert record["visited"] == 0
                    if width <= 14:
                        assert exhaustive(width, blocks, 0, 0) == expected
                        terms = expand(blocks)
                        capped = count_anf(width, terms, max_states=cap)
                        raw = count_anf(width, terms, max_states=1 << width)
                        assert raw.count == expected
                        assert capped.count == (expected if raw.states_needed <= cap else None)
                        record["expanded_states"] = raw.states_visited
                        record["expanded_at_cap"] = capped.states_visited
                        if groups == 3 and q == 1 and side == 0:
                            certificate = count_products(width, blocks, max_states=cap).interface
                            record["observed_blocks"] = blocks
                            record["certificate_groups"] = certificate.groups
                            record["certificate_equations"] = certificate.equations
                    record.update(groups=groups, crossing_equations=q, side=side,
                                  local_blocks=3 if ternary else 2, serial_depth=groups - 1,
                                  balanced_depth=(groups - 1).bit_length())
                    controls.append(record)
    timings = {}
    for n_groups, crossing, ternary in ((8, 1, False), (128, 1, False), (128, 2, False), (128, 2, True)):
        n, blocks, owners, expected = crossing_fixture(n_groups, crossing, 0, ternary, 3529)
        planted = [[j for j, owner in enumerate(owners) if owner == g] for g in range(n_groups)]
        for mode in ("direct_sum", "discovered", "supplied"):
            fit, timing = profile(lambda: count_products(n, blocks, max_states=cap,
                                                        split_interfaces=mode != "direct_sum",
                                                        partition=planted if mode == "supplied" else None))
            if fit.count is not None:
                assert fit.count == expected
            timings[f"groups_{n_groups}_rank_{crossing}_ternary_{ternary}_{mode}"] = timing
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(dict(cap=cap, archived=archived, controls=controls,
                                          timings=timings), indent=2) + "\n")


if __name__ == "__main__":
    main()
