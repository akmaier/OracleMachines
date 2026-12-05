"""Verify the seven-block reversal law, subgroup inverse and end-to-end costs."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations
import json
from math import isqrt
from pathlib import Path
from random import Random
from unittest.mock import patch

from .cnf_cubic_cross_components import Work, _LimitReached
from .cnf_cubic_fivefold_limits import certify_limiting_order, density_bounds, limiting_extrema
from .cnf_cubic_fivefold_order import eventual_order, root_interval, seven_block_order
from .cnf_cubic_fivefold_quartic import LOWER, MARK, UPPER, child, child_blocks, fine_matrix, run_matrix, word_runs
from .cnf_cubic_pair_mark_decoder import (
    _checked_band_counts, band_from_word, recover_pair_mark_band, reverse_complement, screen_pair_mark_quartic_prefix,
)
from .cnf_cubic_pair_run_lengths import marked_runs
from .cnf_cubic_pair_trace_rows import quartic_at_two
from .measure_cnf_cubic_fivefold_order import score
from .measure_cnf_cubic_fivefold_quartic import generate_case, ordered_trial
from .measure_cnf_cubic_pair_interleavings import interleave
from .verify_cnf_cubic_fivefold_eventual import certify_pair
from .verify_cnf_cubic_fivefold_residues import small_fibers


def sparse_word(size, support, stride):
    return tuple(int(i % stride == 0 and i//stride in support) for i in range(1, size*stride))


def roots(scale):
    return tuple(sparse_word(7, positions, scale) for positions in ((2, 3, 4), (1, 2, 6)))


def score_differences(z):
    alternating = (z**7+1)//(z+1)
    mark8 = -9*z*(z-4)*(z-1)*(z+1)*(z**3+3*z*z-3*z-2)*alternating
    slope4 = 27*z**3*(z-4)*(z-1)**2*(z+1)*(2*z**4+z**3+2*z*z+z+2)
    return mark8, slope4


def check_identity():
    work = Work(None)
    for k in range(2, 17):
        a, b = [fine_matrix(root, work) for root in roots(k)]
        mark = score(MARK, b, work)-score(MARK, a, work)
        slope = sum(score(c, b, work)-score(c, a, work) for c in (UPPER, LOWER))
        assert (8*mark, 4*slope) == score_differences(4**k)
    a, b = roots(1)
    target = band_from_word(a, 1, work)
    matches = [sparse_word(7, pos, 1) for pos in combinations(range(1, 7), 3)
               if band_from_word(sparse_word(7, pos, 1), 1, work) == target]
    assert set(matches) == {a, b} and b == reverse_complement(a)
    return dict(polynomial_degree_bound=14, exact_interpolation_scales=list(range(2, 17)),
                inner_subsets_tested=20, inner_oriented_matches=[''.join(map(str, w)) for w in matches])


def uniform_cutoff_certificate():
    # Positive margins just before and after the integer cutoff, and positive tail slope.
    # Clear all denominators before taking Newton forward differences.
    degree = 20
    samples = []
    for z in range(4096, 4096+degree+1):
        mark, slope = score_differences(z)
        denominator = 2*(z**7+1)**2
        error = 1280*16**4*denominator
        cutoff24 = 4*z*z+10*z-8
        bin_margin = 48*denominator*z**4
        before = -z**7*(24*mark+(cutoff24-24)*slope)-cutoff24*error-bin_margin
        after = z**7*(24*mark+cutoff24*slope)-(cutoff24+24)*error-bin_margin
        samples.append((before, after, z**7*slope-error))
    coefficients = []
    for column in zip(*samples):
        row = list(column)
        lower = []
        while row:
            lower.append(row[0])
            row = [b-a for a, b in zip(row, row[1:])]
        assert lower[0] > 0 and min(lower) >= 0
        coefficients.append([str(v) for v in lower])
    return dict(first_integer=4096, degree_bound=degree, margins=['below', 'above', 'tail_rate'],
                newton_coefficients=coefficients)


def small_scales():
    work = Work(None)
    rows = []
    for k in range(2, 6):
        z = 4**k
        cutoff = (4*z*z+10*z+7)//24
        first, copies = 1, 5
        while copies <= cutoff:
            first, copies = first+1, 5*copies
        a, b = [root_interval(word, work) for word in roots(k)]
        sign, tail = eventual_order(a, b)
        assert sign == 1 and tail <= first
        # The signed interval gap is affine in copies on each side.
        gaps = []
        for n in (5, copies//5, copies):
            al, ah = a.bounds(n)
            bl, bh = b.bounds(n)
            gap = bl-ah if n == copies else al-bh
            denominator = a.denominator*4**(a.pairs-1)
            assert gap*4*z**3 > denominator
            gaps.append(dict(copies=n, gap_numerator=str(gap), denominator=str(denominator)))
        rows.append(dict(scale=k, cutoff_copies=cutoff, first_reversed_depth=first,
                         interval_radius_denominators=[a.inverse_radius, b.inverse_radius], endpoints=gaps))
    return rows


def sibling_limits():
    work = Work(None)
    rng = Random(516005)
    rows = []
    for m in (16, 17, 24, 48, 96):
        x = 4**(m-1)
        assert 256*x*x > 800*(50*m)**4
        word = tuple(rng.randrange(2) for _ in range(m-1))
        if m in (17, 48):
            word = reverse_complement(word)
        f, g = fine_matrix(word, work)[1]
        assert f != g
        charts = [root_interval(interleave(word, sep), work) for sep in ((0, 1, 1, 0), (1, 0, 0, 1))]
        expected = 1 if f > g else -1
        order, depth = eventual_order(*charts)
        assert order == expected
        # Strictly disjoint limiting intervals, including both endpoint errors.
        a, b = charts
        assert expected*(b.separators-a.separators)*4**(5*m-1) > (
            40*(a.inverse_radius**4+b.inverse_radius**4)*a.denominator)
        rows.append(dict(root=''.join(map(str, word)), pairs=m, limiting_order=order,
                         guaranteed_total_depth=depth+1))
    return rows


def endpoint_trial(word, levels):
    direct, baseline = Work(None), Work(None)
    result = limiting_extrema(word, levels, direct)

    def visit(matrix, size, remaining):
        if not remaining:
            low, high = density_bounds(matrix, size, baseline)
            return (low, high), (low, high)
        blocks = child_blocks(matrix, baseline)
        a, b = [visit(child(matrix, blocks, sign, baseline), 5*size, remaining-1) for sign in (1, -1)]
        baseline.charge(4)
        return tuple(min(x, y) for x, y in zip(a[0], b[0])), tuple(max(x, y) for x, y in zip(a[1], b[1]))

    matrix = run_matrix(word_runs(word, baseline), baseline)
    size = len(word)+1
    expected = visit(matrix, size, levels)
    copies = 5**levels
    final = size*copies
    baseline.charge(10)
    assert result.denominator == 4*(4**final+1)**2*4**(final-1)*copies
    assert (result.minimum, result.maximum) == expected
    return dict(word=''.join(map(str, word)), root_pairs=size, levels=levels, prefix_pairs=size*5**levels,
                startup_states=result.startup_states, endpoint_products=result.child_products,
                enumeration_products=2**(levels+1)-2, endpoint_steps=direct.steps,
                enumeration_steps=baseline.steps, same_enclosures=True,
                enumeration_fits_endpoint_cap=baseline.steps <= direct.steps)


def check_limit_ranges():
    checked = Counter()
    open_pairs = []
    for pairs in range(5, 21):
        for group in small_fibers(pairs)[1]:
            for a, b in combinations(group, 2):
                for levels in (0, 1, 2):
                    relation, _ = certify_limiting_order(a, b, levels, Work(None))
                    if relation != 'inconclusive':
                        break
                if relation == 'inconclusive':
                    open_pairs.append([a, b])
                    continue
                expected = certify_pair((a, b), Work(None))['tail']
                assert relation == {1: 'right_above', -1: 'left_above'}[expected]
                checked[levels] += 1
    return dict(max_pairs=20, strict_gap_at_first_level=dict(sorted(checked.items())), open_pairs=open_pairs)


def sparse_enumeration(band, work):
    """Alternative inverse on these valid bands, given the same observation and no stride."""
    _, skew, crossings = _checked_band_counts(band, work)
    n = len(skew)
    work.charge(5*n+6)
    ones = (n-1-isqrt((n-1)**2-4*sum(crossings)))//2
    deficits = {h: ones-c for h, c in enumerate(crossings, 1) if c != ones}
    sites = [n-h for h in deficits]
    supports = []
    trials = 0
    for selected in combinations(sites, ones):
        trials += 1
        work.charge(6*ones**2+3*len(deficits)+2)
        expected = Counter(n-i for i in selected)
        expected.update((b-a) % n for a in selected for b in selected if a != b)
        if expected == deficits:
            supports.append(tuple(sorted(selected)))
    # On these same inputs the deficit set excludes the first and last sites.
    # Both baselines can sort before materializing the canonical output words.
    assert 1 not in sites and n-1 not in sites
    work.charge(ones*len(supports)*(ones.bit_length()+len(supports).bit_length()))
    matches = []
    for selected in sorted(supports, reverse=True):
        work.charge(2*n+ones)
        word = [0]*(n-1)
        for i in selected:
            word[i-1] = 1
        matches.append(tuple(word))
    return tuple(matches), trials


def root_trial(scale, support=(2, 3, 4), inner=7):
    word = sparse_word(inner, support, scale)
    source = Work(None)
    band = band_from_word(word, -1, source)
    direct = Work(None)
    result = recover_pair_mark_band(band, direct)
    assert min(word, reverse_complement(word)) in result.representatives
    if inner == 7:
        assert set(result.representatives) == set(roots(scale))
    sparse = Work(None)
    matches, trials = sparse_enumeration(band, sparse)
    assert matches == result.representatives
    old = Work(direct.steps)
    previous_total = None
    with patch('experiments.cnf_cubic_pair_mark_decoder._sparse_subgroup_orbits', return_value=None):
        try:
            assert recover_pair_mark_band(band, old) == result
            finished = True
        except _LimitReached:
            finished = False
        if len(word)+1 <= 28:
            unbounded = Work(None)
            assert recover_pair_mark_band(band, unbounded) == result
            previous_total = unbounded.steps
    return dict(inner_pairs=inner, stride=scale, pairs=inner*scale, orbits=len(result.representatives),
                band_generation_steps=source.steps, charged_recognition_and_output=direct.steps,
                previous_inverse_steps_at_cap=old.steps, previous_inverse_finished=finished,
                previous_inverse_total_steps=previous_total,
                sparse_subset_trials=trials, sparse_enumeration_steps=sparse.steps,
                sparse_enumeration_within_cap=sparse.steps <= direct.steps)


def lifted_trial(k, signs, source):
    root = roots(k)[source]
    word, band = generate_case(root, signs, (-1)**source)
    generation = Work(None)
    n = len(word)+1
    generation.charge(3*n)
    scalar = quartic_at_two(marked_runs(word), generation)
    omit = 2*n-6*k-2
    work = Work(None)
    screen = screen_pair_mark_quartic_prefix(band, scalar >> omit, omit, work)
    assert screen.depth == len(signs) and screen.possible_roots == (root,)
    old = Work(work.steps)
    with patch('experiments.cnf_cubic_pair_mark_decoder._sparse_subgroup_orbits', return_value=None):
        try:
            assert screen_pair_mark_quartic_prefix(band, scalar >> omit, omit, old) == screen
            finished = True
        except _LimitReached:
            finished = False
    return dict(scale=k, depth=len(signs), signs=signs, source_root=source, root_pairs=7*k,
                lifted_pairs=n, possible_root_orbits=1, direction=seven_block_order(k, len(signs)),
                prefix_bits=(scalar >> omit).bit_length(), quartic_bits=scalar.bit_length(),
                scalar_generation_steps=generation.steps, prefix_decoder_steps=work.steps,
                previous_inverse_steps_at_cap=old.steps, previous_inverse_finished=finished)


def run():
    graph = ordered_trial(roots(2)[1], (-1,), 712681, True)
    signed = {k: v for k, v in graph.items() if not k.endswith('seconds')}
    signed.update(shared_adjacency_bit_positions=graph['sites']**2, shared_phase_bits=graph['sites'],
                  shared_backgrounds_checked=2, shared_cycle_vertices=graph['sites'])
    endpoint = [endpoint_trial(roots(3)[0], p) for p in (1, 2, 3, 4, 5)]
    endpoint += [endpoint_trial((0, 1), 4), endpoint_trial(roots(8)[1], 3)]
    tail = [dict(scale=k, levels=2, result=certify_limiting_order(*roots(k), 2, Work(None))) for k in (2, 3, 8)]
    return dict(identity=check_identity(), uniform_cutoff=uniform_cutoff_certificate(),
                finite_scale_certificates=small_scales(), sibling_limits=sibling_limits(),
                endpoint_trials=endpoint, endpoint_tail_bounds=tail, limiting_range_census=check_limit_ranges(),
                band_trials=[root_trial(k) for k in (2, 3, 4, 8, 64, 256)]+[root_trial(16, (1, 4, 8, 10), 12)],
                prefix_trials=[lifted_trial(k, signs, source) for k, signs, source in (
                    (2, (1, -1), 0), (2, (-1, 1, -1), 1), (3, (1, -1, 1, -1), 1),
                    (4, (-1, 1), 0), (64, (-1, 1), 1), (256, (-1,), 0))], shuffled_signed_graph=signed)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    path = parser.parse_args().output
    result = run()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2)+'\n')
