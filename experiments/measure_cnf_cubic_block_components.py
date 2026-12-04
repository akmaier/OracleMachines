"""Verify hidden direct sums and the effect of one cross-group parity restriction."""
from argparse import ArgumentParser
from collections import Counter
from functools import partial
from itertools import product
from pathlib import Path
from random import Random
import json

from . import cnf_cubic_block_counts as counts
from .measure_cnf_cubic_block_counts import exhaustive, expand, fixture, profile


# Reproduce the published direct-sum baseline.
count_products = partial(counts.count_products, split_interfaces=False)
count_anf = partial(counts.count_anf, split_interfaces=False)


def combine(left, right):
    a, b = left
    c, d = right
    return a * c + b * d, a * d + b * c


def reference(channels):
    serial = channels[0]
    for channel in channels[1:]:
        serial = combine(serial, channel)
    level = list(channels)
    while len(level) > 1:
        level = [combine(level[j], level[j + 1]) if j + 1 < len(level) else level[j]
                 for j in range(0, len(level), 2)]
    assert serial == level[0]
    return serial


def bridged_fixture(pairs, touched, seed):
    """Keep the original recipe identical before and after the additional physical pin."""
    rng = Random(seed)
    width = 6 * pairs
    axes = [1 << i for i in rng.sample(range(width), width)]
    # Each pair has a pin at position 6i+3. Position 1 can impose the extra relation.
    pin_rows = list(range(3, width, 6))
    free = sorted(set(range(width)) - set(pin_rows) - {1})
    for _ in range(5 * width):
        i, j = rng.sample(free, 2)
        axes[i] ^= axes[j]
    fixed = sum(axes[i] for i in pin_rows)
    values = rng.getrandbits(width) & fixed
    bridge_pin = axes[1]
    bridge_tail = 0
    for i in range(1, touched):
        bridge_tail ^= axes[6 * i + 1]

    recipes, channels = [], []
    for i in range(pairs):
        a, b, c, z, d, e = axes[6 * i:6 * i + 6]
        if i == 0:
            b ^= bridge_tail
        left, right = rng.randrange(8), rng.randrange(8)
        for rows, target in (((a, b, c), left), ((a ^ z, d, e), right)):
            # Rebase the local equations and their right-hand side together.
            rows = list(rows)
            for _ in range(6):
                j, k = rng.sample(range(3), 2)
                rows[j] ^= rows[k]
                target ^= ((target >> k) & 1) << j
            recipes.append((i, (tuple(rows), target)))

        weights = [0, 0]
        for s, u, v, w, y in product(range(2), repeat=5):
            lhs = s + 2 * u + 4 * v
            rhs = (s ^ bool(z & values)) + 2 * w + 4 * y
            parity = (lhs == left) ^ (rhs == right)
            weights[u if i < touched else 0] += 1 - 2 * parity
        channels.append(weights)
    rng.shuffle(recipes)
    return ([r for _, r in recipes], [i for i, _ in recipes], fixed, values,
            bridge_pin, reference(channels))


def compare(width, blocks, fixed, values, expected, groups, cap):
    old = count_products(width, blocks, fixed, values, max_states=cap, split_components=False)
    result = count_products(width, blocks, fixed, values, max_states=cap)
    assert {frozenset(g) for g in result.groups} == {frozenset(g) for g in groups}
    for fit in (old, result):
        assert fit.count == (expected if fit.states_needed <= cap else None)
    assert result.states_needed <= old.states_needed
    record = dict(expected=expected, groups_by_size=dict(sorted(Counter(map(len, groups)).items())),
                  rank=result.joint_rank, coupling_rank=result.coupling_rank, route=result.route,
                  needed=result.states_needed, visited=result.states_visited,
                  whole_needed=old.states_needed, whole_visited=old.states_visited)
    if 1 << (width - fixed.bit_count()) <= cap:
        assert exhaustive(width, blocks, fixed, values) == expected
        record["physical_exhaustion"] = True
    return record


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cap = 4096
    prior = []
    for size in (32, 64, 128):
        blocks, fixed, values, expected = fixture(size, 13, "matching")
        for split in (False, True):
            result = count_products(3 * size, blocks, fixed, values, max_states=cap, split_components=split)
            assert result.count == (expected if split else None)
            if split:
                assert Counter(map(len, result.groups)) == {1: size - 26, 2: 13}
            prior.append(dict(blocks=size, split=split, needed=result.states_needed,
                              visited=result.states_visited, count=result.count))

    panel = []
    for pairs in (2, 4, 8, 16, 32, 64, 128):
        for touched in sorted({i for i in (2, 3, 5, 10, 11, 12, pairs) if i <= pairs}):
            for seed in (1091, 2707):
                blocks, owners, fixed, values, pin, biases = bridged_fixture(pairs, touched, seed)
                for side in (None, 0, 1):
                    mask = fixed if side is None else fixed | pin
                    value = values | (pin if side == 1 else 0)
                    bias = sum(biases) if side is None else biases[side]
                    expected = ((1 << (6 * pairs - mask.bit_count())) - bias) // 2
                    groups = {}
                    for j, owner in enumerate(owners):
                        key = 0 if side is not None and owner < touched else owner
                        groups.setdefault(key, []).append(j)
                    record = compare(6 * pairs, blocks, mask, value, expected, groups.values(), cap)
                    record.update(pairs=pairs, touched=touched, seed=seed, pin_value=side,
                                  serial_depth=pairs - 1, balanced_depth=(pairs - 1).bit_length())
                    if pairs == 2:
                        terms = expand(blocks)
                        raw = count_anf(6 * pairs, terms, mask, value, max_states=cap)
                        assert raw.count == expected
                        record.update(raw_terms=len(terms), raw_states=raw.states_needed)
                    panel.append(record)

    timings = {}
    for pairs, touched in ((10, 2), (128, 2), (128, 12)):
        blocks, _, fixed, values, pin, biases = bridged_fixture(pairs, touched, 1091)
        for split in (False, True):
            name = f"{pairs}_pairs_{touched}_linked_components_{split}"
            result, timings[name] = profile(lambda: count_products(6 * pairs, blocks, fixed | pin, values,
                                                                    max_states=cap, split_components=split))
            if result.count is not None:
                assert result.count == ((1 << (5 * pairs - 1)) - biases[0]) // 2
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(dict(cap=cap, archived_misses=prior, panel=panel, timings=timings),
                                      indent=2) + "\n")


if __name__ == "__main__":
    main()
