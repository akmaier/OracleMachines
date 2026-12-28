"""Independent finite checks for the noon proof. All inputs are fixed witnesses."""
from itertools import combinations, product
import json

from experiments.claude_g27_01_types import UP, table
from verifier.verify_certificate import check_rup


def variables(records):
    return sorted({abs(lit) for c in records for lit in c})


def cube(d):
    return [tuple(i * sign for i, sign in enumerate(signs, 1))
            for signs in product((-1, 1), repeat=d)]


SPECIAL = [(1,), (-1, 2), (-1, -2)]


def binary():
    """Relax table equality to two counts. Allow every exposure and every split."""
    records = SPECIAL + cube(3)
    assert check_rup([list(c) for c in records], [[]])[0]
    end = (1 << len(records)) - 1
    choices = [None]
    # The full leaves and binary specials force one C at each monitored arity.
    # A None option means no restriction at this node. Ignore arities 0 and 1.
    palettes = {2: {(0, 1)}, 3: {(0, 1)}}
    for mask in range(1, end + 1):
        inside, outside = [], []
        for i, c in enumerate(records):
            (inside if mask & (1 << i) else outside).append(c)
        sup = set(variables(inside))
        shared = sup.intersection(variables(outside))
        opts = set()
        up = UP(inside)
        base = up.closure([])
        for size in range(len(shared), len(sup) + 1):
            if size < 2:
                opts.add(None)
                continue
            for extra in combinations(sorted(sup - shared), size - len(shared)):
                xs = sorted(shared.union(extra))
                forced = -1 if base is None else len(set(xs).intersection(base))
                excluded = sum(up.closure([i*s for i, s in zip(xs, signs)]) is None
                               for signs in product((-1, 1), repeat=size))
                palettes[size].add((forced, excluded))
                opts.add((size, (forced, excluded)))
        choices.append(opts)
    candidates = list(product(*[sorted(palettes[k]) for k in (2, 3)]))
    # One bit per permitted pair of extra signatures. Both children need the same bit.
    possible = [0]
    for mask, opts in enumerate(choices[1:], 1):
        allowed = sum(1 << i for i, pair in enumerate(candidates)
                      if None in opts or any(v in ((0, 1), pair[k-2]) for k, v in opts))
        bits = allowed if mask.bit_count() == 1 else 0
        left = (mask - 1) & mask
        while left > mask // 2 and bits != allowed:
            bits |= allowed & possible[left] & possible[mask ^ left]
            left = (left - 1) & mask
        possible.append(bits)
    assert possible[end] == 0
    return dict(subsets=end, relaxed_palettes=len(candidates), surviving=0)


def ternary(d):
    """Compare every table of two explicit trees with its claimed representative."""
    full = cube(d)
    chain = [tuple([-j for j in range(1, i)] + [i]) for i in range(1, d)]
    conflict = [tuple([-j for j in range(1, d)] + [s*d]) for s in (1, -1)]
    counts = {}
    for family, trace, records in [('P', SPECIAL, SPECIAL + full),
                                   ('chain', chain + conflict, chain + full)]:
        assert check_rup([list(c) for c in records], [[]])[0]
        labels = {}
        nodes = 0

        def verify(group, name):
            nonlocal nodes
            xs = [] if len(group) == len(records) else variables(group)
            if name == 'C':
                # Align literal signs at the leaf.
                ref = [xs]
                assert len(group) == 1
                group = [tuple(abs(lit) for lit in group[0])]
            elif name == 'F':
                ref = [(v,) for v in xs]
            else:
                ref = [()]
            assert table(UP(group), xs) == table(UP(ref), xs)
            labels.setdefault(len(xs), set()).add(name)
            nodes += 1

        for c in records:
            verify([c], 'C')
        for length in range(2, len(trace)-1):
            verify(trace[:length], 'F')
        group = trace.copy()
        verify(group, 'B')
        for c in records:
            if c not in trace:
                group.append(c)
                verify(group, 'B')
        assert len(set(group)) == len(records) and nodes == 2*len(records)-2
        assert max(map(len, labels.values())) == 2
        counts[family] = dict(nodes=nodes, labels={k: sorted(v) for k, v in labels.items()})
    return counts


