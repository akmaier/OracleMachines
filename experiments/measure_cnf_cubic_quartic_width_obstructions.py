"""Certify whole ranges of odd separator widths from pairs on the same parent band."""
from argparse import ArgumentParser
from collections import defaultdict
from itertools import combinations, product
import json
from math import gcd, isqrt
from pathlib import Path
from random import Random

from .cnf_cubic_cross_components import Work
from .cnf_cubic_balanced_repetitions import separator_coefficients
from .cnf_cubic_fivefold_quartic import LOWER, MARK, UPPER, fine_matrix, trace_rows
from .cnf_cubic_pair_mark_decoder import _prime_power, band_from_word, recover_pair_mark_quartic, reverse_complement
from .measure_cnf_cubic_balanced_repetitions import separators
from .measure_cnf_cubic_fivecopy_separators import scalar
from .measure_cnf_cubic_pair_interleavings import interleave


def _representatives(fixed, free):
    # Reverse complementation preserves fixed pairs and flips every free class.
    # Its representative with the first free class zero is unique.
    for choices in product((0, 1), repeat=max(0, len(free)-1)):
        word = fixed.copy()
        for indices, bit in zip(free[1:], choices):
            for j in indices:
                word[j] = bit
        yield tuple(word)


def mirror_groups(m):
    """Partition by mirrored differences and emit one word per reverse-complement orbit."""
    for pattern in product((-1, 0, 1), repeat=(m-1)//2):
        fixed = [0]*(m-1)
        free = []
        for i, diff in enumerate(pattern):
            j = m-2-i
            if diff:
                fixed[i], fixed[j] = int(diff < 0), int(diff > 0)
            else:
                free.append((i, j))
        if m % 2 == 0:
            free.append((m//2-1,))
        yield _representatives(fixed, free)


def signatures(word, work):
    matrix = fine_matrix(word, work)
    f, g = matrix[1]
    h = f*g//(4**(len(word)+1)-1)
    t, p, b = (trace_rows(block, matrix, work)[2] for block in (MARK, UPPER, LOWER))
    return h, t, p+b


def possible_widths(D, h, t, u):
    """Necessary interval for k, then its first possible member and congruence period.

    h, t and u are signed parent differences, with h positive. None for the
    interval or progression means empty. A missing upper endpoint is unbounded.
    """
    assert h > 0
    center = (D-1)*(u+9*h)
    margin = 18*h
    rhs = -(D-1)*t
    lo, hi = 1, None
    for a, b in ((center-margin, rhs), (-center-margin, -rhs)):
        if a > 0:
            hi = b//a if hi is None else min(hi, b//a)
        elif a < 0:
            lo = max(lo, -((-b)//a))
        elif b < 0:
            return None, None
    if hi is not None and hi < lo:
        return None, None
    interval = (lo, hi)
    coefficient = u-9*h
    divisor = gcd(D, coefficient)
    if t % divisor:
        return interval, None
    period = D//divisor
    residue = -(t//divisor)*pow(coefficient//divisor, -1, period) % period
    first = lo+(residue-lo) % period
    return interval, (first, period) if hi is None or first <= hi else None


def certify_parents(m):
    work = Work(None)
    count = ambiguous = pairs = groups = peak_group = 0
    exceptions = []
    for group in mirror_groups(m):
        groups += 1
        bands = defaultdict(list)
        for word in group:
            count += 1
            bands[band_from_word(word, 1, work)].append(word)
        peak_group = max(peak_group, sum(map(len, bands.values())))
        for words in bands.values():
            if len(words) < 2:
                continue
            ambiguous += 1
            rows = sorted((signatures(word, work), word) for word in words)
            for ((h, t, u), w), ((H, T, U), v) in combinations(rows, 2):
                pairs += 1
                interval, progression = possible_widths(4**m, H-h, T-t, U-u)
                if interval is not None:
                    exceptions.append(dict(words=[''.join(map(str, s)) for s in (w, v)],
                                           differences=[H-h, T-t, U-u], interval=interval,
                                           progression=progression))
    fixed = 1 << ((m-1)//2) if m % 2 else 0
    assert 2*count == 2**(m-1)+fixed
    return dict(parent_pairs=m, orbits=count, mirror_groups=groups, peak_group_orbits=peak_group,
                band_and_trace_steps=work.steps, ambiguous_bands=ambiguous,
                competing_orbit_pairs=pairs, interval_hits=exceptions)


def inflated_pair_check():
    roots = [tuple(map(int, s)) for s in ('01001110000', '01111011100')]
    # A run of length h has entries of degree one in X=4**h. The eleven
    # inner runs of length 2h+1 have degree at most two, and the two ends
    # have degree at most one. A fixed prefix does not raise degree in X.
    degree = 2*len(roots[0])+2
    work = Work(None)
    for j in range(degree+1):
        copies = 2*j+1
        words = [(0,)*j+tuple(bit for v in root for bit in (v,)*copies)+(1,)*j
                 for root in roots]
        a, b = [signatures(word, work) for word in words]
        assert a[1:] == b[1:] and a[0] != b[0]
    return dict(degree_bound=degree, distinct_radices_checked=degree+1,
                first_odd_inflation=1, last_odd_inflation=2*degree+1)


def norm_check(q):
    """Compute the norm of G by fraction-free elimination in the geometric-sum quotient."""
    D = 16
    work = Work(None)
    maximum = orders = 0
    for sep in separators(q):
        # If E=(X-1)A, the i-th coefficient of A is minus the partial sum of E.
        a = [0]
        for bit in sep:
            a.append(a[-1]-(2*bit-1))
        assert a[-1] == 0
        b = [1]+[3*bit for bit in sep]
        g = [sum(a[i]*b[(j-i) % q] for i in range(q)) for j in range(q)]
        # Multiplication by G on 1,X,...,X^(q-2). Reduce X^q to 1, then
        # eliminate the last coefficient with 1+...+X^(q-1).
        matrix = [[g[(i-j) % q]-g[(q-1-j) % q] for j in range(q-1)] for i in range(q-1)]
        previous = 1
        for i in range(q-2):
            pivot_row = next(j for j in range(i, q-1) if matrix[j][i])
            matrix[i], matrix[pivot_row] = matrix[pivot_row], matrix[i]
            pivot = matrix[i][i]
            for j in range(i+1, q-1):
                for col in range(i+1, q-1):
                    numerator = matrix[j][col]*pivot-matrix[j][i]*matrix[i][col]
                    matrix[j][col], rem = divmod(numerator, previous)
                    assert not rem
            previous = pivot
        norm = abs(matrix[-1][-1])
        assert norm and q*q*4**(q-1)*norm**2 <= (q*(1+9*q))**(q-1)
        _, slope, phi = separator_coefficients(D, sep, work)
        assert (slope+12*sum(c*D**i for i, c in enumerate(g))) % phi == 0
        assert 3*norm % gcd(slope, phi) == 0
        maximum = max(maximum, norm)
        orders += 1
    return dict(copies=q, separator_orders=orders, largest_absolute_norm=maximum)


def resonance_replay(hit, seed):
    """Check a surviving interval against two independently measured physical children."""
    roots = [tuple(map(int, s)) for s in hit['words']]
    k, upper = hit['interval']
    assert k == upper
    D = 4**(len(roots[0])+1)
    rng = Random(seed)
    half = tuple(rng.randrange(2) for _ in range(k))
    sep = half+reverse_complement(half)
    words = [interleave(w, sep) for w in roots]
    acquire = Work(None)
    bands = [band_from_word(w, -1, acquire) for w in words]
    measured = [scalar(w, acquire) for w in words]
    difference = measured[1]-measured[0]
    a, t, u = hit['differences']
    _, s, phi = separator_coefficients(D, sep, Work(None))
    assert bands[0] == bands[1] and 2*difference == s*a+2*phi*(t+k*u)
    assert difference % D == (t+k*(u-9*a)) % D != 0
    inverse = Work(None)
    for band, value, word in zip(bands, measured, words):
        assert recover_pair_mark_quartic(band, value, inverse).representatives == (min(word, reverse_complement(word)),)
    return dict(copies=2*k+1, seed=seed, child_pairs=len(words[0])+1, difference_bits=difference.bit_length(),
                residue_mod_parent_radix=difference % D, acquisition_for_both=acquire.steps,
                withheld_count_inverse_for_both=inverse.steps)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('maximum_parent', type=int)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.maximum_parent < 2:
        parser.error('maximum_parent must be at least 2')
    parents = [certify_parents(m) for m in range(2, args.maximum_parent+1)]
    rows = dict(parents=parents, inflated_primitive_pair=inflated_pair_check(),
                independent_norm_checks=[norm_check(q) for q in range(3, 16, 2)])
    if args.maximum_parent >= 18:
        rows['physical_resonance_replay'] = [resonance_replay(hit, 7331+i)
                                             for i, hit in enumerate(parents[18-2]['interval_hits'])]
    if all(v['progression'] is None for r in parents for v in r['interval_hits']):
        m = args.maximum_parent+1
        # A prime parent has only one orbit on its recovered band.
        while _prime_power(m, Work(None)) == m:
            m += 1
        rows['first_composite_parent_outside_census'] = m
        D = 4**m
        floor = (isqrt(1+144*D*D)-1)//18
        rows['last_consecutive_odd_width'] = floor if floor % 2 else floor-1
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(rows, indent=2)+'\n')
