"""Recognize two closed half traces differing by a shore-sign character."""
from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True)
class HalfRelation:
    """Motion from right sites to left sites, with offset measured from the pairing origin."""

    direction: int
    offset: int
    flip_x: int
    flip_y: int
    block_reversal: bool = False
    origin: int = 0


def balanced_quarter_cut(word, work):
    """First near-balanced half with at most one disagreement between its quarters.

    The caller has certified opposite signs at every half-column and even
    quarter length. The two balances correspond to even and odd sites.
    """
    q = len(word) // 4
    balances = [q, q]
    changes = 0
    work.charge(4 + 8*q)
    for i in range(q):
        first = word[i] & 1
        second = word[i + q] & 1
        changes += first ^ second
        balances[i % 2] -= 2*(first + second)

    for cut in range(2*q):
        work.charge(1)
        if changes <= 1:
            work.charge(4)
            if abs(balances[0]) + abs(balances[1]) <= 2:
                return cut
        if cut + 1 < 2*q:
            work.charge(10)
            outgoing = word[cut] & 1
            opposite = word[cut + q] & 1
            # The incoming comparison is the complement of the outgoing one.
            changes += 1 - 2*(outgoing ^ opposite)
            balances[cut % 2] += 4*outgoing - 2
    return None


def _derivatives(word, work):
    """Pack the change to the next site on each shore into a two-bit symbol."""
    h = len(word)
    work.charge(3 * h)
    return [
        2 * (word[i] ^ word[(i + 2) % h]) + (word[i + 1] ^ word[(i + 3) % h])
        for i in range(0, h, 2)
    ]


def _advance(pattern, prefix, matched, symbol, work):
    while matched:
        work.charge(1)
        if symbol == pattern[matched]:
            return matched+1
        matched = prefix[matched-1]
    work.charge(1)
    return int(symbol == pattern[0])


def _pattern(word, work):
    pattern = _derivatives(word, work)
    prefix = [0]*len(pattern)
    work.charge(len(pattern))
    for i in range(1, len(pattern)):
        prefix[i] = _advance(pattern, prefix, prefix[i-1], pattern[i], work)
    return pattern, prefix


def _match(source, left, right, pattern, prefix, direction, work, *, block=False, origin=0):
    """Find a cyclic derivative match and recover its two constant sign flips."""
    matched, q = 0, len(source)
    for i in range(2 * q - 1):
        work.charge(1)
        matched = _advance(pattern, prefix, matched, source[i % q], work)
        if matched == q:
            offset = direction * 2 * (i - q + 1) % len(right)
            first = right[0] ^ left[offset]
            second = right[1] ^ left[(offset + (1 if block else direction)) % len(right)]
            work.charge(6)
            x, y = (first, second) if right[0] & 2 else (second, first)
            return HalfRelation(direction, offset, x, y, block, origin)
    return None


def half_relation(left, right, changes, work, *, block_reversals=True):
    """Match even, alternating halves starting on the same shore.

    The preceding interval scan supplies the number of differing aligned signs.
    Flips in the returned relation use physical shores regardless of the starting site.
    """
    h = len(left)
    work.charge(2)
    if changes == h:
        return HalfRelation(1, 0, 1, 1)
    if h % 4 == 0 and changes % 2:
        return None
    for negative in (1, 3):
        work.charge(2*h+3)
        a, b = left.count(negative), right.count(negative)
        if a != b and a+b != h//2:
            return None
    pattern, prefix = _pattern(right, work)
    source = _derivatives(left, work)
    relation = _match(source, left, right, pattern, prefix, 1, work)
    if relation is not None:
        return relation
    # Reflection sends the two forward edge indices to -j-1 and -j-2.
    work.charge(4 * len(source))
    reverse = [
        (source[-j - 1] & 2) | (source[(-j - 2) % len(source)] & 1)
        for j in range(len(source))
    ]
    relation = _match(reverse, left, right, pattern, prefix, -1, work)
    if relation is not None or not block_reversals or h < 12:
        return relation
    # Reversing any binary word of two matrix blocks preserves its trace.
    # Up through five blocks, every reversed binary cyclic word is a rotation.
    for origin in (0, 1):
        work.charge(2*h)
        left_at_origin = left[origin:] + left[:origin]
        cells = list(zip(left_at_origin[::2], left_at_origin[1::2]))
        if len(set(cells)) > 2:
            continue
        target = right
        if origin:
            work.charge(h)
            target = right[1:]+right[:1]
            pattern, prefix = _pattern(target, work)
        work.charge(2*h)
        oriented = tuple(v for cell in cells[:1] + cells[:0:-1] for v in cell)
        relation = _match(_derivatives(oriented, work), left_at_origin, target, pattern, prefix,
                          -1, work, block=True, origin=origin)
        if relation is not None:
            return relation
    return None


def sector_square(table, relation, h, radix, work, *, clip=True):
    """Multiply unordered pairs within each parity sector, optionally in one shore corner."""
    q = h//2
    limit = q if clip else h
    dx, dy = relation.flip_x, relation.flip_y
    global_sign = (-1)**(q*(dx+dy))
    rows = ({}, {})
    scales = 2*global_sign, -2*global_sign
    work.charge(5+5*len(table))
    for key, weight in table.items():
        a, b = divmod(key//radix**2, radix)
        sector = (dx*a+dy*b) % 2
        rows[sector].setdefault((a,b), []).append((key, weight, scales[sector]*weight))
    result = Counter()
    products = 0
    # Visit shore-count rows in lexicographic order within each pair. A repeated
    # row needs a triangular product, including the diagonal with multiplicity one.
    for sector, group in enumerate(rows):
        sign = global_sign*(1-2*sector)
        for (a, b), left_terms in group.items():
            for c in range(a, limit-a+1):
                start = b if c == a else 0
                work.charge(1+max(0,limit-b-start+1))
                for d in range(start, limit-b+1):
                    right_terms = group.get((c, d))
                    if right_terms is None:
                        continue
                    if left_terms is right_terms:
                        for i, (key, w, factor) in enumerate(left_terms):
                            work.charge(3)
                            result[2*key] += sign*w*w
                            products += 1
                            work.charge(3*(len(right_terms)-i-1))
                            for j in range(i+1, len(right_terms)):
                                other, v, _ = right_terms[j]
                                result[key+other] += factor*v
                            products += len(right_terms)-i-1
                    else:
                        for key, _, factor in left_terms:
                            work.charge(3*len(right_terms))
                            for other, v, _ in right_terms:
                                result[key+other] += factor*v
                        products += len(left_terms)*len(right_terms)
    work.peak_table = max(work.peak_table, len(result))
    work.joins += 1
    return result, products
