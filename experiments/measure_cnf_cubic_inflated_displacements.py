"""Verify first-bit and all-width certificates for displacements at arbitrary odd inflation."""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
import json
from math import isqrt
from pathlib import Path

from .cnf_cubic_cross_components import Work, _LimitReached
from .cnf_cubic_dilated_limits import _power as matrix_power
from .cnf_cubic_fivefold_quartic import MARK, multiply, word_runs
from .cnf_cubic_pair_mark_decoder import _prime_square_band_mate, band_from_word, reverse_complement
from .cnf_cubic_three_site_windows import _power as letter_power
from .cnf_cubic_three_site_windows import displacement_bit_index, displacement_coefficients, window_certificate
from .measure_cnf_cubic_inflated_parent_statistic import coefficients, evaluate, inflation_traces
from .measure_cnf_cubic_quartic_width_obstructions import possible_widths
from .measure_cnf_cubic_three_site_windows import (
    assemble, bits, displaced_order, first_bit, literal_differences, physical_trial, reverse_windows,
)


def words(p, order):
    blocks = tuple((b, b, b) for b in order)
    core, flank = (1,)*(p-3), (0, 1)
    return assemble(core, flank, blocks), assemble(core, *reverse_windows(flank, blocks))


def marked_and_center(i, junction, cap):
    t, u, h = displacement_coefficients(i, junction, cap)
    return t, u+9*h


def forward_differences(values):
    differences = []
    while values:
        differences.append(values[0])
        values = [b-a for a, b in zip(values, values[1:])]
    return differences


def signs_for_all_caps():
    """Positive Newton coefficients certify the signs at every integer cap >= 1."""
    data = {}
    for index, name in enumerate(('marked', 'center')):
        rows = [[], [], [], []]
        for a in range(1, 20):
            mark_zero = marked_and_center(0, 1, a)[index]
            mark_one = marked_and_center(1, 2, a)[index]
            tie_one = marked_and_center(1, 1, a)[index]
            tie_two = marked_and_center(2, 2, a)[index]
            for row, value in zip(rows, (-mark_zero, mark_zero-mark_one, tie_one, tie_two-tie_one)):
                row.append(value)
        for label, row in zip(('negative_mark_constant', 'negative_mark_slope', 'tie_at_one', 'tie_slope'), rows):
            delta = forward_differences(row)
            assert delta[0] > 0 and min(delta) >= 0
            data[name+'_'+label] = delta
    return data


@lru_cache(maxsize=None)
def lowest_cap_terms(near, junction):
    """Exact first nonzero monomials in two degree-at-most-18 cap polynomials."""
    values = [marked_and_center(near, junction, a) for a in range(19)]
    result = []
    for row in zip(*values):
        power_coefficients = [Fraction()] * 19
        binomial = [Fraction(1)]
        for k, difference in enumerate(forward_differences(list(row))):
            for j, b in enumerate(binomial):
                power_coefficients[j] += b*difference
            # binomial(A,k+1) = binomial(A,k) * (A-k)/(k+1).
            product = [Fraction()]*(len(binomial)+1)
            for j, b in enumerate(binomial):
                product[j] -= k*b/(k+1)
                product[j+1] += b/(k+1)
            binomial = product
        assert all(c.denominator == 1 for c in power_coefficients)
        degree = next(i for i, c in enumerate(power_coefficients) if c)
        result.append((degree, first_bit(int(power_coefficients[degree]))))
    return tuple(result)


def small_prime_proofs():
    rows = []
    work = Work(None)
    for p in (5, 7, 11, 13, 17, 19):
        n = p//2
        tails, exceptions = Counter(), []
        pairs = finite = 0
        for i in range(n):
            for o in range(i+1, n):
                pairs += 1
                junction = max(1, n-o-1)
                distance = min(i, junction)
                terms = lowest_cap_terms(i, junction)
                assert all(d <= 2*(p-3) for d, v in terms)
                r = 1
                while True:
                    N = r*p*p
                    base = 1 << (2*r*(p*(distance+1)-3))
                    bits_y = 2*r*(p-3)
                    if (base >= N**4 and all(r-1 > v and d*(r-1)+v < bits_y for d, v in terms)):
                        break
                    t, u, h = displacement_coefficients(i, junction, 1 << (r-1))
                    y = 1 << bits_y
                    residue = (u+9*h) % y
                    assert t % y and residue
                    if base*min(residue, y-residue) < N**4:
                        if (u-9*h) % (2 << first_bit(t)):
                            pair = words(p, displaced_order(n, i, o))
                            T, U, H = literal_differences(*pair, r, work)
                            D = 4**N
                            if D*abs(U+9*H) < 8*abs(T):
                                sign = 1 if H > 0 else -1
                                assert possible_widths(D, sign*H, sign*T, sign*U)[1] is None
                            exceptions.append(dict(near=i, far=o, inflation=r, actual_center=U+9*H,
                                                   actual_marked=T))
                    r += 2
                    finite += 1
                tails[r] += 1
        rows.append(dict(prime=p, pairs=pairs, finite_radices=finite,
                         first_sufficient_tail=dict(sorted(tails.items())), literal_exceptions=exceptions))
    return rows


