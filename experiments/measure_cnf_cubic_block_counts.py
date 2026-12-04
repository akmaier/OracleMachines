"""Replay rank-sensitive counting against exhaustive labels and a hidden-star identity."""
from argparse import ArgumentParser
from dataclasses import asdict
from functools import partial
from math import prod
from pathlib import Path
from random import Random
from time import perf_counter
import json
import tracemalloc

from . import cnf_cubic_block_counts as counts
from . import cnf_palette_trace_pairs as pairs


# Freeze the original whole-system baseline for the published shared-parity panel.
count_products = partial(counts.count_products, split_components=False, split_interfaces=False)
count_anf = partial(counts.count_anf, split_components=False, split_interfaces=False)


def fixture(block_count, coupled, shape):
    """Transport a star or a matching, keeping the pinned coordinates physical."""
    width = 3 * block_count
    rng = Random(40000 + width + coupled)
    perm = rng.sample(range(width), width)
    axes = [1 << i for i in perm]
    if shape == "matching":
        anchors = {2 * j + 1: 2 * j for j in range(coupled)}
    else:
        anchors = {j + 1: 0 for j in range(coupled)}
    pin_indices = [3 * i for i in anchors]
    free = sorted(set(range(width)) - set(pin_indices))
    for _ in range(5 * width):
        i, j = rng.sample(free, 2)
        axes[i] ^= axes[j]
    fixed = sum(axes[i] for i in pin_indices)
    values = rng.getrandbits(width) & fixed
    factors = []
    grouped = {**{a: a for a in anchors.values()}, **anchors}
    bias = {a: [1, 1] for a in anchors.values()}
    for i in range(block_count):
        a, b, c = axes[3 * i:3 * i + 3]
        required = rng.randrange(8)
        if i in grouped:
            anchor = grouped[i]
            offset = int(bool(a & values)) if i in anchors else 0
            for common in (0, 1):
                bias[anchor][common] *= 2 if (common ^ offset) == (required & 1) else 4
            if i in anchors:
                a ^= axes[3 * anchor]
        order = rng.sample(range(3), 3)
        masks = tuple((a, b, c)[j] for j in order)
        target = sum(((required >> j) & 1) << index for index, j in enumerate(order))
        factors.append((masks, target))
    rng.shuffle(factors)
    bias_sum = prod(sum(pair) for pair in bias.values()) * 6 ** (block_count - len(grouped))
    expected = ((1 << (width - coupled)) - bias_sum) // 2
    return factors, fixed, values, expected


def expand(blocks):
    """Independently expand indicators in the Boolean polynomial ring."""
    result = set()
    for masks, target in blocks:
        terms = {0}
        for i, mask in enumerate(masks):
            expanded = set() if target & (1 << i) else terms.copy()
            while mask:
                bit = mask & -mask
                for t in terms:
                    expanded.symmetric_difference_update((t | bit,))
                mask ^= bit
            terms = expanded
        result ^= terms
    return sorted(result)


def exhaustive(width, blocks, fixed, values):
    free = [1 << i for i in range(width) if not fixed & (1 << i)]
    label = values
    count = 0
    for j in range(1 << len(free)):
        if j:
            label ^= free[(j & -j).bit_length() - 1]
        parity = 0
        for rows, target in blocks:
            actual = sum(((label & row).bit_count() & 1) << i for i, row in enumerate(rows))
            parity ^= actual == target
        count += parity
    return count


def profile(action):
    start = perf_counter()
    result = action()
    seconds = perf_counter() - start
    tracemalloc.start()
    try:
        assert action() == result
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return result, dict(seconds=round(seconds, 6), peak_python_bytes=peak)