def cap_checks():
    """Test the disjoint-special inequalities on a grid, never build a large cube."""
    n = 0
    for leaf in range(1, 9):
        marks = [(1 << i)-1 for i in range(4*leaf+1)]
        distances = [b-a for a, b in combinations(marks, 2)]
        assert len(distances) == len(set(distances))
        for degree in range(2, 17):
            h = max(leaf, degree)
            # Even the smallest power of two above the count threshold works.
            N = 1 << (8*degree*h).bit_length()
            assert N > degree*h and N-degree+1 > 3*N//4+h
            assert 2*(N//4+h)+degree-2 < N
            # Each nonsingleton mixed child needs a nonempty disjoint set
            # of specials. All must have the same weight. Check even loose bounds.
            weights = [0, 2, 1, 3, 1, 3, 2, 4]
            for r in range(1, min(3, degree)+1):
                for parts in combinations(range(1, 8), r):
                    if any(i & j for i, j in combinations(parts, 2)):
                        continue
                    if len({weights[i] for i in parts}) > 1:
                        continue
                    if r*(N*weights[parts[0]]//4+h)+degree-r < N:
                        continue
                    assert parts in ((7,), (1, 6))
            assert 2**(h.bit_length()+1) > h
            n += 1
    return n


def tagged_cycle():
    """Normalizing away premise roles can merge different orbits of models."""
    cycle = [(1, 2), (2, 3), (3, 4), (4, 1)]
    original = cycle + [(1,)]
    a, b = (1, 2, -3, 4), (1, 2, 3, -4)
    for model in (a, b):
        assert all(set(c).intersection(model) for c in original)
    def key(rows):
        return {frozenset(c) for c in rows}
    def rotate(rows):
        return key([[(1 if v > 0 else -1)*(abs(v) % 4 + 1) for v in c] for c in rows])
    assert rotate(original + [(v,) for v in a]) == key(original + [(v,) for v in b])
    assert rotate(original) != key(original)
    # Any signed symmetry is positive on the cycle and fixes 1 and its unique non-neighbour.
    neighbours = {v for c in cycle if 1 in c for v in c if v != 1}
    assert set(neighbours) == {2, 4} and -3 in a and 3 in b
    return dict(models=[a, b], same_untagged_orbit=True, same_original_orbit=False)


def spectra():
    """Three supplied prefixes of one original and the opposite-unit example."""
    full = cube(5)
    F = SPECIAL + [full[0]]
    # Encode the record roles separately, including the final checked line.
    proof = [[], full[1:], [(-1,)] + full[1:]]
    for lines in proof:
        assert check_rup([list(c) for c in F], [list(c) for c in lines] + [[]])[0]
    # One-label tree. All arities occur once except the two binary leaves.
    nodes = [([i], variables([F[i]])) for i in range(4)]
    nodes += [([0, 3], [1, 2, 3, 4]), ([0, 1, 3], [1, 2, 3]), ([0, 1, 2, 3], [])]
    for ids, xs in nodes:
        support = set(variables([F[i] for i in ids]))
        exterior = set(variables([c for i, c in enumerate(F) if i not in ids]))
        assert (support & exterior) <= set(xs) <= support
    sizes = [len(xs) for ids, xs in nodes]
    assert [a for a in set(sizes) if sizes.count(a) > 1] == [2]
    assert [abs(v) for v in F[1]] == [abs(v) for v in F[2]]
    # In the units-plus-cube example some leaf must contain only full clauses.
    for leaf, degree in ((1, 3), (2, 3), (4, 5)):
        n = 10
        units = [(1,), (-1,)] + [(v,) for v in range(2, n+1)]
        assert len(units)*leaf < 2**n and degree*leaf < 2**n
        assert check_rup([list(c) for c in units], [list(c) for c in cube(n)] + [[]])[0]
    return dict(binary_arities=sizes, prefix_lengths=[len(F)+len(p) for p in proof],
                opposite_unit_examples=3)


if __name__ == '__main__':
    print(json.dumps(dict(binary=binary(), ternary={d: ternary(d) for d in (3, 4, 5)},
                          cap_pairs=cap_checks(), cycle=tagged_cycle(), spectra=spectra()), sort_keys=True, indent=2))
