"""Measure recursive quartic decoding from a band, a signed cycle and a raw block fixture."""
from argparse import ArgumentParser
import json
from pathlib import Path
from random import Random
from time import perf_counter

from .cnf_cubic_cross_components import Work, _LimitReached, component_charts
from .cnf_cubic_fivefold_quartic import MARK, child, child_blocks, fine_matrix, trace_rows
from .cnf_cubic_pair_mark_decoder import (
    _quartic_roots, pair_letters, recover_pair_mark_band, recover_pair_mark_cycle,
    recover_pair_mark_quartic, reverse_complement,
)
from .cnf_cubic_pair_run_lengths import marked_runs
from .cnf_cubic_pair_trace_rows import band_from_cycle, quartic_at_two, quartic_from_cycle
from .measure_cnf_cubic_cross_components import geometry
from .measure_cnf_cubic_fivefold import raw_control
from .measure_cnf_cubic_marked_cycles import phase_mask
from .measure_cnf_cubic_pair_interleavings import interleave
from .measure_cnf_cubic_pair_mark_decoder import band_from_word


def generate_case(root, signs, seam):
    size = len(root)+1
    lower = sum(bit << i for i, bit in enumerate(root, 1))
    upper = ((1 << size)-2) ^ lower
    skew = [0]+[a-b for a, b in zip(reversed(root), root)]
    counts = [0]+[(((lower << h) | (lower >> (size-h))) & upper).bit_count() for h in range(1, size)]
    word = root
    for sign in signs:
        bit = int(sign < 0)
        word = interleave(word, (bit, 1-bit, 1-bit, bit))
        counts = [0]+[5*counts[j % size]+2*(1+skew[j % size]) if j % size else 1
                      for j in range(1, 5*size)]
        skew *= 5
        size *= 5
    band = []
    for j in range(size):
        after = counts[(j+1) % size]
        band.append(4*seam*(after+counts[j]+(1+skew[j] if j else 1)-size))
        if j+1 < size:
            band.append(-4*seam*(2*after+1+skew[j+1]))
    if size <= 5000:
        assert tuple(band) == band_from_word(word, seam, Work(None))
    return word, tuple(band)


