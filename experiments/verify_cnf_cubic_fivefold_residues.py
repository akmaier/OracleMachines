"""Certify disjoint scalar sets at every positive fivefold depth using modular quartics."""
from argparse import ArgumentParser
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import combinations, product
import json
from math import gcd, isqrt, prod
from pathlib import Path

from .cnf_cubic_cross_components import Work
from .cnf_cubic_fivefold_quartic import fine_matrix, residue_coefficients
from .cnf_cubic_fivefold_residues import evaluate_polynomial, quartic_polynomials
from .verify_cnf_cubic_fivefold_quartic import possible_depths


@lru_cache(maxsize=1)
def large_fields():
    # Prime divisors of 1+4**25+...+4**100. Each row certifies primality
    # by exhibiting an element of order q-1 and supplies the order of five.
    result = []
    for q, generator, factors in (
        (229668251, 7, (2, 5, 5, 5, 7, 37, 3547)),
        (269089806001, 37, (2, 2, 2, 2, 3, 5, 5, 5, 41, 107, 10223)),
        (4710883168879506001, 19, (2, 2, 2, 2, 3, 3, 5, 5, 5, 41, 41, 184711, 842887)),
    ):
        assert prod(factors) == q-1 and pow(generator, q-1, q) == 1
        order = q-1
        for p in set(factors):
            assert all(p % i for i in range(2, isqrt(p)+1))
            assert pow(generator, (q-1)//p, q) != 1
            while order % p == 0 and pow(5, order//p, q) == 1:
                order //= p
        result.append((q, order))
    return result


def remainder(coefficients, divisor, prime, work):
    remaining = [v % prime for v in coefficients]
    while remaining and remaining[-1] == 0:
        remaining.pop()
    if not divisor:
        return remaining
    inverse = pow(divisor[-1], -1, prime)
    while len(remaining) >= len(divisor):
        scale = remaining[-1]*inverse % prime
        offset = len(remaining)-len(divisor)
        work.charge(4*len(divisor)+2)
        for j, v in enumerate(divisor):
            remaining[offset+j] = (remaining[offset+j]-scale*v) % prime
        while remaining and remaining[-1] == 0:
            remaining.pop()
    return remaining


def compatible_power(polynomial, prime, order, depth, period, work):
    """Does the scalar difference vanish on 5**(depth-1) times <5**period>?"""
    divisor = remainder(polynomial, (), prime, work)
    if len(divisor) <= 1:
        return not divisor

    def multiply(left, right):
        product = [0]*(len(left)+len(right)-1)
        work.charge(2*len(left)*len(right))
        for i, a in enumerate(left):
            for j, b in enumerate(right):
                product[i+j] += a*b
        return remainder(product, divisor, prime, work)

    power = order//gcd(order, period)
    shift = pow(5, ((depth-1)*power) % order, prime)
    result, base = [1], [0, 1]
    while power:
        if power & 1:
            result = multiply(result, base)
        base = multiply(base, base)
        power //= 2
    if not result:
        result = [0]
    result[0] = (result[0]-shift) % prime
    other = remainder(result, divisor, prime, work)
    while other:
        divisor, other = other, remainder(divisor, other, prime, work)
    return len(divisor) > 1


@lru_cache(maxsize=None)
def admissible_fields(pairs):
    """Fixed search over small primes, ordered by the number of depth residues to test."""
    fields = []
    for prime in range(7, 1000, 2):
        if any(prime % factor == 0 for factor in range(2, isqrt(prime)+1)):
            continue
        ratio = pow(4, pairs, prime)
        if ratio == 1 or pow(ratio, 5, prime) != 1:
            continue
        powers = [1]
        value = 5 % prime
        while value != 1:
            powers.append(value)
            value = 5*value % prime
        fields.append((prime, tuple(powers)))
    return sorted(fields, key=lambda field: (len(field[1]), field[0]))


def intersect(allowed, period, other, other_period):
    """Combine two unions of depth classes by the generalized Chinese remainder theorem."""
    common = gcd(period, other_period)
    factor = other_period//common
    inverse = pow(period//common, -1, factor) if factor > 1 else 0
    return {a+period*(((b-a)//common*inverse) % factor)
            for a in allowed for b in other if (a-b) % common == 0}, period*factor


def check_pair(left, right, work):
    width = 2*len(left)
    residues = [residue_coefficients(fine_matrix(word, work), width, work) for word in (left, right)]
    base = possible_depths(*residues, width)
    if base is None:
        return 'binary', [], 0
    # Keep the four possible pairs of first separators consistent across the different fields.
    cases = {(i, j): ({base[1]}, 1 << base[0]) for i, j in product(range(2), repeat=2)}
    used = []
    peak_classes = len(cases)
    for prime, powers in admissible_fields(len(left)+1):
        charts = [quartic_polynomials(word, prime, work) for word in (left, right)]
        used.append(prime)
        for i, j in list(cases):
            diff = tuple(a-b for a, b in zip(charts[0][i], charts[1][j]))
            period = len(powers)
            hits = {(index+1) % period for index, value in enumerate(powers)
                    if evaluate_polynomial(diff, value, prime, work) == 0}
            if len(hits) == period:
                continue
            depths, old_period = cases[i, j]
            work.charge(1+len(depths)*len(hits))
            if hits:
                depths, new_period = intersect(depths, old_period, hits, period)
                if depths:
                    cases[i, j] = depths, new_period
                    continue
            del cases[i, j]
        if not cases:
            return 'modular', used, peak_classes
        peak_classes = max(peak_classes, sum(len(v[0]) for v in cases.values()))
    for prime, order in large_fields():
        charts = [quartic_polynomials(word, prime, work) for word in (left, right)]
        if charts[0] is None:
            continue
        used.append(prime)
        for i, j in list(cases):
            diff = tuple(a-b for a, b in zip(charts[0][i], charts[1][j]))
            depths, period = cases[i, j]
            remaining = {d for d in depths if compatible_power(diff, prime, order, d, period, work)}
            if remaining:
                cases[i, j] = remaining, period
            else:
                del cases[i, j]
        if not cases:
            return 'modular', used, peak_classes
    return 'open', used, peak_classes


def small_fibers(pairs):
    """Group all reverse-complement orbits by their entire signed band, one skew vector at a time."""
    mask = (1 << pairs)-2
    mirrored = [(1 << j, 1 << (pairs-j)) for j in range(1, (pairs+1)//2)]
    orbits = bands = peak = 0
    ambiguous = []
    for skew in product((0, -1, 1), repeat=len(mirrored)):
        free = []
        forced = 0
        for direction, (a, b) in zip(skew, mirrored):
            if direction:
                forced |= a if direction == 1 else b
            else:
                free.append(a | b)
        if pairs % 2 == 0:
            free.append(1 << (pairs//2))
        words = [forced]
        # The first free pair is zero in the canonical reverse-complement representative.
        for change in free[1:]:
            words += [word | change for word in words]
        seen = {}
        for word in words:
            upper = mask ^ word
            crossings = bytes((((word << h) | (word >> (pairs-h))) & upper).bit_count()
                              for h in range(1, pairs//2+1))
            previous = seen.get(crossings)
            if previous is None:
                seen[crossings] = word
            elif isinstance(previous, int):
                seen[crossings] = [previous, word]
            else:
                previous.append(word)
        for entries in seen.values():
            if isinstance(entries, list):
                group = [tuple((word >> j) & 1 for j in range(1, pairs)) for word in entries]
                ambiguous.append(tuple(sorted(group)))
        peak = max(peak, len(words))
        orbits += len(words)
        bands += len(seen)
    fixed = 0 if pairs % 2 == 0 else 1 << (pairs//2)
    assert 2*orbits == (1 << (pairs-1))+fixed
    assert bands+sum(len(group)-1 for group in ambiguous) == orbits
    return dict(orbits=orbits, bands=bands, largest_skew_bucket=peak), sorted(ambiguous)


def verify_groups(groups):
    outcomes, sizes, fields = Counter(), Counter(), Counter()
    certified = peak = 0
    witness = {}
    open_pairs = []
    digest = sha256()
    work = Work(None)
    for group in groups:
        sizes[len(group)] += 1
        closed = True
        for a, b in combinations(group, 2):
            verdict, primes, stored = check_pair(a, b, work)
            outcomes[verdict] += 1
            peak = max(peak, stored)
            if primes:
                fields[primes[-1]] += 1
            record = [''.join(map(str, a)), ''.join(map(str, b)), verdict, primes]
            digest.update((json.dumps(record, separators=(',', ':'))+'\n').encode())
            if verdict == 'open':
                open_pairs.append(record[:2])
                closed = False
            if len(group) > 2 and len(group) not in witness:
                witness[len(group)] = [''.join(map(str, word)) for word in group]
        certified += closed
    return dict(ambiguous_bands=len(groups), size_histogram=dict(sizes), distinct_root_pairs=dict(outcomes),
                certified_bands=certified, last_fields=dict(sorted(fields.items())), peak_depth_classes=peak,
                kernel_steps_charged=work.steps, certificate_sha256=digest.hexdigest(),
                multiple_root_examples=witness, open_pairs=open_pairs)


def run(max_pairs):
    archive = Path(__file__).parent/'results/cnf-cubic-fivefold-quartic/certificate.json'
    roots = json.loads(archive.read_text())['census']['root_certificates']
    earlier = [tuple(tuple(map(int, s)) for s in row['root_words']) for row in roots]
    census = {}
    for pairs in range(2, max_pairs+1):
        counts, groups = small_fibers(pairs)
        census[pairs] = dict(counts, **verify_groups(groups))
    return dict(small_field_search_max=999, large_fields=large_fields(),
                earlier_388=verify_groups(earlier), complete_by_root_size=census)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--max-pairs', type=int, default=26)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(run(args.max_pairs), indent=2)+'\n')
