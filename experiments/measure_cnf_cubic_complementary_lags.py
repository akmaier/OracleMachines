"""Check the first half-width obstruction and price two finite measurements against root search."""
from argparse import ArgumentParser
from fractions import Fraction
from itertools import combinations
import json
from math import comb, gcd
from pathlib import Path
from random import Random

from .cnf_cubic_complementary_lags import (
    lag_chart, recover_sparse_density, recover_sparse_lag_quartics, recover_sparse_quartics, rounded_coefficients, skew_layout,
)
from .cnf_cubic_cross_components import Work, _LimitReached, component_charts
from .cnf_cubic_dilated_limits import clean_score, sparse_gaps, sparse_transfer
from .cnf_cubic_fivefold_quartic import MARK, child, child_blocks, fine_matrix, trace_rows
from .cnf_cubic_pair_mark_decoder import (
    _band_from_counts, band_from_word, pair_letters, recover_pair_mark_band, recover_pair_mark_cycle, reverse_complement,
)
from .cnf_cubic_pair_trace_rows import band_from_cycle, quartic_from_cycle
from .measure_cnf_cubic_dilated_limits import observation, precision_trial
from .measure_cnf_cubic_marked_cycles import phase_mask
from .measure_cnf_cubic_pair_interleavings import interleave
from .verify_cnf_cubic_complementary_lags import lag_digit, rotations
from .verify_cnf_cubic_dilated_limits import certify, density_coefficients

WITNESS = tuple(map(int, '1001111000011011010010'))


