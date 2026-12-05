"""Enumerate the first differing quartic coefficient, including balanced single-orbit splits."""
from argparse import ArgumentParser
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import combinations
import json
from math import gcd
from pathlib import Path

from .verify_cnf_cubic_fivefold_residues import small_fibers


@lru_cache(maxsize=None)
def lag_kernel(j):
    """Integer weights of translated site patterns in coefficient j, before the two completions are summed."""
    weights = Counter({(0, j): 36})
    for a in range(1, j):
        weights[0, a, j] += 270
        c = j-a
        for s in range(-c, a+1):
            sites = sorted({0, a, s, s+c})
            weights[tuple(v-sites[0] for v in sites)] -= 81
    return tuple((sites, value) for sites, value in weights.items() if value)


def rotations(bits, h):
    mask = (1 << h)-1
    return tuple(((bits >> j) | (bits << (h-j))) & mask for j in range(h))


def lag_digit(rows, j):
    value = 0
    for sites, weight in lag_kernel(j):
        for shifts in rows:
            bits = shifts[0]
            for i in sites[1:]:
                bits &= shifts[i]
            value += weight*bits.bit_count()
    return value


def oriented_pairs(h):
    full = (1 << h)-2

    def other(bits):
        return full ^ (int(f'{bits >> 1:0{h-1}b}'[::-1], 2) << 1)

    def generates(bits):
        return gcd(h, *(j for j in range(1, h) if bits >> j & 1)) == 1

    # A balanced representative and its coarse reverse complement split on dilation.
    if h % 2:
        for sites in combinations(range(1, h), h//2):
            bits = sum(1 << j for j in sites)
            mate = other(bits)
            if bits < mate and generates(bits):
                yield bits, mate
    # Compare orientations from different coarse orbits at the same weight.
    for group in small_fibers(h)[1]:
        masks = [sum(b << j for j, b in enumerate(word, 1)) for word in group]
        for x, y in combinations(masks, 2):
            for a in sorted({x, other(x)}):
                for b in sorted({y, other(y)}):
                    if a.bit_count() == b.bit_count() and generates(a):
                        yield min(a, b), max(a, b)


def census(h):
    histogram = Counter()
    digest = sha256()
    exceptions = []
    example = None
    peak = 0
    for a, b in oriented_pairs(h):
        sides = [(rotations(x, h), rotations(x | 1, h)) for x in (a, b)]
        for j in range(2, h):
            diff = lag_digit(sides[1], j)-lag_digit(sides[0], j)
            if diff:
                break
        else:
            raise AssertionError('distinct roots agree at all complementary lags')
        digest.update(f'{a},{b},{j},{diff}\n'.encode())
        histogram[j] += 1
        if j > peak:
            peak, example = j, [a, b, diff]
        if j > h//2:
            exceptions.append([a, b, j, diff])
    return dict(pairs=h, comparisons=sum(histogram.values()), exponents=dict(sorted(histogram.items())),
                largest_exponent=peak, extremal_example=example, half_width_exceptions=exceptions,
                comparison_sha256=digest.hexdigest())


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--max-pairs', type=int, default=26)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps([census(h) for h in range(3, args.max_pairs+1)], indent=2)+'\n')
