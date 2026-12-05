"""Measure two interacting residue classes on marked prime-square layouts."""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import combinations
import json
from math import comb
from pathlib import Path
from unittest.mock import patch

from .cnf_cubic_cross_components import Work, _LimitReached
from .cnf_cubic_fivefold_quartic import MARK, multiply, run_matrix, word_runs
from .cnf_cubic_odd_inflation import inflate
from .cnf_cubic_pair_mark_decoder import (
    _prime_square_band_mate, band_from_word, recover_pair_mark_cycle,
    recover_pair_mark_quartic, reverse_complement,
)
from .cnf_cubic_pair_trace_rows import band_from_cycle, quartic_bit_from_cycle, quartic_from_cycle
from .cnf_cubic_three_site_windows import _certificate, adjacent_differences, leading_differences, window_certificate
from .measure_cnf_cubic_complementary_lags import graph_observation
from .measure_cnf_cubic_inflated_parent_statistic import coefficients, evaluate, inflation_traces, pair_certificate
from .measure_cnf_cubic_pair_interleavings import interleave
from .measure_cnf_cubic_prime_square_fibers import marked_inflation_roots
from .measure_cnf_cubic_quartic_width_obstructions import signatures


def assemble(core, flank, blocks):
    """The distinguished connector is left/mark/right, and clean connectors are triples."""
    w = [flank[1]]
    for block in blocks:
        w.extend(core)
        w.extend(block)
    w.extend(core)
    w.append(flank[0])
    return tuple(w)


def reverse_windows(flank, blocks):
    return reverse_complement(flank), tuple(reverse_complement(b) for b in reversed(blocks))


