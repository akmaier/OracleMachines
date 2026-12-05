"""Certify the limiting order of every four-orbit sparse dilation at two coarse sizes."""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import groupby
import json
from math import factorial, gcd
from pathlib import Path

from .cnf_cubic_cross_components import Work
from .cnf_cubic_dilated_limits import clean_score, sparse_transfer
from .cnf_cubic_fivefold_quartic import fine_matrix
from .cnf_cubic_pair_mark_decoder import band_from_word, reverse_complement
from .verify_cnf_cubic_fivefold_residues import small_fibers


def oriented_fibers(h):
    # A single coarse orbit expands to at most two oriented candidates at fixed weight.
    for group in small_fibers(h)[1]:
        orientations = set(group) | {reverse_complement(w) for w in group}
        for weight in sorted({sum(w) for w in orientations}):
            words = sorted(w for w in orientations if sum(w) == weight)
            if len(words) >= 4 and gcd(h, *(i for i, bit in enumerate(words[0], 1) if bit)) == 1:
                yield words


def sparse_gaps(word):
    sites = [0]+[i for i, bit in enumerate(word, 1) if bit]
    gaps = [b-a for a, b in zip(sites, sites[1:])]
    return tuple((gap, sum(1 for _ in run)) for gap, run in groupby(gaps)), len(word)+1-sites[-1]


def differences(values):
    result = []
    while values:
        result.append(values[0])
        values = [b-a for a, b in zip(values, values[1:])]
    return result


def density_coefficients(samples, h, stop):
    """Terms through q**(-stop) at infinity, using exact interpolation with u=q/4."""
    degree = 2*h
    assert stop < h and len(samples) == degree+1
    common = factorial(degree)
    coefficients = [0]*(stop+1)
    basis = [1]
    for j, diff in enumerate(differences(samples)):
        multiplier = diff*(common//factorial(j))
        for power in range(degree-stop, len(basis)):
            coefficients[degree-power] += multiplier*basis[power]
        # Multiply the current falling factorial by u-(4+j).
        basis = [a-(4+j)*b for a, b in zip([0]+basis, basis+[0])]
    return [Fraction(v, common*4**(degree-i+1)) for i, v in enumerate(coefficients)]


def precision_exponent(left, right, first_difference):
    """Coefficient of log2(q) in the minimum binary precision separating this pair."""
    e = first_difference
    assert left[:e] == right[:e] and left[e] < right[e]
    # The first nonzero term after the shared polynomial determines the side of its dyadic cut.
    a = next((v for v in left[e:] if v), None)
    b = next((v for v in right[e:] if v), None)
    if a is None or b is None:
        return None
    if a*b > 0:
        return e
    return max((i for i in range(e) if left[i]), default=0)


def certify(words, work):
    h = len(words[0])+1
    radius = 5*(2*sum(words[0])+1)
    charts = [sparse_gaps(w) for w in words]
    degree = 3*h
    samples = []
    for u in range(4, 4+degree+1):
        samples.append([clean_score(sparse_transfer(4*u, gaps, tail, work), work) for gaps, tail in charts])
    order = sorted(range(len(words)), key=samples[0].__getitem__)
    exponents = []
    digest = sha256()
    for a, b in zip(order, order[1:]):
        delta = [v[b]-v[a] for v in samples]
        margins = [d*((4*u)**h//4)-160*radius**4*((4*u)**h+1)**2 for u, d in enumerate(delta, 4)]
        coefficients = differences(margins)
        if coefficients[0] <= 0 or min(coefficients) < 0:
            return None
        digest.update(json.dumps(coefficients).encode()+b'\n')
        score_degree = max(i for i, v in enumerate(differences(delta[:2*h+1])) if v)
        exponent = 2*h-score_degree
        if not 0 < exponent < h:
            return None  # The root error may be of the same order as the center gap.
        exponents.append(exponent)
    stop = min(h-1, max(exponents)+2)
    terms = [density_coefficients([v[i] for v in samples[:2*h+1]], h, stop) for i in order]
    dyadic = [precision_exponent(a, b, e) for a, b, e in zip(terms, terms[1:], exponents)]
    if None in dyadic:
        return None
    # Independent literal products and full signed bands at the first two physical spacings.
    for spacing in (2, 3):
        q = 4**spacing
        bands = set()
        for i, w in enumerate(words):
            expanded = tuple(w[j//spacing-1] if j % spacing == 0 else 0 for j in range(1, h*spacing))
            bands.add(band_from_word(expanded, -1, work))
            assert clean_score(fine_matrix(expanded, work), work) == samples[q//4-4][i]
        assert len(bands) == 1
    return dict(order=[''.join(map(str, words[i])) for i in order],
                adjacent_gap_exponents=exponents, adjacent_dyadic_exponents=dyadic, newton_certificate_sha256=digest.hexdigest())


def census(h):
    rows = []
    unresolved = []
    for words in oriented_fibers(h):
        result = certify(words, Work(None))
        if result is None:
            unresolved.append([''.join(map(str, w)) for w in words])
        else:
            rows.append(result)
    counts = Counter(e for row in rows for e in row['adjacent_gap_exponents'])
    rates = Counter((max(row['adjacent_gap_exponents']), max(row['adjacent_dyadic_exponents'])) for row in rows)
    return dict(gap_and_dyadic_exponents=[dict(gap=e, dyadic=j, fibers=count) for (e, j), count in sorted(rates.items())],
                coarse_pairs=h, minimum_spacing=2, prefix_levels=0, certified_fibers=len(rows),
                adjacent_gap_exponents=dict(sorted(counts.items())), unresolved=unresolved, certificates=rows)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps([census(h) for h in (21, 24)], indent=2)+'\n')
