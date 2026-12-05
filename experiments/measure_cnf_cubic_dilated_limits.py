"""Reproduce the scale-uniform two-root gap bounds and matched observation trials."""
from argparse import ArgumentParser
from fractions import Fraction
import json
from pathlib import Path
from random import Random

from .cnf_cubic_cross_components import Work, component_charts
from .cnf_cubic_dilated_limits import (
    RunDensityRanges, clean_score, recognize_run_band, run_density_ranges, run_score_gap, sparse_transfer,
)
from .cnf_cubic_fivefold_limits import density_bounds
from .cnf_cubic_fivefold_order import root_interval
from .cnf_cubic_fivefold_quartic import MARK, child, child_blocks, fine_matrix, run_matrix, trace_rows, word_runs
from .cnf_cubic_pair_mark_decoder import band_from_word, pair_letters, recover_pair_mark_band, reverse_complement
from .cnf_cubic_pair_trace_rows import band_from_cycle
from .measure_cnf_cubic_cross_components import geometry
from .measure_cnf_cubic_marked_cycles import phase_mask


def roots(n, spacing):
    coarse = (0,)*(n-1)+(1,)*n+(0,)
    return tuple(tuple(w[j//spacing-1] if j % spacing == 0 else 0 for j in range(1, (2*n+1)*spacing))
                 for w in (coarse, reverse_complement(coarse)))


def bound_checks():
    rows = []
    for n in range(3, 7):
        for k in (2, 3):
            q = 4**k
            h = 2*n+1
            a, b = [root_interval(w, Work(None)) for w in roots(n, k)]
            gap = Fraction(b.separators-a.separators, 2*a.denominator)
            radius = Fraction(20*max(a.inverse_radius, b.inverse_radius)**4, q**h//4)
            unit = Fraction(n-1, q**n)
            assert gap > unit and gap < 2*unit and 4*radius < unit
            rows.append(dict(run=n, spacing=k, radii=[a.inverse_radius, b.inverse_radius],
                             center_gap_in_units=str(gap/unit), single_radius_in_units=str(radius/unit)))
    for n, q in ((7, 16), (3, 256)):
        assert 320*(5*(2*n+1))**4 < (n-1)*q**(n+1)
    return rows


def observation(word, sign, bits, work):
    """Certify the rounded limit on a constant continuation, using a finite prefix enclosure."""
    m = len(word)+1
    matrix = run_matrix(word_runs(word, work), work)
    for level in range(1, 5):
        matrix = child(matrix, child_blocks(matrix, work), sign, work)
        m *= 5
        a, b = density_bounds(matrix, m, work)
        denominator = 4*(4**m+1)**2*4**(m-1)*5**level
        work.charge(12)
        tick = (a << bits)//denominator
        if tick == (b << bits)//denominator:
            return tick, level
    raise ArithmeticError('the prefix enclosure crosses a bin boundary')


def generic_screen(band, tick, bits, work):
    orbits = recover_pair_mark_band(band, work)
    accepted = []
    for i, w in enumerate(orbits.representatives):
        chart = root_interval(w, work)
        x = 4**(chart.pairs-1)
        denominator = 2*chart.denominator*x
        center = x*chart.separators
        radius = 40*chart.denominator*chart.inverse_radius**4
        work.charge(14)
        if ((center+radius) << bits) >= tick*denominator and ((center-radius) << bits) < (tick+1)*denominator:
            accepted.append(i)
    return tuple(accepted)


def two_products_screen(band, tick, bits, work):
    """Same recognition and analytic radius, directly multiply both compact words."""
    n, k = recognize_run_band(band, work)
    q = 4**k
    power = 1 << (2*k*n)
    constant = q*power**2+1
    matrices = (sparse_transfer(q, ((n, 1), (1, n-1)), 2, work),
                sparse_transfer(q, ((1, 1), (n+1, 1), (1, n-2)), 1, work))
    scores = tuple(clean_score(f, work)*power for f in matrices)
    work.charge(16)
    return RunDensityRanges(n, k, scores, (n-1)*constant**2, 4*constant**2*power).candidates(tick, bits, work)


def promised_screen(band, tick, bits, work):
    """Given a physical observation narrower than the certified gap, test A and infer B."""
    n, k = recognize_run_band(band, work)
    q = 4**k
    power = 1 << (2*k*n)
    constant = q*power**2+1
    if 2*power >= (n-1) << bits:
        raise ValueError('the promised bin must be narrower than the gap bound')
    matrix = sparse_transfer(q, ((n, 1), (1, n-1)), 2, work)
    center = clean_score(matrix, work)*power
    radius = (n-1)*constant**2
    denominator = 4*constant**2*power
    work.charge(21)
    matches = ((center+radius) << bits) >= tick*denominator and ((center-radius) << bits) < (tick+1)*denominator
    return 0 if matches else 1


def precision_trial(coarse, k, expected_roots=4):
    expanded = tuple(int(coarse[j//k-1]) if j % k == 0 else 0 for j in range(1, (len(coarse)+1)*k))
    source, inverse, work = Work(None), Work(None), Work(None)
    band = band_from_word(expanded, -1, source)
    words = recover_pair_mark_band(band, inverse).representatives
    assert len(words) == expected_roots
    charts = [root_interval(w, work) for w in words]
    intervals = []
    x = 4**len(expanded)
    denominator = 2*charts[0].denominator*x
    for chart in charts:
        mid = chart.separators*x
        radius = 40*chart.denominator*chart.inverse_radius**4
        intervals.append((mid-radius, mid+radius))
    intervals.sort()

    def ticks(bounds, bits):
        work.charge(4)
        return tuple((v << bits)//denominator for v in bounds)

    def separate(bits):
        bins = [ticks(interval, bits) for interval in intervals]
        work.charge(3)
        return all(a[1] < b[0] for a, b in zip(bins, bins[1:]))

    if any(a[1] >= b[0] for a, b in zip(intervals, intervals[1:])):
        return dict(sample_root=coarse, spacing=k, unresolved='root enclosures touch or overlap')
    high = 1
    while not separate(high):
        high *= 2
    low = 0
    while low < high:
        mid = (low+high)//2
        if separate(mid):
            high = mid
        else:
            low = mid+1
    previous = [ticks(interval, high-1) for interval in intervals] if high else []
    shared = [(i, i+1) for i, (a, b) in enumerate(zip(previous, previous[1:])) if a[0] == a[1] == b[0] == b[1]]
    bins = [ticks(interval, 64) for interval in intervals]
    return dict(sample_root=coarse, spacing=k, root_pairs=len(expanded)+1, withheld_roots_recovered=len(words),
                single_bins_at_64_bits=len({a for a, _ in bins}) if all(a == b for a, b in bins) else None,
                first_precision_separating_enclosures=high, same_bin_root_ranks_one_bit_below=shared,
                band_generation_steps=source.steps,
                recognition_steps=inverse.steps, root_charts_and_bin_search_steps=work.steps)


def trial(n, k, which):
    words = roots(n, k)
    source = Work(None)
    bits = 2*n*k+3-(n-1).bit_length()
    tick, levels = observation(words[which], (-1)**which, bits, source)
    band_source = Work(None)
    band = band_from_word(words[which], (-1)**which, band_source)
    direct, compact, generic, promised = (Work(None) for _ in range(4))
    chart = run_density_ranges(band, direct)
    assert chart.candidates(tick, bits, direct) == (which,)
    assert two_products_screen(band, tick, bits, compact) == (which,)
    assert promised_screen(band, tick, bits, promised) == which
    assert generic_screen(band, tick, bits, generic) == (sorted(words).index(words[which]),)
    return dict(run=n, spacing=k, root_pairs=(2*n+1)*k, source_root='AB'[which], fractional_bits=bits,
                prefix_levels_to_generate_measurement=levels, shared_band_generation_steps=band_source.steps,
                shared_density_generation_steps=source.steps, decoder_steps=direct.steps,
                two_products_steps=compact.steps, generic_steps=generic.steps, physical_promise_steps=promised.steps,
                two_products_fits_cap=compact.steps <= direct.steps, generic_fits_cap=generic.steps <= direct.steps)


def shuffled_graph(n, k, which, seed):
    word = roots(n, k)[which]
    bits = tuple(v ^ b for v in pair_letters(word) for b in (0, 1, 1, 0))
    sites = len(bits)
    names = Random(seed).sample(range(sites), sites)
    neighbors = [0]*sites
    for a, b in geometry(sites//2, 'long cycle'):
        i, j = names[a], names[b]
        neighbors[i] |= 1 << j
        neighbors[j] |= 1 << i
    if which:
        mask = (1 << sites)-1
        neighbors = [v ^ mask ^ (1 << i) for i, v in enumerate(neighbors)]
    phase = phase_mask(bits)
    mapped = sum(((phase >> i) & 1) << j for i, j in enumerate(names))
    chart, = [c for _, c in component_charts(neighbors, mapped) if c]
    observed = chart[2][0][0][1]
    acquisition = Work(None)
    band = band_from_cycle(observed, acquisition)
    assert band in (band_from_word(word, -1, Work(None)), band_from_word(word, 1, Work(None)))
    source = Work(None)
    precision = 2*n*k+2
    tick, levels = observation(word, -1, precision, source)
    work = Work(None)
    assert run_density_ranges(band, work).candidates(tick, precision, work) == (which,)
    return dict(run=n, spacing=k, seed=seed, sites=sites, inverted=bool(which), adjacency_bits=sites**2,
                phase_bits=sites, backgrounds_tested=2, physical_band_steps=acquisition.steps,
                separate_density_generation_steps=source.steps, fractional_bits=precision,
                observation_prefix_levels=levels, decoder_steps=work.steps, root='AB'[which])


def finite_controls():
    rows = []
    for n, k in ((3, 2), (4, 3), (9, 2)):
        sides = [[fine_matrix(w, Work(None))] for w in roots(n, k)]
        for depth in (1, 2, 3):
            sides = [[child(f, child_blocks(f, Work(None)), s, Work(None)) for f in side for s in (1, -1)]
                     for side in sides]
            values = [[trace_rows(MARK, f, Work(None))[2] for f in side] for side in sides]
            order = 'A below B' if max(values[0]) < min(values[1]) else (
                'B below A' if max(values[1]) < min(values[0]) else 'overlapping')
            rows.append(dict(run=n, spacing=k, depth=depth, paths_per_root=2**depth, finite_order=order))
    return rows


def build():
    identities = 0
    for n in (3, 4, 5, 6, 9, 17, 33):
        for k in (2, 3, 4, 7, 13):
            q = 4**k
            a, b = [clean_score(fine_matrix(w, Work(None)), Work(None)) for w in roots(n, k)]
            assert b-a == run_score_gap(n, q, q**n, q**(2*n+1)+1, Work(None))
            identities += 1
    return dict(literal_score_identities=identities, small_radius_checks=bound_checks(),
                band_trials=[trial(n, k, i) for n, k in ((3, 2), (4, 3), (9, 4), (32, 4), (8, 32), (64, 8))
                             for i in (0, 1)], finite_controls=finite_controls(),
                four_root_precision=[precision_trial(w, k) for w in ('10110000011001101101', '00110001011011001101',
                                                                    '10000000011011110100101')
                                     for k in (2, 4, 8, 32, 128)],
                shuffled_signed_graphs=[shuffled_graph(4, 3, i, 6513+i) for i in (0, 1)])


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(build(), indent=2)+'\n')