def literal_census():
    work = Work(None)
    rows = []
    for p in (5, 7, 11, 13, 17, 19, 23, 29):
        n = p//2
        counts = Counter()
        digest = sha256()
        for i in range(n):
            for o in range(i+1, n):
                first, other = words(p, displaced_order(n, i, o))
                assert _prime_square_band_mate(first, p, work) == min(other, reverse_complement(other))
                assert band_from_word(first, 1, work) == band_from_word(other, 1, work)
                c = n-o-1
                junction = max(1, c)
                location = 'mark' if i < junction else 'interior' if i > junction else 'both'
                counts[location] += 1
                counts['touch_junction'] += int(c == 0)
                for r in (1, 3, 5):
                    delta = literal_differences(first, other, r, work)
                    y = 4**(r*(p-3))
                    base = y*4**(r*p*min(i, junction))
                    local = displacement_coefficients(i, junction, 1 << (r-1))
                    assert all((v-base*b) % (base*y) == 0 for v, b in zip(delta, local))
                    for root in (first, other, reverse_complement(first), reverse_complement(other)):
                        result = window_certificate(root, p, r, work)
                        assert result.quartic_bit == first_bit(delta[0]) and result.every_outer_width
                    digest.update(str((i, o, r, first_bit(delta[0]), first_bit(delta[1]+9*delta[2]))).encode())
                    counts['literal_inflations'] += 1
        rows.append(dict(prime=p, pairs=n*(n-1)//2, counts=dict(counts), bits_sha256=digest.hexdigest()))
    return rows


def same_local_histogram(p, k, r):
    n = p//2
    o = (n+1)//2
    common = None
    indices = []
    work = Work(None)
    for i in range(k, n//2):
        order = displaced_order(n, i, o)
        cycle = (2,)+order
        doubled = cycle+cycle
        histogram = Counter(doubled[j:j+k] for j in range(p))
        if common is not None:
            assert common == histogram
        common = histogram
        first, other = words(p, order)
        bit = window_certificate(first, p, r, work).quartic_bit
        assert bit == first_bit(literal_differences(first, other, r, work)[0])
        indices.append(bit)
    assert len(set(indices)) == n//2-k
    return dict(prime=p, history_length=k, inflation=r, far=o, matched_histogram_keys=len(common),
                distinct_indices=len(indices), first_bits=indices)


def second_displacement_control():
    work = Work(None)
    rows = []
    p = 11
    for shared in (0, 4):
        def half(i):
            return tuple(int(h in (shared, i)) for h in range(p//2))
        first, other = words(p, half(1)+reverse_complement(half(3)))
        assert _prime_square_band_mate(first, p, work) == min(other, reverse_complement(other))
        assert window_certificate(first, p, 1, work) is None
        runs, mate = (word_runs(w, work) for w in (first, other))
        width = 8*p*p+10
        value = inflation_traces(runs, width//2, work)[1]-inflation_traces(mate, width//2, work)[1]
        poly = coefficients(value, width)
        low = next(j for j, coefficient in enumerate(poly) if coefficient)
        valuation = first_bit(poly[low])
        for j in range(valuation//2+1):
            assert first_bit(evaluate(poly, 4**j)) == 2*j*low+valuation
        for r in (1, 3, 9):
            assert literal_differences(first, other, r, work)[0] == evaluate(poly, 4**(r//2))
        rows.append(dict(prime=p, mismatches=[1, 3], shared=shared, lowest_degree=low,
                         coefficient=poly[low], coefficient_valuation=valuation,
                         polynomial_sha256=sha256(str(poly).encode()).hexdigest()))
    return rows


def compressed_trials():
    p = (1 << 31)-1
    assert all(p % divisor for divisor in range(2, isqrt(p)+1))
    rows = []
    for r, target in ((1, 9), (3, 17), (7, 23)):
        cap = 1 << (r-1)
        t0 = displacement_coefficients(0, 1, cap)[0]
        t1 = displacement_coefficients(1, 2, cap)[0]
        modulus = 1 << target
        slope = (t0-t1)//2
        near = ((modulus//2+t0//2)*pow(slope, -1, modulus)) % modulus
        far = near+1
        junction = p//2-far-1
        work = Work(None)
        assert 0 < near < junction
        index = displacement_bit_index(p, near, far, r, work)
        assert first_bit(displacement_coefficients(near, junction, cap)[0]) == target
        assert index == 2*r*(p*(near+1)-3)+target
        rows.append(dict(prime=p, near=near, far=far, inflation=r, correction=target,
                         bit_index=index, descriptor_steps=work.steps))
    r = 10**100+1
    work = Work(None)
    index = displacement_bit_index(23, 1, 5, r, work)
    assert index == 86*r+1
    comparisons = []
    for prime, near, far, repeat in ((23, 1, 5, 9), (47, 3, 12, 3), (149, 32, 34, 3)):
        direct, powered = Work(None), Work(None)
        bit = displacement_bit_index(prime, near, far, repeat, direct)
        a, b = powered_quartics(prime, near, far, repeat, powered)
        assert bit == first_bit(a-b)
        limited = Work(direct.steps)
        try:
            powered_quartics(prime, near, far, repeat, limited)
            completed = True
        except _LimitReached:
            completed = False
        comparisons.append(dict(prime=prime, near=near, far=far, inflation=repeat, index=bit,
                                index_steps=direct.steps, exact_powered_steps=powered.steps,
                                exact_bits=[a.bit_length(), b.bit_length()], capped_steps=limited.steps,
                                powered_finished_at_index_budget=completed))
    return dict(powered_comparisons=comparisons, controlled_cancellation=rows, binary_inflation=dict(prime=23, near=1, far=5,
                inflation=r, bit_index=index, descriptor_steps=work.steps))


def powered_quartics(p, i, o, r, work):
    """Exact descriptor baseline with cached powers and closed-form triangular runs."""
    n = p//2
    cap, rho = 1 << (r-1), 1 << (2*r)
    bulk = letter_power(1, 1 << (2*r*(p-3)))
    x = multiply(bulk, letter_power(0, rho**3), work)
    z = bulk
    for part in (letter_power(0, rho), letter_power(1, cap), MARK,
                 letter_power(0, cap), letter_power(1, rho)):
        z = multiply(z, part, work)
    work.charge(16)
    exponents = sorted({i, o, n-i-1, n-o-1})
    xs = {k: matrix_power(x, k, work) for k in exponents}
    ts = {k: letter_power(1, 1 << (2*r*p*k)) for k in set(exponents) | {1}}
    values = []
    for a, b in ((i, o), (o, i)):
        matrix = z
        for part in (xs[a], ts[1], xs[n-a-1], ts[n-b-1], x, ts[b]):
            matrix = multiply(matrix, part, work)
        values.append(sum(matrix[4]))
    return values


def measure():
    trials = []
    for p, positions, factors, outer in (
        (11, (0, 1), (), ()), (13, (1, 2), (3,), ()), (11, (1, 3), (9,), ()),
        (11, (1, 3), (3, 3), ()), (17, (2, 7), (3,), ()), (23, (1, 5), (3,), ()),
        (11, (2, 4), (), bits('001011')),
    ):
        row = physical_trial(p, 'displaced', factors, 7841+p, bool(p % 4 == 3),
                             positions=positions, outer=outer)
        trials.append(dict(positions=positions, **row))
    assert trials[2]['orbits'] == trials[3]['orbits']
    outside = physical_trial(11, 'equal neighbor counts', (3,), 8089, True)
    assert not outside['window_certifies_all_widths']
    return dict(sign_certificate=signs_for_all_caps(), small_primes=small_prime_proofs(),
                literal_census=literal_census(), shuffled_graphs=trials,
                outside_chart=outside,
                matched_histograms=[same_local_histogram(p, k, r)
                                    for p, k, r in ((47, 3, 1), (47, 3, 3), (83, 8, 3))],
                two_displacements=second_displacement_control(), compressed=compressed_trials())


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(measure(), indent=2)+'\n')