def random_checks():
    rng = Random(880124)
    routes = {}
    for _ in range(1000):
        width = rng.randrange(3, 10)
        blocks = []
        for _ in range(rng.randrange(1, 12)):
            rows = tuple(rng.getrandbits(width) for _ in range(rng.randrange(1, 4)))
            blocks.append((rows, rng.randrange(1 << len(rows))))
        fixed = rng.getrandbits(width)
        values = fixed & rng.getrandbits(width)
        expected = exhaustive(width, blocks, fixed, values)
        result = count_products(width, blocks, fixed, values)
        assert result.count == expected
        assert count_anf(width, expand(blocks), fixed, values).count == expected
        routes[result.route] = routes.get(result.route, 0) + 1
    return routes


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    budget = 4096
    cases = []
    for size in (2, 4, 8, 16, 32, 64, 128):
        scales = sorted({i for i in (0, 1, 2, 4, 8, 12, 13, size - 1) if i < size})
        shapes = [("star", h) for h in scales]
        shapes += [("matching", h) for h in scales if 2 <= h <= size // 2]
        for shape, h in shapes:
            width = 3 * size
            blocks, fixed, values, expected = fixture(size, h, shape)
            counted = count_products(width, blocks, fixed, values, max_states=budget)
            assert counted.coupling_rank == h
            rank_only = count_products(width, blocks, fixed, values, max_states=budget,
                                       split_shared=False)
            assert rank_only.count == (expected if (1 << h) <= budget else None)
            assert counted.count == (expected if shape == "star" or (1 << h) <= budget else None)
            if shape == "star" and h >= 2:
                assert counted.route == "shared_parity" and counted.states_visited == 2
            if shape == "matching":
                assert counted.separator is None
            labels = 1 << (width - h)
            record = dict(shape=shape, blocks=size, pinned=h, expected=expected, recipe=asdict(counted),
                          rank_only_states=rank_only.states_visited,
                          physical_labels=labels, exhaustive_ran=labels <= budget)
            record["recipe"].pop("groups")
            record["recipe"].pop("interface")
            record["recipe"].pop("three_block_scan")
            if labels <= budget:
                assert exhaustive(width, blocks, fixed, values) == expected

            if size <= 4:
                terms = expand(blocks)
                bare = count_anf(width, terms, fixed, values, max_states=budget)
                assert bare.count == expected
                record.update(anf_terms=len(terms), from_anf=asdict(bare))
                record["from_anf"].pop("groups")
                record["from_anf"].pop("interface")
                record["from_anf"].pop("three_block_scan")
                if size == 2:
                    recovered = pairs.factor_binary_pair(width, terms)
                    assert recovered is not None
                    assert count_products(width, recovered.products, fixed, values).count == expected
                    old_count, witness = recovered.completion(fixed, values)
                    assert old_count == expected and witness & fixed == values
                    assert sum((m & witness) == m for m in terms) % 2 == 1
                    record["withheld_pair_recovered"] = True
            cases.append(record)

    # Identical input and identical state cap for the timing comparison.
    blocks, fixed, values, expected = fixture(4, 2, "star")
    terms = expand(blocks)
    measured = {}
    for name, action in (
        ("recipe", lambda: count_products(12, blocks, fixed, values, max_states=budget).count),
        ("recipe_rank_only", lambda: count_products(12, blocks, fixed, values, max_states=budget,
                                                     split_shared=False).count),
        ("exhaustive_recipe", lambda: exhaustive(12, blocks, fixed, values)),
        ("expanded_anf", lambda: count_anf(12, terms, fixed, values, max_states=budget).count),
    ):
        value, measured[name] = profile(action)
        assert value == expected
    blocks, fixed, values, expected = fixture(2, 1, "star")
    terms = expand(blocks)

    def recover_then_count():
        pairs.simple_tops.cache_clear()
        pairs._affine_flats.cache_clear()
        recovered = pairs.factor_binary_pair(6, terms)
        return count_products(6, recovered.products, fixed, values, max_states=budget).count

    raw_profile = {}
    for name, action in (
        ("recover_then_count", recover_then_count),
        ("expanded_anf", lambda: count_anf(6, terms, fixed, values, max_states=budget).count),
    ):
        value, raw_profile[name] = profile(action)
        assert value == expected

    blocks, fixed, values, expected = fixture(128, 127, "star")
    value, wide_profile = profile(lambda: count_products(384, blocks, fixed, values, max_states=budget).count)
    assert value == expected
    result = dict(state_cap=budget, cases=cases, random_query_routes=random_checks(),
                  profile_4_blocks_2_pins=measured, profile_2_blocks_1_pin_from_anf=raw_profile,
                  profile_128_blocks_127_pins=wide_profile)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
