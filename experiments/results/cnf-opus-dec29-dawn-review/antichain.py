"""Independent finite checks for the December 29 dawn counting proof.

Only supplied model records are used. Large multiplicities are integers.
Run from the root with python3 -B -m experiments.results.cnf-opus-dec29-dawn-review.antichain
"""
import itertools as it
import json
from collections import Counter
from math import comb

from experiments.claude_k28_01_single import tab


def capacity(n, m, leaf, fan, q):
    r = (n - 1).bit_length()
    assert n >= 3*r + 1 and m >= max(leaf, 3, 2*r) and n > m + 2 and q < n
    ordinary, full = 4*leaf*n, 8*leaf**2*n**2
    assert 2**(m - 1) >= ordinary
    assert ordinary - 1 > (leaf - 1)*(2*n + q)
    assert full > (leaf - 1)*((n - 1 - m)*ordinary + n + q)
    low = m + 1
    windows = []
    for _ in range(q + 1):
        high = fan*(low - 1)
        if windows:
            assert windows[-1][1] + q + 1 < low + 1
        windows.append([low, high])
        low = high + q + 2
    assert 2*high <= n
    return dict(n=n, m=m, L=leaf, D=fan, q=q, r=r, intermediate=ordinary,
                full=full, nonunits=ordinary*(n-1-m)+full, windows=windows)


def supports(n, m):
    # Zero-based positions, first and last reserved.
    r = (n - 1).bit_length()
    masks = []
    for j in range(m + 1, n):
        if j <= n - r:
            bits = set(range(r)) | {n-1}
            bits.update(r+2*i+((j >> i) & 1) for i in range(r))
            bits.update(range(3*r, 3*r+j-(2*r+1)))
        else:
            i = n - j
            bits = set(range(n)) - {i} - set(range(r, r+i-1))
        assert {0, n-1} <= bits and len(bits) == j
        mask = sum(1 << x for x in bits)
        assert all(mask & b != b for b in masks)
        masks.append(mask)
    return len(masks)


def trades(d):
    # Label the d disjoint pairs by their low and high endpoints.
    sides = [[], []]
    for choices in it.product(range(2), repeat=d):
        s = frozenset(i + d*bit for i, bit in enumerate(choices))
        sides[sum(choices) % 2].append(s)
    high = frozenset(range(d, 2*d))
    assert high in sides[d % 2] and all(s - high for s in sides[1 - d % 2])
    tests = 0
    for size in range(d):
        for projection in it.combinations(range(2*d), size):
            left, right = [Counter(s.intersection(projection) for s in side)
                           for side in sides]
            assert left == right
            tests += 1
    return dict(order=d-1, per_side=len(sides[0]), projections=tests)


def switched_example():
    # One named low set and four high blocks. Check actual global projections.
    d = 3
    low = tuple(range(1, 7))
    blocks = list(zip(it.combinations(low, d), [tuple(range(i, i+d))
                                               for i in range(7, 19, d)]))
    rows = []
    for cut in (0, 2, 4):
        changes = [frozenset([x]) for x in low]
        visible = set(low)
        for i, (a, b) in enumerate(blocks):
            if i < cut:
                visible.update(b)
            for pick in it.product(range(2), repeat=d):
                if (sum(pick) - d) % 2 == (i >= cut):
                    changes.append(frozenset((a, b)[v][j] for j, v in enumerate(pick)))
            assert (frozenset(b) in changes) == (i < cut)
        assert len(set(changes)) == len(changes) and all(c & visible for c in changes)
        rows.append(changes)
    assert len({frozenset(row) for row in rows}) == len(rows)
    for k in range(d):
        for p in it.combinations(range(1, 19), k):
            counts = [Counter((len(c), c.intersection(p)) for c in row) for row in rows]
            assert counts[0] == counts[1] == counts[2]
    return dict(families=len(rows), records_per_family=len(rows[0]), order=d-1)


def large_pair():
    leaf, fan, d, m = 3, 2, 2, 256
    first = d*fan
    second = 2*d*fan**(2*first + 1)
    n = (second+2)*m
    h, big = first*m, second*m
    q = 2*first
    a = capacity(n, m, leaf, fan, q)
    assert big % d == h % d == 0 and n - big >= m+1
    blocks = (big - h)//d
    assert comb(h, d) >= blocks
    rest = a['full'] - 1 - h - blocks*2**(d - 1)
    assert 0 <= rest <= 2**h-sum(comb(h, i) for i in range(d+1))
    for last, target in [(a['windows'][0][1], h), (a['windows'][-1][1], big)]:
        assert d*last <= target
        assert 1 + h + (target-h)//d - last > leaf
    up = list(range(n+2, n+q+1, 2))
    down = list(range(n+q-1, n, -2))
    assert len(up) == len(down) == first
    assert sorted(up + down) == list(range(n+1, n+q+1))
    return dict(a, block_pairs=blocks, common_fill=rest, sizes=[h, big],
                ascending=up, descending=down)


def tiny_tables():
    # Local table identities only. Two high variables, one private variable.
    # This miniature deliberately does not meet the counting hypotheses.
    n, m = 7, 3
    x = set(range(1, n+1))
    e = 5
    def chain(j):
        return (1,) + tuple(-i for i in range(2, j+1))
    anchor = chain(n)
    extras = [(1, -2, -3, -4, -5, 6, -7), (1, -2, -3, -4, -5, 6, 7),
              (1, -2, 4, 7), chain(6)]
    rows = [anchor, (6,), (7,), (8,)]
    high = x | {8}
    target = tab(rows, high)
    for c in extras:
        rows.append(c)
        assert tab(rows, high) == target
    for j in range(e, m, -1):
        if j < e:
            rows.append((j+1,))
        exposure = set(range(1, j+1))
        expected = tab([chain(j)], exposure)
        assert tab(rows, exposure) == expected
        rows.append(chain(j))
        assert tab(rows, exposure) == expected
    rows.extend((i,) for i in range(2, m+2))
    assert tab(rows, {1}) == tab([(1,)], {1})
    rows.append((1,))
    assert tab(rows, set()) == tab([], set())
    # Separate high joins, dropping one y at each end of this local check.
    partial = [anchor, (8,), (9,), (7,)]
    assert tab(partial, high) == tab(partial + [extras[2]], high)
    return dict(high_partial_inputs=3**len(high), low_arities=[5, 4, 1, 0],
                intermediate_attachments=len(extras))


def mixed(n, m, leaf, fan):
    a = capacity(n, m, leaf, fan, 1)
    assert n//2 - 1 > leaf and n <= a['full'] <= 1 + 2**(n-2)
    a['supports_checked'] = supports(n, m)
    return a


def main():
    grid = []
    for leaf in range(1, 7):
        for fan in range(2, 7):
            m = 32
            n = 2*(fan**2*m + 2*fan)
            grid.append(mixed(n, m, leaf, fan))
    print(json.dumps(dict(mixed=mixed(336, 18, 3, 3), pair=large_pair(),
                          mixed_cap_pairs=len(grid), trade=[trades(i) for i in range(2, 8)],
                          global_check=switched_example(), identities=tiny_tables()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