def expand(word, spacing):
    return tuple(word[i//spacing-1] if i % spacing == 0 else 0 for i in range(1, (len(word)+1)*spacing))


def clean_difference(words, q):
    c = q**(len(words[0])+1)+1
    scores = [clean_score(sparse_transfer(q, *sparse_gaps(w), Work(None)), Work(None)) for w in words]
    return Fraction(scores[1]-scores[0], 4*c*c)


def witness():
    words = (WITNESS, reverse_complement(WITNESS))
    assert band_from_word(words[0], 1, Work(None)) == band_from_word(words[1], 1, Work(None))
    expansions = []
    for w in words:
        samples = [clean_score(sparse_transfer(4*u, *sparse_gaps(w), Work(None)), Work(None)) for u in range(4, 51)]
        expansions.append(density_coefficients(samples, 23, 16))
    assert expansions[0][:14] == expansions[1][:14]
    assert expansions[1][14]-expansions[0][14] == Fraction(27, 16)
    checks = []
    for g in (1, 2, 3, 5, 11, 24):
        dense = [tuple(1-b for b in expand(w, g)) for w in words]
        assert band_from_word(dense[0], -1, Work(None)) == band_from_word(dense[1], -1, Work(None))
        for q in (16, 64, 256):
            Q = q**g
            previous = q**(g-1)
            trace4 = 3*previous*(q-4)-(6*q+12)*((previous-1)//(q-1))
            ratio = Fraction(-trace4, 3*(Q-4))
            assert clean_difference(dense, q) == ratio*clean_difference(words, Q)
        checks.append(dict(multiplier=g, coarse_pairs=23*g, first_differing_order=14*g,
                           tested_q=[16, 64, 256]))
    # Beyond these small powers the leading coefficient beats the absolute polynomial norm.
    assert 2*98304*12**4 < 31*(1 << 27)
    assert 256**9 > 3200*460**4
    finite = []
    for g in range(1, 7):
        dense = [tuple(1-b for b in expand(w, g)) for w in words]
        for k in range(2, 13//g+1):
            q = 4**k
            Q = q**g
            center = -clean_difference(dense, q)
            radius = Fraction(160*(5*(2*sum(dense[0])+1))**4, Q**23)
            low = (center-radius)*Q**14
            high = (center+radius)*Q**14
            assert Fraction(1, 20) < low < high < 4
            finite.append(dict(multiplier=g, spacing=k, scaled_lower=str(low), scaled_upper=str(high)))
    return dict(words=[''.join(map(str, w)) for w in words], common_through_order=13,
                center_coefficients=[[str(v) for v in row] for row in expansions],
                all_spacings_certificate=certify(words, Work(None)), dense_complement_checks=checks, finite_dense_margins=finite,
                exact_bin_trials=[precision_trial(''.join(map(str, WITNESS)), k, expected_roots=2)
                                  for k in (2, 4, 8, 18, 64, 128)])


def score_matches(w, k, base_scalar, lift_scalar, work):
    work.charge(4*(len(w)+1))
    f = sparse_transfer(4**k, *sparse_gaps(w), work)
    if trace_rows(MARK, f, work)[2] != base_scalar:
        return ()
    blocks = child_blocks(f, work)
    return tuple(s for s in (1, -1) if trace_rows(MARK, child(f, blocks, s, work), work)[2] == lift_scalar)


def baseline(band, base_scalar, lift_scalar, mode, work):
    chart = lag_chart(band, work)
    h = len(chart.skew)
    tried = 0
    if mode == 'inner inverse':
        work.charge(10*h)
        inner = _band_from_counts(chart.sign, chart.skew, chart.crossings)
        orbits = recover_pair_mark_band(inner, work)
        for word in orbits.representatives:
            work.charge(6*h)
            for w in (word, reverse_complement(word)):
                if sum(w) != chart.ones:
                    continue
                tried += 1
                signs = score_matches(w, chart.spacing, base_scalar, lift_scalar, work)
                if signs:
                    return w, signs, tried
    else:
        layout, free, needed = skew_layout(chart, work)
        for selected in combinations(free, needed):
            tried += 1
            w = layout.copy()
            for j in selected:
                w[j] = w[-j] = 1
            bits = sum(b << i for i, b in enumerate(w))
            other = ((1 << h)-2) ^ bits
            work.charge(5*h+2*needed)
            for j, crossing in enumerate(chart.crossings, 1):
                work.charge(7)
                if (((bits << j) | (bits >> (h-j))) & other).bit_count() != crossing:
                    break
            else:
                w = tuple(w[1:])
                signs = score_matches(w, chart.spacing, base_scalar, lift_scalar, work)
                if signs:
                    return w, signs, tried
    raise AssertionError('valid observation missed')


def trial(word, k, sign, seam):
    fine = expand(word, k)
    source = Work(None)
    band = band_from_word(fine, seam, source)
    matrix = fine_matrix(fine, source)
    lift = child(matrix, child_blocks(matrix, source), sign, source)
    a, b = [trace_rows(MARK, f, source)[2] for f in (matrix, lift)]
    direct = Work(None)
    result = recover_sparse_quartics(band, a, b, direct)
    assert (result.status, result.word, result.lift_signs) == ('verified', word, (sign,))
    common = Work(None)
    chart = lag_chart(band, common)
    _, free, needed = skew_layout(chart, common)
    baselines = []
    for mode in ('inner inverse', 'fixed-weight search'):
        budget = Work(None if len(word) <= 24 else direct.steps)
        try:
            w, signs, tried = baseline(band, a, b, mode, budget)
            assert w == word and signs == (sign,)
            passed = True
        except _LimitReached:
            tried, passed = None, False
        baselines.append(dict(method=mode, metered_steps=budget.steps, completed=passed,
                              fits_direct_cap=passed and budget.steps <= direct.steps, candidates_visited=tried))
    bits = 2*k*result.last_lag+12
    density_source, density_work = Work(None), Work(None)
    tick, levels = observation(fine, -sign, bits, density_source)
    recovered = recover_sparse_density(band, tick, bits, density_work)
    assert recovered.word == word and recovered.status in ('identified by band', 'enclosure match')
    return dict(coarse_pairs=len(word)+1, template=''.join(map(str, word)), spacing=k, root_pairs=len(fine)+1,
                lift_pairs=5*(len(fine)+1), first_sign=sign, common_band_and_scalar_generation_steps=source.steps,
                scalar_bits=[a.bit_length(), b.bit_length()], lag_chart_and_skew_steps=common.steps,
                skew_and_weight_candidates=comb(len(free), needed), last_lag=result.last_lag, verified_steps=direct.steps,
                density_fraction_bits=bits, density_generation_steps=density_source.steps,
                density_generation_prefix_levels=levels, density_screen_steps=density_work.steps, baselines=baselines)


def graph_observation(word, seed, invert):
    bits = tuple(v ^ b for v in pair_letters(word) for b in (0, 1, 1, 0))
    n = len(bits)
    half = n//2
    indices = Random(seed).sample(range(n), n)
    clique = sum(1 << i for i in indices[:half])
    neighbors = [0]*n
    for j in range(half):
        i = indices[j]
        neighbors[i] = clique ^ (1 << i)
        for t in (j, (j+1) % half):
            v = indices[half+t]
            neighbors[i] |= 1 << v
            neighbors[v] |= 1 << i
    if invert:
        mask = (1 << n)-1
        neighbors = [r ^ mask ^ (1 << i) for i, r in enumerate(neighbors)]
    phase = phase_mask(bits)
    mapped = sum(((phase >> i) & 1) << v for i, v in enumerate(indices))
    chart, = [c for _, c in component_charts(neighbors, mapped) if c]
    return chart[2][0][0][1]


def shuffled_trial():
    word = (0, 1, 1, 0)
    k = 13
    fine = expand(word, k)
    lifted = interleave(fine, (1, 0, 0, 1))
    cycles = [graph_observation(w, seed, invert) for w, seed, invert in ((fine, 12051, False), (lifted, 5161, True))]
    meter = Work(None)
    band = band_from_cycle(cycles[0], meter)
    seam = 1 if sum(band) < 0 else -1
    a, b = [quartic_from_cycle(cycle, seam, meter) for cycle in cycles]
    direct = Work(None)
    result = recover_sparse_quartics(band, a, b, direct)
    assert result.word == word and result.lift_signs == (-1,)
    structural = Work(None)
    observed = [recover_pair_mark_cycle(cycle, structural).representatives[0] for cycle in cycles]
    assert observed[0] == fine and observed[1] == lifted
    signs = []
    for sep in ((0, 1, 1, 0), (1, 0, 0, 1)):
        structural.charge(6*len(lifted))
        if interleave(observed[0], sep) == observed[1]:
            signs.append(1 if sep[0] == 0 else -1)
    assert signs == [-1]
    # The structural baseline also extracts the coarse support without spacing advice.
    positions = [i for i, x in enumerate(observed[0], 1) if x]
    stride = gcd(len(observed[0])+1, *positions)
    structural.charge(3*len(fine)+2*len(positions))
    assert observed[0][stride-1::stride] == word
    return dict(seeds=[12051, 5161], backgrounds=['positive', 'inverted'], sites=list(map(len, cycles)),
                adjacency_bits=sum(len(c)**2 for c in cycles), phase_bits=sum(map(len, cycles)),
                graph_backgrounds_tested=4, output_root='0110', output_sign=-1, measurement_steps=meter.steps,
                decoder_steps=direct.steps, direct_layout_from_both_cycles_steps=structural.steps)


def carry_controls():
    work = Work(None)
    bits = sum(b << i for i, b in enumerate(WITNESS, 1))
    h = len(WITNESS)+1
    rows = (rotations(bits, h), rotations(bits | 1, h))
    result = []
    for k in (2, 3, 4, 5, 6, 8, 12, 16, 17):
        fine = expand(WITNESS, k)
        band = band_from_word(fine, 1, work)
        chart = lag_chart(band, work)
        _, free, _ = skew_layout(chart, work)
        last = h-free[1]
        expected = [-9*(2*chart.ones+1)]+[lag_digit(rows, j) for j in range(1, last+1)]
        matrix = fine_matrix(fine, work)
        lift = child(matrix, child_blocks(matrix, work), -1, work)
        a, b = [trace_rows(MARK, mat, work)[2] for mat in (matrix, lift)]
        digits = rounded_coefficients(chart, a, b, last, work)
        wrong = [j for j in range(last+1) if digits[j] != expected[j]]
        result.append(dict(spacing=k, last_lag=last, incorrect_digits=wrong,
                           first_error=[digits[wrong[0]], expected[wrong[0]]] if wrong else None,
                           certified_status=recover_sparse_lag_quartics(band, a, b, work).status))
    return result


def build():
    cases = [(WITNESS, 18, -1), (reverse_complement(WITNESS), 18, 1),
             (tuple(map(int, '10000000011011110100101')), 19, -1)]
    for h in (32, 64, 126):
        rng = Random(53*h)
        half = (1,)+tuple(rng.randrange(2) for _ in range(h//2-2))
        cases.append((half+(0,)+half[::-1], 23, 1))
    cases.append(((1,)*25+(0,)*25, 3, -1))  # Skew alone fixes every letter.
    return dict(witness=witness(), below_threshold_controls=carry_controls(), trials=[trial(w, k, sign, (-1)**j) for j, (w, k, sign) in enumerate(cases)],
                independently_shuffled_graphs=shuffled_trial())


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(build(), indent=2)+'\n')
