"""Withhold groups and compare exact conditional counts on one- and two-crossing systems."""
from argparse import ArgumentParser
from functools import partial, reduce
from operator import xor
from pathlib import Path
from random import Random
import json

from .cnf_cubic_block_counts import (
    _excludes_short_relations, _plane_groups, _response_groups, _response_spaces, count_products as current_counter,
)
from .cnf_palette_cyclic_minor import binary_basis, coordinates
from .measure_cnf_cubic_block_counts import exhaustive, profile
from .measure_cnf_cubic_block_components import bridged_fixture
from .measure_cnf_cubic_block_interfaces import crossing_fixture, final_recipe, fold, verify_certificate
from .measure_cnf_cubic_short_relations import circuit_fixture, membership


count_products = partial(current_counter, plane_covers=False)


def encode(checks, targets, side, seed):
    """Parametrize an affine check system, scramble its physical axes and rebase each block."""
    rng = Random(seed)
    columns = [c for block in checks for c in block]
    pivots = binary_basis(columns)
    dependent = {tag.bit_length() - 1 for _, tag in pivots.values()}
    width = len(columns) - len(pivots)
    axes = [1 << i for i in rng.sample(range(width), width)]
    for _ in range(5 * width):
        i, j = rng.sample(range(width), 2)
        axes[i] ^= axes[j]
    masks = [0] * len(columns)
    free = iter(axes)
    for i, col in enumerate(columns):
        if i not in dependent:
            masks[i] = next(free)
            rep = coordinates(col, pivots)
            while rep:
                bit = rep & -rep
                masks[bit.bit_length() - 1] ^= masks[i]
                rep ^= bit
    offset = coordinates(side, pivots)
    observed = []
    for i, target in enumerate(targets):
        rows = masks[3*i:3*i + 3]
        assert len(binary_basis(rows)) == 3
        target ^= (offset >> (3*i)) & 7
        for _ in range(8):
            j, k = rng.sample(range(3), 2)
            rows[j] ^= rows[k]
            target ^= ((target >> k) & 1) << j
        observed.append((i, (tuple(rows), target)))
    rng.shuffle(observed)
    return width, [block for _, block in observed], [i for i, _ in observed]