def compact_enumeration(band, value, work):
    """Use the same fine-root inverse and same matrix arithmetic but try sign paths."""
    roots, depth = _quartic_roots(band, work)
    words = []
    leaves = 0

    def visit(fine, matrix, path):
        nonlocal leaves
        if len(path) == depth:
            leaves += 1
            if trace_rows(MARK, matrix, work)[2] == value:
                word = fine
                for sign in path:
                    a = int(sign < 0)
                    work.charge(5*len(word)+5)
                    word = interleave(word, (a, 1-a, 1-a, a))
                work.charge(3*len(word)+1)
                words.append(min(word, reverse_complement(word)))
                return True
            return False
        blocks = child_blocks(matrix, work)
        for sign in (1, -1):
            # For a self-RC fine root fix the first choice, as in the direct inverse.
            if first_fixed and not path and sign < 0:
                break
            work.charge(len(path)+2)
            if visit(fine, child(matrix, blocks, sign, work), path+(sign,)):
                return True  # at most one answer over this root
        return False

    for fine in roots.representatives:
        work.charge(2*len(fine)+1)
        first_fixed = fine == reverse_complement(fine)
        visit(fine, fine_matrix(fine, work), ())
    work.charge(len(band)//2*len(words)*max(0, len(words)-1).bit_length())
    return tuple(sorted(words)), leaves


def explicit_enumeration(band, value, work):
    orbits = recover_pair_mark_band(band, work)
    matches = []
    for word in orbits.representatives:
        work.charge(3*(len(word)+1))
        if quartic_at_two(marked_runs(word), work) == value:
            matches.append(word)
    return tuple(matches)


def supplied_trial(root, signs, seam, compact_uncapped=True):
    start = perf_counter()
    word, band = generate_case(root, signs, seam)
    source = Work(None)
    source.charge(3*(len(word)+1))
    value = quartic_at_two(marked_runs(word), source)
    source_elapsed = perf_counter()-start
    direct = Work(None)
    begin = perf_counter()
    result = recover_pair_mark_quartic(band, value, direct)
    elapsed = perf_counter()-begin
    expected = min(word, reverse_complement(word))
    assert result.sign == seam and result.representatives == (expected,)
    flat = Work(direct.steps)
    try:
        assert explicit_enumeration(band, value, flat) == result.representatives
        flat_finished = True
    except _LimitReached:
        flat_finished = False
    compact = Work(None if compact_uncapped else direct.steps)
    begin = perf_counter()
    try:
        answer, leaves = compact_enumeration(band, value, compact)
        assert answer == result.representatives
        compact_finished = True
    except _LimitReached:
        leaves, compact_finished = None, False
    compact_elapsed = perf_counter()-begin
    fine_orbits, depth = _quartic_roots(band, Work(None))
    roots = fine_orbits.representatives
    orbit_count = sum(2**(depth-int(depth > 0 and w == reverse_complement(w))) for w in roots)
    return dict(pairs=len(word)+1, depth=depth, actual_root_pairs=len(roots[0])+1, root_orbits=len(roots),
                paths_represented=orbit_count, exact_output_orbits=len(result.representatives),
                seam=seam, input_scalar_bits=value.bit_length(), input_band_entries=len(band),
                shared_cap=direct.steps, direct_seconds=elapsed, flat_steps=flat.steps, flat_finished=flat_finished,
                compact_steps=compact.steps, compact_finished=compact_finished, compact_leaves_examined=leaves,
                compact_fits_shared_cap=compact_finished and compact.steps <= direct.steps,
                compact_seconds=compact_elapsed, source_seconds=source_elapsed, flat_scalar_source_steps=source.steps)


def ordered_trial(root, signs, seed, shuffled=False):
    word, _ = generate_case(root, signs, -1)
    rng = Random(seed)
    bits = tuple(v ^ b for v in pair_letters(word) for b in (0, 1, 1, 0))
    sites = len(bits)
    if shuffled:
        names = rng.sample(range(sites), sites)
        neighbors = [0]*sites
        for a, b in geometry(sites//2, 'long cycle'):
            i, j = names[a], names[b]
            neighbors[i] |= 1 << j
            neighbors[j] |= 1 << i
        mask = (1 << sites)-1
        neighbors = [v ^ mask ^ (1 << j) for j, v in enumerate(neighbors)]
        phase = phase_mask(bits)
        mapped = sum(((phase >> i) & 1) << v for i, v in enumerate(names))
        start = perf_counter()
        chart, = [c for _, c in component_charts(neighbors, mapped) if c]
        observed = chart[2][0][0][1]
        recognition = perf_counter()-start
    else:
        cycle = tuple(v | (2*(j % 2)) for j, v in enumerate(bits))
        cut = rng.randrange(sites)
        observed = tuple(reversed(cycle[cut:]+cycle[:cut]))
        recognition = None
    direct = Work(None)
    start = perf_counter()
    result = recover_pair_mark_cycle(observed, direct)
    assert (result.sign, result.representatives) == (-1, (min(word, reverse_complement(word)),))
    elapsed = perf_counter()-start
    baseline = Work(None if sites <= 1000 else direct.steps)
    try:
        baseline.charge(6*sites)
        assert all(type(v) is int and 0 <= v < 4 and (v ^ observed[i-1]) & 2 for i, v in enumerate(observed))
        band = band_from_cycle(observed, baseline)
        baseline.charge(len(band))
        assert sum(band) == 4*((sites//8)**2-1)
        value = quartic_from_cycle(observed, -1, baseline)
        assert recover_pair_mark_quartic(band, value, baseline) == result
        finished = True
    except _LimitReached:
        finished = False
    return dict(pairs=len(word)+1, sites=sites, depth=len(signs), root_pairs=len(root)+1, seed=seed,
                shuffled_inverted_graph=shuffled, graph_recognition_seconds=recognition,
                shared_cap=direct.steps, direct_seconds=elapsed, measurement_steps=baseline.steps,
                measurement_finished=finished, measurement_fits_shared_cap=finished and baseline.steps <= direct.steps)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    path = parser.parse_args().output
    rng = Random(1252512)
    root = tuple(rng.randrange(2) for _ in range(6))
    collision = tuple(map(int, '01001110000'))
    cases = []
    for depth in (1, 2, 3, 4, 5, 6):
        signs = tuple(rng.choice((1, -1)) for _ in range(depth))
        cases.append(supplied_trial(root, signs, (-1)**depth, depth <= 4))
    for root_size in (3, 11, 31, 127):
        other = tuple(rng.randrange(2) for _ in range(root_size-1))
        cases.append(supplied_trial(other, (-1, 1), -1))
    for k in (4, 8):
        tm = tuple(j.bit_count() % 2 for j in range(2**k))
        cases.append(supplied_trial(tm, (-1, 1), -1))
    for depth in (1, 3, 4):
        cases.append(supplied_trial(collision, (-1,)*depth, 1))
    cases.append(supplied_trial((0, 1), (-1, 1, -1, 1), 1))
    observations = [ordered_trial((0, 0), (1, -1), 885, True),
                    ordered_trial(root, (1, -1, -1, 1, -1), 1213),
                    ordered_trial(collision, (1,), 7307, True)]
    data = dict(supplied=cases, signed_cycles=observations, raw=raw_control())
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2)+'\n')
