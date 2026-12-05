"""Limiting quartic ranges for two marked-cycle roots with equally spaced defects."""
from dataclasses import dataclass
from itertools import groupby

from .cnf_cubic_fivefold_quartic import IDENTITY, LOWER, UPPER, multiply, trace_rows
from .cnf_cubic_pair_mark_decoder import _checked_band_counts


def recognize_run_band(band, work):
    """Return (run length, spacing) from a signed band, with neither parameter supplied."""
    counts = _checked_band_counts(band, work)
    if counts is None:
        return None
    _, skew, crossings = counts
    n = crossings[0]
    if n < 3:
        return None
    spacing, remainder = divmod(len(skew), 2*n+1)
    if spacing < 2 or remainder:
        return None
    for lag, crossing in enumerate(crossings, 1):
        site, offset = divmod(lag, spacing)
        work.charge(10)
        expected, direction = n, 0
        if not offset:
            reflected = int(2 <= site <= n+1)
            direction = reflected-int(n <= site <= 2*n-1)
            expected = min(site, 2*n+1-site)-reflected
        if crossing != expected or skew[lag] != direction:
            return None
    return n, spacing


def _power(matrix, count, work):
    result = None
    while count:
        work.charge(3)
        if count & 1:
            result = matrix if result is None else multiply(result, matrix, work)
        count >>= 1
        if count:
            matrix = multiply(matrix, matrix, work)
    return IDENTITY if result is None else result


def sparse_gaps(word):
    sites = [0]+[i for i, bit in enumerate(word, 1) if bit]
    gaps = [b-a for a, b in zip(sites, sites[1:])]
    return tuple((gap, sum(1 for _ in run)) for gap, run in groupby(gaps)), len(word)+1-sites[-1]


def sparse_transfer(q, gaps, tail, work):
    """gaps lists (coarse gap, repeat count) before ones. tail ends at the mark."""
    def upper(gap):
        work.charge(4+2*gap.bit_length())
        diagonal = q**gap//4
        return ((diagonal, 1), (diagonal-1, 0))

    matrix = IDENTITY
    for gap, repeats in gaps:
        block = multiply(upper(gap), LOWER, work)
        matrix = multiply(matrix, _power(block, repeats, work), work)
    return multiply(matrix, upper(tail), work)


def clean_score(matrix, work):
    total = 0
    for prefix in (UPPER, LOWER):
        constant, second, fourth = trace_rows(prefix, matrix, work)
        total += 2*constant*fourth-second**2
    work.charge(10)
    return total


def run_score_gap(n, q, power, constant, work):
    """Exact clean-score difference B minus A; power=q**n and constant=q**(2*n+1)+1."""
    previous = power//q
    bracket = constant*((n-1)*power-n*previous+1)-(power-1)*(previous-1)
    work.charge(20)
    return 27*q*(q-4)*bracket//(4*(q-1))


@dataclass(frozen=True)
class RunDensityRanges:
    run: int
    spacing: int
    centers: tuple
    radius: int
    denominator: int

    def candidates(self, tick, bits, work):
        """Roots whose certified enclosure meets the half-open dyadic observation bin."""
        if type(bits) is not int or bits < 0 or type(tick) is not int:
            raise ValueError('expected an integer bin and a nonnegative fractional precision')
        work.charge(14)
        low = tick*self.denominator
        high = low+self.denominator
        return tuple(i for i, center in enumerate(self.centers)
                     if ((center+self.radius) << bits) >= low and ((center-self.radius) << bits) < high)


def run_density_ranges(band, work):
    """Certify ranges on the recognized band. All limits from A lie below all limits from B."""
    params = recognize_run_band(band, work)
    if params is None:
        return None
    n, spacing = params
    q = 1 << (2*spacing)
    power = 1 << (2*spacing*n)
    constant = q*power**2+1
    matrix = sparse_transfer(q, ((n, 1), (1, n-1)), 2, work)
    left = clean_score(matrix, work)
    right = left+run_score_gap(n, q, power, constant, work)
    work.charge(16)
    return RunDensityRanges(n, spacing, (left*power, right*power), (n-1)*constant**2,
                            4*constant**2*power)