def fixture(g, length, pattern, q, side, seed):
    """Independent signed reference in local syndrome coordinates before hiding the groups."""
    grid = pattern == "grid"
    r = 1 if grid else 2
    if grid:
        assert q == length + 1
    rng = Random(seed)
    checks, targets, channels = [], [], []
    for i in range(g):
        tables = []
        for j in range(length):
            if grid:
                # Row parity on factor b, column parity on c, and a global parity on a.
                local = (2, 1, 1 << (j + 2))
            else:
                tag = 1 << (j % q) if pattern == "covered" or j < q else 0
                local = (1, 2, tag << r)
            mask = (1 << r) - 1
            checks.append(tuple(((c & mask) << (r*i)) | ((c >> r) << (r*g)) for c in local))
            target = rng.randrange(8)
            targets.append(target)
            table = [0] * (1 << (q+r))
            for label in range(8):
                syndrome = reduce(xor, (v for k, v in enumerate(local) if label & (1 << k)), 0)
                table[syndrome] += 1 - 2 * (label == target)
            tables.append(table)
        subtotal = fold(tables)
        channels.append(subtotal[::1 << r])
    n, blocks, order = encode(checks, targets, side << (r*g), seed)
    assert n == 3*g*length - r*g - q
    expected = ((1 << n) - fold(channels)[side]) // 2
    return n, blocks, [j // length for j in order], [j % length for j in order], expected


def spaces_of(blocks):
    rows = [v for factors, _ in blocks for v in factors]
    return _response_spaces(rows, [7 << (3*j) for j in range(len(blocks))], binary_basis(rows))


def check_archives(cap, counter=count_products):
    results = Path(__file__).parent / "results"
    prior = json.loads((results / "cnf-cubic-short-relations/build.json").read_text())
    archived = json.loads((results / "cnf-cubic-block-interfaces/build.json").read_text())["archived"]

    def check(n, blocks, row):
        fit = counter(n, blocks, max_states=cap)
        assert fit.count == row["expected"] and fit.states_visited <= row["states"]

    for row in archived:
        pairs, side = row["pairs"], row["side"]
        blocks, _, fixed, values, pin, _ = bridged_fixture(pairs, row["touched"], row["seed"])
        n, blocks = final_recipe(6*pairs, blocks, fixed if side is None else fixed | pin,
                                 values | (pin if side == 1 else 0))
        check(n, blocks, row)
    for row in prior["controls"]:
        n, blocks, _, _ = crossing_fixture(row["groups"], row["q"], row["side"], row["arity"] == 3, 3529)
        check(n, blocks, row)
    for row in prior["collisions"]:
        supports = (range(row["short_support"]), range(row["groups"]))
        n, blocks, _, _ = circuit_fixture(row["groups"], 3, supports, row["side"], 8171)
        check(n, blocks, row)
    return len(archived) + len(prior["controls"]) + len(prior["collisions"])


def compare(g, length, pattern, q, side, seed, cap, timed=False):
    n, blocks, owners, columns, expected = fixture(g, length, pattern, q, side, seed)
    planted = membership(owners)
    spaces = spaces_of(blocks)
    observed, planes = _response_groups(spaces), _plane_groups(spaces)
    assert all(len(s) in (3, 7) for s in spaces)
    actions = dict(short=lambda: count_products(n, blocks, response_groups=False, max_states=cap),
                   discovered=lambda: count_products(n, blocks, max_states=cap),
                   supplied=lambda: count_products(n, blocks, partition=planted, max_states=cap))
    runs, timings = {}, {}
    for name, action in actions.items():
        if timed:
            runs[name], timings[name] = profile(action)
        else:
            runs[name] = action()
        fit = runs[name]
        assert fit.count == (expected if fit.states_needed <= cap else None)
    short, discovered, supplied = (runs[name] for name in actions)
    assert _excludes_short_relations(spaces, discovered.coupling_rank)
    assert short.three_block_scan is not None and discovered.three_block_scan is None
    result = dict(groups=g, blocks_per_group=length, pattern=pattern, crossing_rank=q,
                  side=side, seed=seed, physical_width=n, expected=expected,
                  short_states=short.states_needed, discovered_states=discovered.states_needed,
                  visited=discovered.states_visited, supplied_states=supplied.states_needed,
                  observed_groups=None if observed is None else len(observed), shared_plane_groups=len(planes),
                  distinct_response_spaces=len(set(spaces)), baseline_pair_probes=short.three_block_scan.pair_probes,
                  discovered_pair_probes=0, timings=timings)
    assert supplied.count == expected and supplied.states_needed == (1 + (2 if pattern == "grid" else 4)*g) << q
    verify_certificate(n, blocks, supplied.interface, owners)
    if pattern == "grid":
        assert len(observed) == g*length and len(planes) == 1
        assert short.states_needed == discovered.states_needed == 1 << (g + q)
        column_fit = count_products(n, blocks, partition=membership(columns), max_states=cap)
        # Column routing may keep the whole-system counter when it is cheaper.
        assert column_fit.count == (expected if column_fit.states_needed <= cap else None)
        result["supplied_column_states"] = column_fit.states_needed
    else:
        assert short.states_needed == 1 << (2*g + q)
        assert discovered.count == expected and discovered.states_visited == supplied.states_visited
        assert planes == planted and discovered.interface.groups == planted
        assert verify_certificate(n, blocks, discovered.interface, owners) == q
        if pattern == "covered" and q == 2:
            assert len(observed) == 2*g
        else:
            assert observed == planted
    if timed:
        proposal, timings["identify_planes_only"] = profile(lambda: _plane_groups(spaces_of(blocks)))
        assert proposal == planted
        _, timings["check_certificate"] = profile(lambda: verify_certificate(n, blocks, discovered.interface, owners))
    return result


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cap = 4096
    positive = []
    for g, length in ((4, 4), (4, 16), (16, 4), (16, 16), (32, 32)):
        for pattern in ("exposed", "covered"):
            for q in (1, 2):
                # Re-encode small cases twice. At the largest size check one side of each system.
                for seed in ((3023, 5119) if g*length <= 64 else (3023,)):
                    for side in (range(1 << q) if g < 32 else (0,)):
                        timed = (g, pattern, q, side) == (32, "covered", 2, 0)
                        positive.append(compare(g, length, pattern, q, side, seed, cap, timed))
    grids = [compare(g, 4, "grid", 5, side, 3023, cap) for g in (4, 8, 16, 32) for side in (0, 9)]
    small = 0
    for pattern, q in (("exposed", 1), ("covered", 2), ("grid", 3)):
        for side in range(1 << q):
            n, blocks, _, _, expected = fixture(2, 2, pattern, q, side, 5119)
            assert exhaustive(n, blocks, 0, 0) == expected == count_products(n, blocks).count
            small += 1

    # Two distinct observed planes inside one 3-dimensional block give a genuine ambiguous input.
    checks = [(1, 2, 0)] * 2 + [(2, 4, 0)] * 2 + [(1, 2, 4)]
    n, blocks, _ = encode(checks, [3, 4, 5, 6, 7], 1, 3023)
    spaces = spaces_of(blocks)
    assert _response_groups(spaces) is None and len(_plane_groups(spaces)) == 1
    ambiguous = exhaustive(n, blocks, 0, 0)
    assert count_products(n, blocks, max_states=cap).count == ambiguous

    lines = []
    for length in (4, 8, 16, 32):
        n, blocks, owners, expected = circuit_fixture(length, length, (range(length),), 0, 8369)
        fit = count_products(n, blocks, max_states=cap)
        assert fit.count == expected and fit.interface.groups == membership(owners)
        lines.append(dict(groups=length, blocks=length**2, states=fit.states_visited))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(dict(cap=cap, positive=positive, grids=grids,
                                          exhaustive_cases=small, ambiguous_count=ambiguous,
                                          earlier_line_cases=lines, archived_counts_checked=check_archives(cap)),
                                      indent=2) + "\n")


if __name__ == "__main__":
    main()
