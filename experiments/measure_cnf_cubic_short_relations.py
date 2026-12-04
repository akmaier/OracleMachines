"""Compare pairwise and support-three discovery against signed local reference counts."""
from argparse import ArgumentParser
from functools import reduce
from math import comb
from operator import xor
from pathlib import Path
from random import Random
import json

from .cnf_cubic_block_counts import _relations, _span, count_products
from .cnf_palette_cyclic_minor import binary_basis
from .measure_cnf_cubic_block_counts import exhaustive, profile
from .measure_cnf_cubic_block_components import bridged_fixture
from .measure_cnf_cubic_block_interfaces import crossing_fixture, final_recipe, fold, verify_certificate


def circuit_fixture(groups, length, supports, side, seed):
    """Each group's first factors form one length-L circuit. Its other factors are private."""
    rng = Random(seed)
    local_width = 3 * length - 1
    q = len(supports)
    width = groups * local_width - q
    axes = [1 << i for i in rng.sample(range(width), width)]
    for _ in range(5 * width):
        i, j = rng.sample(range(width), 2)
        axes[i] ^= axes[j]
    physical = iter(axes)
    crossed = [length - 1 + k for k in range(q)]
    labels = [[0 if g == 0 and j in crossed else next(physical)
               for j in range(local_width)] for g in range(groups)]
    for j, support in zip(crossed, supports):
        assert 0 in support
        labels[0][j] = reduce(xor, (labels[g][j] for g in support if g), 0)

    recipes, channels = [], []
    for g, local in enumerate(labels):
        required = [rng.randrange(8) for _ in range(length)]
        active = sum(1 << k for k, support in enumerate(supports) if g in support)
        weights = [0] * (1 << q)
        for channel in range(1 << q):
            if channel & ~active:
                continue
            tables = []
            for j, target in enumerate(required):
                by_first = [0, 0]
                for label in range(8):
                    if j or ((label >> 1) & active) == channel:
                        by_first[label & 1] += 1 - 2 * (label == target)
                tables.append(by_first)
            # The first-factor values of every group have even parity.
            weights[channel] = fold(tables)[0]
        channels.append(weights)
        first = local[:length - 1]
        first.append(reduce(xor, first))
        for j, (a, target) in enumerate(zip(first, required)):
            offset = length - 1 + 2 * j
            rows = [a, local[offset], local[offset + 1]]
            if g == 0 and j == 0:
                target ^= side << 1
            for _ in range(6):
                i, k = rng.sample(range(3), 2)
                rows[i] ^= rows[k]
                target ^= ((target >> k) & 1) << i
            recipes.append((g, (tuple(rows), target)))
    rng.shuffle(recipes)
    expected = ((1 << width) - fold(channels)[side]) // 2
    return width, [r for _, r in recipes], [g for g, _ in recipes], expected


def membership(owners):
    groups = {}
    for j, owner in enumerate(owners):
        groups.setdefault(owner, []).append(j)
    return tuple(tuple(g) for g in groups.values())


def response_partition(blocks):
    """Control for the growing-circuit family on its final independent factor rows."""
    rows = [row for factors, _ in blocks for row in factors]
    # Column j records which fundamental relations use coefficient position j.
    columns = [0] * len(rows)
    for k, relation in enumerate(_relations(rows, binary_basis(rows))):
        while relation:
            bit = relation & -relation
            columns[bit.bit_length() - 1] |= 1 << k
            relation ^= bit
    spaces = []
    start = 0
    for factors, _ in blocks:
        end = start + len(factors)
        basis = [v for v, _ in binary_basis(columns[start:end]).values()]
        spaces.append(set(_span(basis)) - {0})
        start = end
    seeds = set().union(*(s for s in spaces if len(s) == 1))
    owner = []
    for space in spaces:
        choices = space & seeds
        if len(choices) != 1:
            return None
        owner.append(next(iter(choices)))
    return membership(owner)


