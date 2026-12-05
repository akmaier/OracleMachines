"""Measure compact fivefold recovery and classify ties outside the pure family."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import combinations, product
import json
from math import comb
from pathlib import Path
from random import Random
from time import perf_counter
from unittest.mock import patch

from .cnf_cubic_cross_components import Work, _LimitReached, component_charts
from .cnf_cubic_fivefold_moment import (
    expand_orientations, fivefold_depth, is_layered_band, layered_moment, marked_moment,
    moment_from_slice, moment_orientations, reference_moment,
)
from .cnf_cubic_marked_decoder import zero_slice
from .cnf_cubic_pair_mark_decoder import (
    pair_letters, recover_pair_mark_cycle, recover_pair_mark_moment,
    recover_pair_mark_slice, reverse_complement,
)
from .cnf_cubic_pair_run_lengths import marked_runs, suffix_from_runs
from .cnf_cubic_pair_trace_rows import RunTraceRows, band_from_cycle, moment_from_cycle, quartic_at_two
from .cnf_cubic_tile_words import tile_word
from .measure_cnf_cubic_cross_components import geometry
from .measure_cnf_cubic_marked_cycles import phase_mask
from .measure_cnf_cubic_marked_decoder import raw_profile_case
from .measure_cnf_cubic_pair_fibers import scan_seed_diagonal
from .measure_cnf_cubic_pair_interleavings import interleave
from .measure_cnf_cubic_pair_mark_decoder import band_from_word, layered_word
from .measure_cnf_cubic_pair_trace_rows import inventory_of


def canonical(word):
    return min(word, reverse_complement(word))


def recursive_band(depth, seam):
    """Build the input from the lag reduction at each level, independently of v5."""
    crossings = [0]
    for _ in range(depth):
        size = len(crossings)
        crossings = [0] + [5*crossings[h % size]+2 if h % size else 1 for h in range(1, 5*size)]
    n = len(crossings)
    band = []
    for h, before in enumerate(crossings):
        after = crossings[(h+1) % n]
        band.append(4*seam*(1-n+before+after))
        if h+1 < n:
            band.append(-4*seam*(2*after+1))
    return tuple(band)


def compact_enumeration(band, target, work):
    """Give the baseline the same recognizer, closed form and uniqueness theorem."""
    n = (len(band)+1)//2
    depth = fivefold_depth(n, work)
    assert is_layered_band(band, n, depth, work) is not None
    work.charge(7*9+8)
    delta, rem = divmod(target-reference_moment(depth, n), 64*(n//5))
    assert not rem
    weights = {}
    place = 5
    for j in range(1, depth):
        work.charge(8)
        weights[j] = (2*(n//5)*(1-8*(depth-1-j))-1)*(place//5), (place-1)//4, place
        place *= 5
    visited = 0

    def visit(signs, prefix, value):
        nonlocal visited
        work.charge(2)
        j = len(signs)
        if j == depth:
            visited += 1
            return signs if value == delta else None
        factor, positive, place = weights[j]
        for sign in (1, -1):
            work.charge(8+j)
            result = visit(signs+(sign,), prefix+sign*place, value+factor*(sign*prefix-positive))
            if result is not None:
                return result
        return None

    found = visit((1,), 1, 0)
    return expand_orientations(found, work), visited


def recovery_trials():
    rows = []
    rng = Random(251205)
    for depth in range(1, 9):
        signs = (1,) + tuple(rng.choice((1, -1)) for _ in range(depth-1))
        n = 5**depth
        seam = (-1)**depth
        band = recursive_band(depth, seam)
        expected = layered_word(signs)
        source = Work(None)
        scalar = layered_moment(signs, source)
        if depth <= 4:
            assert band == band_from_word(expected, seam, Work(None))
            assert scalar == marked_moment(expected, Work(None))
        fast = Work(None)
        start = perf_counter()
        answer = recover_pair_mark_moment(band, scalar, fast)
        elapsed = perf_counter()-start
        assert (answer.sign, answer.representatives) == (seam, (expected,))
        baseline = Work(fast.steps)
        # The existing recursive diagonal decoder receives the identical inputs,
        # including the centered scalar, and must produce the same explicit output.
        with patch('experiments.cnf_cubic_pair_mark_decoder.is_layered_band', return_value=None):
            try:
                assert recover_pair_mark_moment(band, scalar, baseline) == answer
                completed = True
            except _LimitReached:
                completed = False
        compact = Work(None)
        compact_answer, visited = compact_enumeration(band, scalar, compact)
        assert compact_answer == expected
        rows.append(dict(depth=depth, pairs=n, seam=seam, diagonal_orbits=2**(depth-1),
                         compact_baseline_steps=compact.steps, compact_baseline_leaves=visited,
                         compact_baseline_fits_cap=compact.steps <= fast.steps,
                         band_entries=len(band), output_words=1, output_letters=n-1,
                         scalar_bits=scalar.bit_length(), compact_source_steps=source.steps,
                         shared_cap=fast.steps, baseline_steps=baseline.steps, baseline_complete=completed,
                         recovery_seconds=elapsed))
    return rows


def compact_trials():
    result = []
    for depth in (8, 16, 32, 64):
        signs = tuple(-1 if i % 3 == 2 else 1 for i in range(depth))
        source, decoder = Work(None), Work(None)
        value = layered_moment(signs, source)
        start = perf_counter()
        assert moment_orientations(depth, value, decoder) == signs
        result.append(dict(depth=depth, pairs=str(5**depth), scalar_bits=value.bit_length(),
                           packed_register_bits=77*(8*(2*5**depth).bit_length()+11),
                           source_steps=source.steps, decoder_steps=decoder.steps,
                           decoder_seconds=perf_counter()-start))
    return result


def exact_row(word, order):
    runs = marked_runs(word)
    if order > len(runs)//2:
        return {}
    chart = RunTraceRows.for_inventory(inventory_of(runs), order)
    return chart.unpack(chart.trace(runs))[order]


def differing_taylor_term(left, right):
    delta = {i: left.get(i, 0)-right.get(i, 0) for i in left.keys() | right.keys()}
    if not any(delta.values()):
        return None
    for degree in range(max(delta)+1):
        value = sum(c*comb(i, degree) for i, c in delta.items())
        if value:
            return [degree, value]
    raise AssertionError('nonzero polynomial has zero Taylor expansion')


def ambiguous_roots():
    """Enumerate all small root bands and the full fibers of archived witnesses."""
    roots = set()
    for n in range(2, 15):
        groups = defaultdict(list)
        for word in product((0, 1), repeat=n-1):
            if word == canonical(word):
                groups[band_from_word(word, 1, Work(None))].append(word)
        roots.update(tuple(sorted(group)) for group in groups.values() if len(group) > 1)
    results = Path(__file__).parent/'results'
    seeds = set()
    census = json.loads((results/'cnf-cubic-pair-continuation/census.json').read_text())
    for row in census:
        seeds.update(tuple(map(int, group[0])) for group in row['collision_classes'])
    inventory = json.loads((results/'cnf-cubic-pair-rows/inventories.json').read_text())
    for row in inventory['rows']:
        if row['pairs'] <= 32:
            for a, b in row['witnesses'].values():
                seeds.update((suffix_from_runs(a), suffix_from_runs(b)))
    for seed in sorted(seeds):
        words = []
        scan_seed_diagonal(seed, Work(None), lambda w: words.append(canonical(w)))
        if len(words) > 1:
            roots.add(tuple(sorted(words)))
    return sorted(roots, key=lambda group: (len(group[0]), group))


def classify_lift(roots, depth, counters, ties):
    # The five-copy closure theorem supplies the full list at each lift.
    # Retain the root and orientations so every scalar tie is reproducible.
    current = {word: (i, ()) for i, word in enumerate(roots)}
    for _ in range(depth):
        following = {}
        for word, (i, history) in current.items():
            for orientation, coarse in ((1, (0, 1, 1, 0)), (-1, (1, 0, 0, 1))):
                lifted = canonical(interleave(word, coarse))
                following.setdefault(lifted, (i, history+(orientation,)))
        current = following
    centered, fixed = {}, {}
    for word in current:
        centered[word] = marked_moment(word, Work(None))
        fixed[word] = quartic_at_two(marked_runs(word), Work(None))
    counters['bands'] += 1
    counters['lifted_orbits'] += len(current)
    for a, b in combinations(current, 2):
        cross = current[a][0] != current[b][0]
        counters['cross_root_pairs' if cross else 'same_root_pairs'] += 1
        same_h, same_fixed = centered[a] == centered[b], fixed[a] == fixed[b]
        if not (same_h or same_fixed):
            continue
        if same_h:
            counters['centered_ties'] += 1
            counters['centered_cross_root_ties'] += int(cross)
        if same_fixed:
            counters['at_two_ties'] += 1
            counters['at_two_cross_root_ties'] += int(cross)
        row_a, row_b = exact_row(a, 2), exact_row(b, 2)
        assert centered[a] == sum(c*comb(i, 8) for i, c in row_a.items())
        assert fixed[b] == sum(c*2**i for i, c in row_b.items())
        first = differing_taylor_term(row_a, row_b)
        if first:
            label = 'quartic_separates'
            counters['centered_ties_split_by_quartic'] += int(same_h)
            counters['at_two_ties_split_by_quartic'] += int(same_fixed)
            order = 2
        else:
            assert same_h and same_fixed
            # Compare increasingly high actual rows, even across inventories.
            limit = max(len(marked_runs(a)), len(marked_runs(b)))//2
            label, order = 'full_tie', None
            for order_test in range(3, limit+1):
                first = differing_taylor_term(exact_row(a, order_test), exact_row(b, order_test))
                if first:
                    label, order = 'higher_row_separates', order_test
                    break
            counters[label] += 1
        ties.append(dict(root_words=[''.join(map(str, w)) for w in roots],
                         paths=[current[a], current[b]], depth=depth, cross_root=cross,
                         classification=label, centered_values=[centered[a], centered[b]],
                         at_two_values=[str(fixed[a]), str(fixed[b])],
                         first_differing_row=order, first_taylor_term=first))


def composite_trials():
    roots = ambiguous_roots()
    hist = Counter(len(group[0])+1 for group in roots)
    result = []
    for depth in (1, 2, 3):
        if depth == 1:
            inputs = roots
        else:
            # One full ambiguous fiber at each small root size.
            sizes = sorted(n for n in hist if n <= 14)
            inputs = [next(g for g in roots if len(g[0])+1 == n) for n in sizes]
        counts = Counter(dict.fromkeys((
            'bands', 'lifted_orbits', 'cross_root_pairs', 'same_root_pairs', 'centered_ties',
            'centered_cross_root_ties', 'at_two_ties', 'at_two_cross_root_ties',
            'centered_ties_split_by_quartic', 'at_two_ties_split_by_quartic',
            'full_tie', 'higher_row_separates',
        ), 0))
        ties = []
        for group in inputs:
            classify_lift(group, depth, counts, ties)
        result.append(dict(depth=depth, comparison_counts=dict(sorted(counts.items())), scalar_ties=ties))
    return dict(root_bands_by_size=dict(sorted(hist.items())), lifts=result)


def precision_obstructions():
    rows = []
    for k in (0, 2, 4, 6, 8):
        length = 2**k
        fine = tuple(j.bit_count() % 2 for j in range(length))
        a, b = [interleave(fine, coarse) for coarse in ((0, 1, 1, 0), (1, 0, 0, 1))]
        assert canonical(a) != canonical(b)
        assert band_from_word(a, 1, Work(None)) == band_from_word(b, 1, Work(None))
        first = differing_taylor_term(exact_row(a, 2), exact_row(b, 2))
        expected = 8*(2*length+2)*(2*length+1)*2**(k*(k+1)//2)
        assert first == [k+6, expected]
        old = [quartic_at_two(marked_runs(w), Work(None)) for w in (a, b)]
        centered = [marked_moment(w, Work(None)) for w in (a, b)]
        assert old[0] != old[1]
        rows.append(dict(substitution_rounds=k, pairs=len(a)+1, guaranteed_equal_all_row_jet_through=k,
                         first_differing_quartic_coefficient=first, centered_equal=centered[0]==centered[1],
                         at_two_equal=False))
    return rows


def cross_root_obstructions():
    """Follow two distinct fine profiles through the same coarse choices."""
    rows = []
    for k in (2, 4, 6, 8):
        fine = tuple(j.bit_count() % 2 for j in range(2**k))
        a = fine
        b = reverse_complement(fine)
        # Compare every centered coefficient through u-degree k at each
        # lift, using a common carry-free two-variable truncated chart.
        largest = 125*(len(fine)+1)
        digit = (k+1)*((2*largest).bit_length()+2)+4
        tau = 1 << digit
        u = tau**(k+1)
        mask = (1 << (digit*(k+1)**2))-1
        p = (1+u, u*tau, 0, 1)
        q = (1+u, 0, u*tau, 1)

        def multiply(left, right):
            x, y, z, t = left
            e, f, g, h = right
            return tuple(v & mask for v in (x*e+y*g, x*f+y*h, z*e+t*g, z*f+t*h))

        mark, upper, lower = [multiply(x, y) for x, y in ((q, p), (p, p), (q, q))]
        left, right = upper, lower
        for _ in range(k):
            left, right = multiply(left, right), multiply(right, left)
        assert left == right
        chart_a, chart_b = [[multiply(block, root) for block in (mark, upper, lower)] for root in (left, right)]
        path = []
        for depth in (1, 2, 3):
            values = []
            children = []
            for coarse in ((0, 1, 1, 0), (1, 0, 0, 1)):
                pair = (interleave(a, coarse), interleave(b, coarse))
                children.append(pair)
                values.append(tuple(quartic_at_two(marked_runs(w), Work(None)) for w in pair))
            assert values[0][0]-values[1][0] != values[0][1]-values[1][1]
            choice = next(i for i, (x, y) in enumerate(values) if x != y)
            path.append(choice)
            a, b = children[choice]
            assert canonical(a) != canonical(b)
            assert band_from_word(a, 1, Work(None)) == band_from_word(b, 1, Work(None))
            for chart in (chart_a, chart_b):
                m, x, y = chart
                if choice:
                    x, y = y, x
                common = multiply(multiply(x, y), multiply(y, x))
                chart[:] = [multiply(block, common) for block in chart]
            assert chart_a == chart_b
            rows.append(dict(rounds=k, fivefold_depth=depth, pairs=len(a)+1,
                             shared_coarse_choices=list(path), all_centered_rows_agree_through=k,
                             at_two_difference_bits=abs(values[choice][0]-values[choice][1]).bit_length()))
    return rows


def measure_cycle_then_decode(cycle, work):
    sites = len(cycle)
    work.charge(6*sites)
    assert all(type(v) is int and 0 <= v < 4 and (v ^ cycle[i-1]) & 2 for i, v in enumerate(cycle))
    band = band_from_cycle(cycle, work)
    work.charge(len(band))
    total = sum(band)
    assert abs(total) == 4*((sites//8)**2-1)
    seam = -1 if total > 0 else 1
    scalar = moment_from_cycle(cycle, seam, work)
    return recover_pair_mark_moment(band, scalar, work)


def ordered_cycle_trials():
    rows = []
    rng = Random(55129)
    for depth in (3, 5, 7):
        signs = (1,) + tuple(rng.choice((1, -1)) for _ in range(depth-1))
        expected = layered_word(signs)
        sites = 8*5**depth
        cycle = tuple((v ^ bit) | (2*(j % 2)) for v in pair_letters(expected)
                      for j, bit in enumerate((0, 1, 1, 0)))
        cut = rng.randrange(sites)
        observed = tuple(reversed(cycle[cut:]+cycle[:cut]))
        direct = Work(None)
        begin = perf_counter()
        answer = recover_pair_mark_cycle(observed, direct, centered=True)
        elapsed = perf_counter()-begin
        assert (answer.sign, answer.representatives) == (-1, (expected,))
        baseline = Work(direct.steps)
        try:
            assert measure_cycle_then_decode(observed, baseline) == answer
            finished = True
        except _LimitReached:
            finished = False
        rows.append(dict(depth=depth, sites=sites, pairs=sites//8, cut=cut, reversed=True,
                         shared_cap=direct.steps, direct_seconds=elapsed, measured_layers_finished=finished,
                         measured_layers_steps=baseline.steps))
    return rows


def renamed_trial(seed, sign, invert):
    """Withhold the word, labeled shores, circular order, seam and vertex names."""
    signs = (1, -1)
    word = layered_word(signs)
    seam = int(sign < 0)
    bits = tuple(v ^ b for v in pair_letters(word) for b in (0, seam, 1, 1-seam))
    sites = len(bits)
    names = Random(seed).sample(range(sites), sites)
    neighbors = [0]*sites
    for a, b in geometry(sites//2, 'long cycle'):
        i, j = names[a], names[b]
        neighbors[i] |= 1 << j
        neighbors[j] |= 1 << i
    if invert:
        mask = (1 << sites)-1
        neighbors = [row ^ mask ^ (1 << j) for j, row in enumerate(neighbors)]
    phase = phase_mask(bits)
    mapped = sum(((phase >> i) & 1) << v for i, v in enumerate(names))
    start = perf_counter()
    chart, = [c for _, c in component_charts(neighbors, mapped) if c]
    cycle = chart[2][0][0][1]
    recognized = perf_counter()
    solve = Work(None)
    answer = recover_pair_mark_cycle(cycle, solve, centered=True)
    acquired = perf_counter()
    assert (answer.sign, answer.representatives) == (sign, (word,))
    # The measurement-only route receives the same ordered sites and checks
    # their signed alternating-shore encoding before reading the two layers.
    measurement = Work(None)
    assert measure_cycle_then_decode(cycle, measurement) == answer
    source = Work(None)
    frame = tile_word(cycle, source)
    table = zero_slice(frame.letters, frame.sign, source)
    assert moment_from_cycle(cycle, sign, Work(None)) == moment_from_slice(table, sites//8, sign, source)
    assert recover_pair_mark_slice(table, Work(None)) == answer
    return dict(sites=sites, pairs=sites//8, shuffled_seed=seed, seam=sign, inverted=invert,
                common_recognition_seconds=recognized-start, cycle_to_orbit_steps=solve.steps,
                cycle_via_measured_layers_steps=measurement.steps,
                cycle_to_orbit_seconds=acquired-recognized, full_slice_source_steps=source.steps,
                full_slice_entries=len(table))


def raw_control():
    word, sign = (1, 0), -1
    def verify(table, work):
        expected = canonical(word)
        assert moment_from_slice(table, len(word)+1, sign, work) == marked_moment(word, work)
        assert recover_pair_mark_slice(table, work).representatives == (expected,)
    return raw_profile_case(pair_letters(word), sign, 6403, True, True, verify)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('part', choices=('composite', 'recovery', 'controls'))
    args = parser.parse_args()
    if args.part == 'composite':
        data = dict(composite=composite_trials(), precision=precision_obstructions(),
                    cross_root_precision=cross_root_obstructions())
    elif args.part == 'recovery':
        data = dict(supplied_band=recovery_trials(), compact=compact_trials(), ordered_cycles=ordered_cycle_trials())
    else:
        data = dict(renamed=[renamed_trial(514, 1, False), renamed_trial(905, -1, True)], raw=raw_control())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2)+'\n')