def pairs_at_seven():
    p = 7
    core = (1,)*(p-3)
    for lower in combinations(range(2*p), p):
        sides = [0]*(2*p)
        for i in lower:
            sides[i] = 1
        flank = tuple(sides[:2])
        for middle in combinations(range(1, p), (p-1)//2):
            blocks = tuple((sides[2*i], int(i in middle), sides[2*i+1]) for i in range(1, p))
            other = reverse_windows(flank, blocks)
            if (flank, blocks) < other:
                yield flank, blocks, assemble(core, flank, blocks), assemble(core, *other)


def complete_census():
    work = Work(None)
    tails, classes = Counter(), Counter()
    unresolved = []
    digest = sha256()
    pairs = marked_radices = 0
    for flank, blocks, first, second in pairs_at_seven():
        pairs += 1
        eta = 1-sum(flank)
        d = blocks.count((0, 0, 0))-blocks.count((1, 1, 1))
        classes['marked flanks equal' if eta else 'inventory separates' if d else 'leading tie'] += 1
        assert band_from_word(first, 1, work) == band_from_word(second, 1, work)
        assert _prime_square_band_mate(first, 7, work) == min(second, reverse_complement(second))
        runs, other = word_runs(first, work), word_runs(second, work)
        cert = pair_certificate(49, runs, other, work)
        ties, checked = marked_inflation_roots(49, runs, other, work)
        marked_radices += checked
        if cert['status'] != 'certified' or ties is None or ties:
            unresolved.append(dict(first=first, second=second, balanced_repetition=cert, marked_ties=ties))
        else:
            tails[cert['first_tail_inflation']] += 1
        digest.update(bytes(first)+bytes(second)+str((cert, ties)).encode()+b'\n')
    labeled = comb(14, 7)*comb(6, 3)
    fixed = 2**(7+3)
    assert 2*pairs+fixed == labeled
    return dict(labeled=labeled, fixed=fixed, pairs=pairs, classes=dict(classes), tails=dict(sorted(tails.items())),
                marked_radices=marked_radices, unresolved=unresolved, digest=digest.hexdigest(),
                band_mate_and_trace_steps=work.steps)


def bits(text):
    return tuple(map(int, text))


def first_bit(value):
    return (value & -value).bit_length()-1 if value else None


def literal_differences(first, second, repeat, work):
    h, t, u = signatures(inflate(first, repeat), work)
    H, T, U = signatures(inflate(second, repeat), work)
    return t-T, u-U, h-H


def inventory_identity():
    """Interpolate degree-at-most-12 identities in A, on a basis of balanced inventory differences."""
    work = Work(None)
    representatives = tuple(map(bits, ('000', '001', '010', '100')))
    clean_sum = ((8, 2), (3, 3))

    def normalized(matrix):
        c = matrix[0][1]
        alpha = Fraction(matrix[2][1]-matrix[1][0], c)
        beta = Fraction(matrix[4][1]-matrix[3][0], c)
        return alpha, beta-alpha*alpha/2

    checked = 0
    for j in range(13):
        r = 2*j+1
        powers = [run_matrix(((bit, r),), work) for bit in (0, 1)]
        caps = [run_matrix(((bit, j),), work) for bit in (0, 1)]

        def block(a, middle, b):
            return normalized(multiply(multiply(powers[a], middle, work), powers[b], work))

        for index, prefix in enumerate((MARK, clean_sum)):
            seam = multiply(multiply(caps[1], prefix, work), caps[0], work)
            for eta, imbalance, asymmetry in ((1, 0, 0), (0, 1, 0), (0, 0, 1)):
                # Flanks 00 compare with 11 for eta=1. Complementary flanks are fixed.
                a, b = 0, 1-eta
                first, other = block(a, seam, b), block(1-b, seam, 1-a)
                quadratic, log_quartic = (v-w for v, w in zip(first, other))
                counts = (imbalance, asymmetry, -imbalance-eta, -2*imbalance-asymmetry-eta)
                for (a, s, b), count in zip(representatives, counts):
                    left, right = block(a, powers[s], b), block(1-b, powers[1-s], 1-a)
                    quadratic += count*(left[0]-right[0])
                    log_quartic += count*(left[1]-right[1])
                assert quadratic == 0
                assert prefix[0][1]*log_quartic == leading_differences(eta, imbalance, r)[index]
                checked += 1
    return dict(variable='A', degree_bound=12, distinct_radices=13, basis_vectors=3,
                prefixes=2, verified_identities_at_radices=checked)


def sampled_residues():
    work = Work(None)
    rows = {}
    for r in (1, 3, 5):
        counts = Counter()
        for i, (flank, blocks, first, second) in enumerate(pairs_at_seven()):
            if i % 197:
                continue
            counts['pairs'] += 1
            expected = literal_differences(first, second, r, work)
            eta = 1-sum(flank)
            imbalance = blocks.count((0, 0, 0))-blocks.count((1, 1, 1))
            for name, residues, precision in (
                ('inventory', leading_differences(eta, imbalance, r), 8*r),
                ('adjacent', adjacent_differences(flank, blocks, 4, r, work), 16*r),
            ):
                assert all((a-b) % (1 << precision) == 0 for a, b in zip(residues, expected))
                certificate = _certificate(*residues, precision, 49*r)
                if certificate:
                    assert certificate.quartic_bit == first_bit(expected[0])
                    counts[name+'_identifies'] += 1
                    counts[name+'_certifies_all_widths'] += int(certificate.every_outer_width)
            for root in (first, reverse_complement(first)):
                certificate = window_certificate(root, 7, r, work)
                assert certificate.every_outer_width
                assert certificate.quartic_bit in (None, first_bit(expected[0]))
        rows[str(r)] = dict(counts)
    return rows


def same_neighbor_witness():
    """Equal directed adjacency counts at a fixed root, with different precision at every inflation."""
    p = 11
    work = Work(None)
    flank, core = (0, 1), (1,)*(p-3)
    common = None
    rows = []
    for order in ('1110010100', '1110010010'):
        blocks = tuple((b, b, b) for b in bits(order))
        cycle = ((0, 2, 1), *blocks)
        neighbors = Counter(zip(cycle, cycle[1:]+cycle[:1]))
        if common is not None:
            assert neighbors == common
        common = neighbors
        first = assemble(core, flank, blocks)
        second = assemble(core, *reverse_windows(flank, blocks))
        assert _prime_square_band_mate(first, p, work) == min(second, reverse_complement(second))
        assert band_from_word(first, 1, work) == band_from_word(second, 1, work)
        assert window_certificate(first, p, 1, work, adjacent=True) is None
        # Decode the integer difference polynomial using the existing signed coefficient bound.
        n = p*p
        width = 8*n+10
        runs, other = (word_runs(w, work) for w in (first, second))
        encoded = inflation_traces(runs, width//2, work)[1]-inflation_traces(other, width//2, work)[1]
        poly = coefficients(encoded, width)
        low = next(i for i, c in enumerate(poly) if c)
        valuation = first_bit(poly[low])
        cutoff = valuation//2+1
        # For j >= cutoff the next power of 4**j has strictly larger valuation.
        for j in range(1, cutoff):
            assert first_bit(evaluate(poly, 4**j)) == 2*j*low+valuation
        checked = {}
        for r in (1, 3, 5, 9):
            actual = literal_differences(first, second, r, work)[0]
            assert actual == evaluate(poly, 4**(r//2))
            checked[str(r)] = first_bit(actual)
        rows.append(dict(order=order, lowest_degree=low, coefficient=poly[low],
                         coefficient_valuation=valuation, tail_from_j=cutoff,
                         literal_bits=checked, polynomial_sha256=sha256(str(poly).encode()).hexdigest()))
    assert [row['literal_bits']['1'] for row in rows] == [39, 42]
    return dict(prime=p, marked_flank=flank, core_length=len(core), counts={
        ''.join(map(str, a))+'-'+''.join(map(str, b)): n for (a, b), n in sorted(common.items())
    }, cases=rows)


def local_history_witness(p, k):
    """Same k-connector histogram, different exact numbers of compatible band orbits."""
    half_length = (p-1)//2
    assert 1 <= k and 2*k+2 <= half_length
    half = (0,)*k+(1,)+(0,)*(half_length-k-1)
    shifted = (0,)*(k+1)+(1,)+(0,)*(half_length-k-2)
    fixed_suffix = reverse_complement(half)
    core, flank = (1,)*(p-3), (0, 1)
    counts, orbits = [], []
    work = Work(None)
    for front in (half, shifted):
        order = front+fixed_suffix
        # 2 is the distinguished connector, 0 and 1 denote 000 and 111.
        cycle = (2,)+order
        doubled = cycle+cycle
        counts.append(Counter(doubled[i:i+k] for i in range(p)))
        blocks = tuple((b, b, b) for b in order)
        root = assemble(core, flank, blocks)
        other = assemble(core, *reverse_windows(flank, blocks))
        assert band_from_word(root, 1, work) == band_from_word(other, 1, work)
        mate = _prime_square_band_mate(root, p, work)
        if mate is not None:
            assert mate == min(other, reverse_complement(other))
        orbits.append(1+int(mate is not None))
    assert counts[0] == counts[1] and orbits == [1, 2]
    return dict(prime=p, root_pairs=p*p, history_length=k, histogram_keys=len(counts[0]),
                identical_histograms=True, band_orbits=orbits)


def displaced_order(n, first, reflected):
    def half(i):
        return (0,)*i+(1,)+(0,)*(n-i-1)
    return half(first)+reverse_complement(half(reflected))


def displacement_identity():
    """Verify the two low bulk coefficients on a unisolvent grid in position and half-length."""
    work = Work(None)
    checks = []
    for n in (16, 17, 18):
        p = 2*n+1
        width = 12*p+10
        y = 1 << width
        bulk = ((y, 1), (0, y-1))
        mark = multiply(multiply(run_matrix(((0, 1),), work), MARK, work),
                        run_matrix(((1, 1),), work), work)
        start = multiply(bulk, mark, work)
        matrices = [multiply(bulk, run_matrix(((b, 3),), work), work) for b in (0, 1)]

        def quartic(i, o):
            matrix = start
            for bit in displaced_order(n, i, o):
                matrix = multiply(matrix, matrices[bit], work)
            return sum(matrix[4])

        for i in (1, 2, 3):
            o = i+3
            polynomial = coefficients(quartic(i, o)-quartic(o, i), width)
            assert polynomial[:i+1] == [0]*(i+1)
            leading = polynomial[i+1]
            assert leading == -(64**i)*(209412+87318*i)
            checks.append(dict(half=n, near=i, far=o, first_degree=i+1, coefficient=leading))
    return checks


def ambiguous_history_witness(p, k):
    n = (p-1)//2
    assert n >= 2*k+8
    o = k+4
    common = None
    measured = []
    work = Work(None)
    for i in (k, k+1):
        order = displaced_order(n, i, o)
        cycle = (2,)+order
        neighbors = Counter((cycle+cycle)[j:j+k] for j in range(p))
        if common is not None:
            assert neighbors == common
        common = neighbors
        blocks = tuple((b, b, b) for b in order)
        root = assemble((1,)*(p-3), (0, 1), blocks)
        other = assemble((1,)*(p-3), *reverse_windows((0, 1), blocks))
        assert _prime_square_band_mate(root, p, work) == min(other, reverse_complement(other))
        assert band_from_word(root, 1, work) == band_from_word(other, 1, work)
        bit = first_bit(literal_differences(root, other, 1, work)[0])
        for w in (root, other, reverse_complement(root), reverse_complement(other)):
            assert window_certificate(w, p, 1, work).quartic_bit == bit
        measured.append(bit)
    assert measured[0] < measured[1]
    return dict(prime=p, pairs=p*p, history_length=k, matched_histogram_keys=len(common),
                near_positions=[k, k+1], far_position=o, first_bits=measured)


def constructed_case(p, family):
    if family == 'equal flanks':
        flank = (0, 0)
        blocks = [bits(s) for s in ('101', '110')]
    elif family == 'adjacent':
        flank = (0, 1)
        blocks = [bits(s) for s in ('001', '001', '010', '101', '110', '110')]
    elif family == 'equal neighbor counts':
        assert p == 11
        return (0, 1), tuple((b, b, b) for b in bits('1110010100'))
    elif family == 'displaced':
        return (0, 1), tuple((b, b, b) for b in displaced_order((p-1)//2, 1, 5))
    else:
        assert family == 'inventory'
        flank = (0, 1)
        blocks = [bits(s) for s in ('000', '101', '011', '110')]
    blocks.extend([bits('010'), bits('101')]*((p-1-len(blocks))//2))
    return flank, tuple(blocks)


def physical_trial(p, family, factors, seed, invert, *, mixed=False, outer=(), positions=None):
    work = Work(None)
    if positions is None:
        flank, blocks = constructed_case(p, family)
    else:
        assert family == 'displaced'
        flank = (0, 1)
        blocks = tuple((b, b, b) for b in displaced_order((p-1)//2, *positions))
    core = [1]*(p-3)
    if mixed:
        core[len(core)//2] = 0
    roots = (assemble(core, flank, blocks), assemble(core, *reverse_windows(flank, blocks)))
    assert _prime_square_band_mate(roots[0], p, work) == min(roots[1], reverse_complement(roots[1]))
    repeat = 1
    for r in factors:
        repeat *= r
    index = first_bit(literal_differences(*roots, repeat, work)[0])
    window = window_certificate(roots[0], p, repeat, work, adjacent=True)
    if window and window.quartic_bit is not None:
        assert window.quartic_bit == index
    rows, values, bands = [], [], []
    for root in roots:
        word = root
        for r in factors:
            word = inflate(word, r)
        if outer:
            word = interleave(word, outer)
        obs = graph_observation(word, seed, invert)
        acquisition, inverse, algebra = Work(None), Work(None), Work(None)
        band = band_from_cycle(obs, acquisition)
        band_steps = acquisition.steps
        sign = 1 if sum(band) < 0 else -1
        value = quartic_from_cycle(obs, sign, acquisition)
        bit_query = None
        if not outer:
            query = Work(None)
            selected = quartic_bit_from_cycle(obs, sign, index, query)
            assert selected == (value >> index) & 1
            bit_query = dict(value=selected, modulus_bits=index+6, steps=query.steps)
        expected = recover_pair_mark_quartic(band, value, algebra)
        assert expected.representatives == (min(word, reverse_complement(word)),)
        assert recover_pair_mark_cycle(obs, inverse) == expected
        previous, capped = Work(None), Work(inverse.steps)
        with patch('experiments.cnf_cubic_pair_mark_decoder.window_certificate', return_value=None):
            assert recover_pair_mark_cycle(obs, previous) == expected
            try:
                assert recover_pair_mark_cycle(obs, capped) == expected
                completed = True
            except _LimitReached:
                completed = False
        bands.append(tuple(sign*b for b in band))
        values.append(value)
        rows.append(dict(new_steps=inverse.steps, previous_steps=previous.steps,
                         previous_finished_at_new_budget=completed, capped_steps=capped.steps,
                         acquisition_steps=acquisition.steps, band_steps=band_steps,
                         quartic_steps=acquisition.steps-band_steps, exact_quartic_bits=value.bit_length(),
                         bit_query=bit_query, from_measurements_steps=algebra.steps))
    assert bands[0] == bands[1] and values[0] != values[1]
    observed_bit = first_bit(values[0]-values[1])
    if not outer:
        assert observed_bit == index
    return dict(prime=p, family=family, factors=factors, outer=outer, mixed=mixed, seed=seed,
                inverted=invert, vertices=len(obs), parent_bit=index, measured_bit=observed_bit,
                window_certifies_all_widths=bool(window and window.every_outer_width), orbits=rows)


def measurements():
    trials = [physical_trial(7, 'inventory', factors, 2059, True)
              for factors in ((), (3,), (9,), (3, 3))]
    assert trials[2]['orbits'] == trials[3]['orbits']
    trials.extend((physical_trial(11, 'inventory', (3,), 3761, False, mixed=True),
                   physical_trial(17, 'equal flanks', (), 6127, True),
                   physical_trial(7, 'adjacent', (), 4919, False),
                   physical_trial(11, 'equal neighbor counts', (), 4931, False),
                   physical_trial(23, 'displaced', (), 6803, True),
                   physical_trial(7, 'inventory', (), 8047, True, outer=bits('001011'))))
    return dict(inventory_polynomial=inventory_identity(), displacement_identity=displacement_identity(),
                ambiguous_histories=[ambiguous_history_witness(p, (p-17)//4) for p in (23, 29, 47, 67, 83)],
                sample_stride=197, residue_checks=sampled_residues(),
                adjacency_counterexample=same_neighbor_witness(),
                growing_history=[local_history_witness(p, (p-5)//4) for p in (11, 17, 29, 47, 67)],
                shuffled_graphs=trials)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    result = dict(census=complete_census(), **measurements())
    args.output.write_text(json.dumps(result, indent=2)+'\n')