def comparison(width, blocks, owners, expected, cap, scanned_owners=None):
    planted = membership(owners)
    old = count_products(width, blocks, max_states=cap, three_block_relations=False)
    fit = count_products(width, blocks, max_states=cap)
    hinted = count_products(width, blocks, max_states=cap, partition=planted)
    for result in (old, fit, hinted):
        assert result.count == (expected if result.states_needed <= cap else None)
    assert hinted.count == expected and fit.states_needed <= old.states_needed
    record = dict(width=width, expected=expected, states=fit.states_needed, visited=fit.states_visited,
                  pairwise=old.states_needed, supplied=hinted.states_needed)
    scan = fit.three_block_scan
    if scan is not None:
        record.update(candidate_sizes=sorted(map(len, scan.groups)), participating=scan.participating_occurrences,
                      distinct=scan.distinct_parities, probes=scan.pair_probes, bridging_triples=scan.bridging_triples)
        if scanned_owners is not None:
            assert set(scan.groups) == set(membership(scanned_owners))
        if fit.interface and fit.interface.groups == scan.groups:
            assert verify_certificate(width, blocks, fit.interface, scanned_owners or owners) <= len(fit.interface.equations)
            record["crossing_rank"] = len(fit.interface.equations)
    return record


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cap = 4096
    previous = Path(__file__).parent / "results/cnf-cubic-block-interfaces/build.json"
    archive = json.loads(previous.read_text())
    preserved = 0
    for r in archive["archived"]:
        pairs, side = r["pairs"], r["side"]
        blocks, _, fixed, values, pin, _ = bridged_fixture(pairs, r["touched"], r["seed"])
        width, blocks = final_recipe(6 * pairs, blocks, fixed if side is None else fixed | pin,
                                     values | (pin if side == 1 else 0))
        fit = count_products(width, blocks, max_states=cap)
        assert fit.count == r["expected"] and fit.states_needed <= r["states"]
        preserved += 1
    controls = []
    for r in archive["controls"]:
        groups, q, side = r["groups"], r["crossing_equations"], r["side"]
        ternary = r["local_blocks"] == 3
        n, blocks, owners, expected = crossing_fixture(groups, q, side, ternary, 3529)
        candidate = ([0] * len(owners) if groups == 3 else owners) if ternary else None
        out = comparison(n, blocks, owners, expected, cap, candidate)
        assert out["expected"] == r["expected"] and out["pairwise"] == r["states"] and out["visited"]
        out.update(groups=groups, q=q, side=side, arity=r["local_blocks"])
        controls.append(out)

    collisions = []
    for groups in (8, 16, 32, 128):
        for touched in (3, 4):
            for side in range(4):
                n, blocks, owners, expected = circuit_fixture(groups, 3, (range(touched), range(groups)), side, 8171)
                candidate = [0 if touched == 3 and j < 3 else j for j in owners]
                out = comparison(n, blocks, owners, expected, cap, candidate)
                assert out["visited"] and out["crossing_rank"] == (1 if touched == 3 else 2)
                out.update(groups=groups, short_support=touched, side=side)
                collisions.append(out)

    growing = []
    for length in (4, 8, 16, 32):
        n, blocks, owners, expected = circuit_fixture(length, length, (range(length),), 0, 8369)
        out = comparison(n, blocks, owners, expected, cap, range(len(blocks)))
        assert out["bridging_triples"] == 0 and out["states"] == 1 << (length + 1)
        assert out["supplied"] == 2 * (1 + 2 * length)
        recovered, search_profile = profile(lambda: response_partition(blocks))
        assert recovered == membership(owners)
        fit = count_products(n, blocks, partition=recovered, max_states=cap)
        assert fit.count == expected and fit.states_visited == out["supplied"]
        out["response_line_states"] = fit.states_visited
        out["response_line_discovery"] = search_profile
        out.update(arity=length, groups=length, serial_depth=length - 1, balanced_depth=(length - 1).bit_length())
        growing.append(out)

    # Check the general circuit generator against every physical completion on small inputs.
    for length in (2, 3):
        for side in range(4):
            n, blocks, _, expected = circuit_fixture(2, length, (range(2), range(2)), side, 8369)
            assert exhaustive(n, blocks, 0, 0) == expected

    timings = {}
    for groups, q in ((16, 1), (128, 1), (128, 2)):
        n, blocks, owners, expected = crossing_fixture(groups, q, 0, True, 3529)
        planted = membership(owners)
        for mode in ("pairwise", "three", "supplied"):
            result, measured = profile(lambda: count_products(n, blocks, max_states=cap,
                                                             three_block_relations=mode != "pairwise",
                                                             partition=planted if mode == "supplied" else None))
            if result.count is not None:
                assert result.count == expected
            if result.three_block_scan:
                measured["pair_probes"] = result.three_block_scan.pair_probes
                measured["unfiltered_distinct_pair_bound"] = comb(7 * len(blocks), 2)
            timings[f"groups_{groups}_rank_{q}_{mode}"] = measured
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(dict(cap=cap, archived_queries_verified=preserved, controls=controls,
                                          collisions=collisions, growing=growing, timings=timings), indent=2) + "\n")


if __name__ == "__main__":
    main()
