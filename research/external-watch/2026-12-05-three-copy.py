"""Replay the three-copy specialization using the child band and exact child quartic."""
from itertools import product
from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.cnf_cubic_cross_components import Work
from experiments.cnf_cubic_pair_mark_decoder import (
    _checked_band_counts, _coarse_crossings_match, _repeated_lags,
    band_from_word, reverse_complement,
)
from experiments.cnf_cubic_pair_run_lengths import marked_runs
from experiments.cnf_cubic_pair_trace_rows import quartic_at_two
from experiments.cnf_cubic_quartic_inverse import band_parameters
from experiments.measure_cnf_cubic_pair_interleavings import interleave


def quartic(word):
    return quartic_at_two(marked_runs(word), Work(None))


def recover(band, value):
    work = Work(None)
    if type(value) is not int or value < 0:
        return None
    counts = _checked_band_counts(band, work)
    if not counts:
        return None
    sign, skew, crossings = counts
    m, rem = divmod(len(skew), 3)
    if rem or m < 2 or not skew[m] or value.bit_length() > 6*m+4*(6*m).bit_length()+3:
        return None
    separator = (int(skew[m] < 0), int(skew[2*m] < 0))
    if not _coarse_crossings_match(separator, crossings, m, work) or not _repeated_lags(skew, crossings, m, work):
        return None
    inner = []
    for j in range(1, m):
        t, rest = divmod(crossings[j-1]-1-skew[j], 3)
        if t < 0 or rest:
            return None
        inner.append(t)
    quadratic, s = band_parameters(skew[:m], inner, work)
    D = 4**m
    c, x = D+1, D//4
    r = quadratic-2*s-1
    y = (x*r) % (D-1)
    lower = (4*y-r)//(D-1)
    clean_sum = 2*r+3*s
    e1 = c*clean_sum
    e2 = r*(r+3*s)+9*y
    epsilon = 1-2*separator[0]
    offset = 2*c*e2 + quadratic*(2*e1+9*x) + 2*x*clean_sum + epsilon*3*x*(2*lower-r-4*s-3)
    phi = D*D+D+1
    a = 1+separator[0]
    carry, rest = divmod(((3+a*D*D)*(offset-2*value)) % phi, 84)
    if rest or carry >= D//16:
        return None
    delta = s*s-4*(y+(D-1)*carry)
    if delta < 0:
        return None
    root = isqrt(delta)
    code, parity = divmod(s+root, 2)
    if root*root != delta or parity or not 0 <= s-code <= code < x:
        return None
    parent = []
    for _ in range(m-1):
        code, digit = divmod(code, 4)
        if digit not in (0, 3):
            return None
        parent.append(int(digit == 0))
    child = interleave(tuple(parent), separator)
    if band_from_word(child, sign, work) == tuple(band) and quartic(child) == value:
        return min(child, reverse_complement(child))
    return None


def main():
    cases = 0
    for m in range(2, 13):
        for parent in product((0, 1), repeat=m-1):
            for sep in ((0, 1), (1, 0)):
                word = interleave(parent, sep)
                band = band_from_word(word, -1, Work(None))
                value = quartic(word)
                assert recover(band, value) == min(word, reverse_complement(word))
                cases += 1
        # A scalar differing by the modulus gives the same carry candidate.
        assert recover(band, value+4**(2*m)+4**m+1) is None
    print("three-copy labeled children checked:", cases)
    examined = 0
    for m in range(2, 6):
        bands = set()
        for parent in product((0, 1), repeat=m-1):
            for sep in ((0, 1), (1, 0)):
                bands.add(band_from_word(interleave(parent, sep), 1, Work(None)))
        for word in product((0, 1), repeat=3*m-1):
            examined += 1
            band = band_from_word(word, 1, Work(None))
            if band in bands:
                sep = (word[m-1], word[2*m-1])
                assert sum(sep) == 1 and interleave(word[:m-1], sep) == word
                assert recover(band, quartic(word)) == min(word, reverse_complement(word))
    print("labeled children checked for outside competitors:", examined)
    p, q = (tuple(map(int, s)) for s in ("01001110000", "01111011100"))
    for width in (3, 7):
        differences = set()
        for half in product((0, 1), repeat=width//2):
            sep = half+reverse_complement(half)
            a, b = interleave(p, sep), interleave(q, sep)
            assert band_from_word(a, 1, Work(None)) == band_from_word(b, 1, Work(None))
            differences.add(quartic(b)-quartic(a))
        assert 0 not in differences and len(differences) == 1 << (width//2)
        print("copies and distinct nonzero quartic differences on the primitive pair:", width, len(differences))


if __name__ == "__main__":
    main()
