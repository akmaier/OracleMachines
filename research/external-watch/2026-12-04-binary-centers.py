"""Check the transfer equations directly over GF(2), using only the polarized cubic input."""

from collections import Counter
from itertools import combinations
import json
from random import Random


def basis(vectors):
    pivots = {}
    for value in vectors:
        while value:
            i = value.bit_length() - 1
            if i not in pivots:
                pivots[i] = value
                break
            value ^= pivots[i]
    return pivots


def center(n, triples):
    # T(e_a,e_j,e_k) for all a, as a binary vector. Column i of an
    # unknown endomorphism occupies the i-th consecutive n-bit word.
    slices = [[0] * n for _ in range(n)]
    for i, j, k in triples:
        for a, b, c in ((i, j, k), (j, k, i), (k, i, j)):
            slices[b][c] ^= 1 << a
            slices[c][b] ^= 1 << a
    support = len(basis(col for row in slices for col in row))

    def equations():
        for i, j in combinations(range(n), 2):
            for k in range(n):
                yield (slices[j][k] << (n * i)) ^ (slices[i][k] << (n * j))
    pivots = basis(equations())
    ordered_pivots = sorted(pivots)
    matrices = []
    for free in range(n * n):
        if free in pivots:
            continue
        vector = 1 << free
        for i in ordered_pivots:
            if (pivots[i] & vector).bit_count() % 2:
                vector |= 1 << i
        matrices.append(vector)
    return support, matrices


def columns(n, a):
    mask = (1 << n) - 1
    return tuple((a >> (i * n)) & mask for i in range(n))


def multiply(n, a, b):
    left = columns(n, a)
    result = 0
    for j, v in enumerate(columns(n, b)):
        word = 0
        while v:
            bit = v & -v
            word ^= left[bit.bit_length() - 1]
            v ^= bit
        result |= word << (n * j)
    return result


def direct_sum(k):
    return {(3 * j, 3 * j + 1, 3 * j + 2) for j in range(k)}


def transport(n, triples, seed):
    rng = Random(seed)
    result = set(triples)
    for _ in range(5 * n):
        old, new = rng.sample(range(n), 2)
        result ^= {tuple(sorted(new if a == old else a for a in term))
                   for term in result if old in term and new not in term}
    return result


def certify_projections(n, triples, matrices):
    identity = sum(1 << (i * n + i) for i in range(n))
    parts = [identity]
    for a in matrices:
        assert multiply(n, a, a) == a
        refined = []
        for p in parts:
            ap = multiply(n, a, p)
            refined.extend(v for v in (ap, p ^ ap) if v)
        parts = refined
    rebuilt = set()
    for i, p in enumerate(parts):
        assert multiply(n, p, p) == p
        assert all(multiply(n, q, p) == 0 for q in parts[:i])
        cols = columns(n, p)
        rows = [sum(((v >> j) & 1) << h for h, v in enumerate(cols)) for j in range(n)]
        factors = tuple(basis(rows).values())
        assert len(factors) == 3
        for key in combinations(range(n), 3):
            subset = sum(1 << j for j in key)
            if len(basis(m & subset for m in factors)) == 3:
                rebuilt.symmetric_difference_update((key,))
    assert rebuilt == triples
    return len(parts)


def six_dimensional_controls():
    # Tr(det) over F4, with basis (1,w), w^2=w+1, in each of three slots.
    # Trace(1)=0, Trace(w)=Trace(w^2)=1, and w^3=1.
    extension = {(a, b, c) for a in (0, 1) for b in (2, 3) for c in (4, 5)
                 if (a % 2 + b % 2 + c % 2) in (1, 2)}
    cases = {
        "split": (direct_sum(2), 4, 0),
        "tangent": ({(0, 1, 3), (0, 2, 4), (1, 2, 5)}, 2, 1),
        "extension": (extension, 2, 0),
    }
    records = {}
    for name, (terms, expected_idempotents, expected_nilpotents) in cases.items():
        for seed in range(10):
            support, matrices = center(6, transport(6, terms, seed))
            assert support == 6 and len(matrices) == 2
            a, b = matrices
            elements = (0, a, b, a ^ b)
            idempotents = sum(multiply(6, x, x) == x for x in elements)
            nilpotents = sum(x != 0 and multiply(6, x, x) == 0 for x in elements)
            assert idempotents == expected_idempotents
            assert nilpotents == expected_nilpotents
        records[name] = dict(dimension=2, idempotents=idempotents, nonzero_square_zero=nilpotents)
    return records


def main():
    recovered = Counter()
    for k in (1, 2, 3, 4, 6, 8):
        n = 3 * k
        for seed in range(8):
            terms = transport(n, direct_sum(k), 12040 + seed + n)
            support, matrices = center(n, terms)
            assert support == n and len(matrices) == k
            assert certify_projections(n, terms, matrices) == k
            recovered[k] += 1
    support, matrices = center(7, direct_sum(2))
    assert support == 6 and len(matrices) == 9
    print(json.dumps(dict(reconstructed_by_block_count=recovered, controls=six_dimensional_controls(),
                          extra_unused_coordinate=dict(support=support, ambient=7, center_dimension=len(matrices))),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
