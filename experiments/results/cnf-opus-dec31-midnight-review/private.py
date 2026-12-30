"""Independent finite checks for the all-attachment counterexample.
Run python3 -B -m experiments.results.cnf-opus-dec31-midnight-review.private.
The proof of uniformity is in the accompanying note.
"""
from collections import Counter
from functools import lru_cache
from itertools import combinations, permutations, product
import json

from experiments.claude_g27_01_types import relabel
from experiments.claude_k28_01_single import tab


def subsets(items):
    items = sorted(items)
    for k in range(len(items)+1):
        for part in combinations(items, k):
            yield frozenset(part)


def support(rows):
    return frozenset(abs(x) for c in rows for x in c)


def originals(bits):
    # The first hub is the named position 1. Binary edges order the hubs.
    r = len(bits)
    assert r >= 1
    common = [(i, i+1) for i in range(1, r)]+[(i,) for i in range(2, r+1)]
    free = []
    for i, wide in enumerate(bits):
        a,b,c,d,e,f = range(r+1+6*i, r+7+6*i)
        common.extend([(i+1, a,b,c), (i+1, d,e,f), (a,), (d,)])
        if wide:
            common.extend([(-c,), (e,)])
            free.extend([b,f])
        else:
            common.extend([(e,), (-f,)])
            free.extend([b,c])
    return common, free


def completions(bits, beta):
    orig, free = originals(bits)
    n = len(bits)*7
    assert len(set(orig)) == len(orig) and support(orig) == set(range(1, n+1))
    fixed = {c[0] for c in orig if len(c)==1}
    for signs in product((-1, 1), repeat=len(free)):
        mark = fixed | {beta} | {s*i for s, i in zip(signs, free)}
        assert len(mark) == n and all(mark.intersection(c) for c in orig)
        rows = set(orig) | {(u,) for u in mark}
        yield tuple(sorted(rows)), mark


def type_key(rows, mark, r):
    # Hub order fixed by the named end of the binary path.
    counts = [[] for _ in range(r)]
    for c in rows:
        if len(c) == 4:
            counts[c[0]-1].append(len(mark.intersection(c[1:])))
    return tuple(tuple(sorted(pair)) for pair in counts)


@lru_cache(None)
def brute_key(normalized):
    # Once all private units are positive only 6! private permutations remain.
    return min(tuple(sorted(tuple(sorted((c[0], *(p[x-2] if x>0 else -p[-x-2]
                                                 for x in c[1:])))) for c in normalized))
               for p in permutations(range(2,8)))


def families():
    summary = []
    small = ((1,2), (2,2), (2,3))
    big = (*small, (1,3))
    for r in range(1, 6):
        for beta in (-1, 1):
            fibres = {}
            for bits in product((0,1), repeat=r):
                models = Counter()
                for rows, mark in completions(bits, beta):
                    key = type_key(rows, mark, r)
                    models[key] += 1
                assert sum(models.values()) == 4**r
                assert set(models) == set(product(*(big if b else small for b in bits)))
                fibres[bits] = set(models)
            assert len({frozenset(f) for f in fibres.values()}) == 2**r
            common = set.intersection(*fibres.values())
            covered = set.union(*fibres.values())
            assert len(covered) == 4**r and len(common) == 3**r
            assert sum(map(len, fibres.values())) == 7**r
            for a,b in combinations(fibres, 2):
                assert len(fibres[a] & fibres[b]) == 4**sum(x*y for x,y in zip(a,b))*3**sum(
                    not (x and y) for x,y in zip(a,b))
            if r == 1:
                orbits = {}
                for bit in (0, 1):
                    for rows, mark in completions((bit,), beta):
                        core = tuple(tuple(x if x in mark else -x for x in c)
                                     for c in rows if len(c) > 1)
                        k = brute_key(core)
                        val = type_key(rows, mark, 1)
                        assert orbits.setdefault(k, val) == val
                assert len(orbits) == 4 and set(orbits.values()) == covered
            summary.append(dict(r=r, sign=beta, originals=len(fibres), union=len(covered),
                                intersection=len(common), incidences=sum(map(len, fibres.values()))))
    return summary


def node_checks():
    # One private triple, plus a completed context whose binary uses the hub.
    # Enumerate every block and legal exposure, independent of how it was grouped.
    stats = Counter()
    leaves = {2,3,4}
    clause = (1,2,3,4)
    for beta in (-1,1):
        for good in subsets(leaves):
            if len(good)<2:
                continue
            rows = {clause, (beta,), (5,), (-beta,5)}
            rows.update((v if v in good else -v,) for v in leaves)
            for block in subsets(rows):
                if not block:
                    continue
                here = support(block)
                shared = here & support(rows-block)
                inside = {c[0] for c in block if len(c)==1}
                for extra in subsets(here-shared):
                    xs = sorted(shared | extra)
                    before = tab(sorted(block), xs)
                    for changed in subsets(good):
                        if not changed or len(changed)==len(good):
                            continue
                        # If a changed unit has reached the clause, a retained
                        # satisfying one must be there as well (ties allowed).
                        if clause in block and changed & inside and not (inside & (good-changed)):
                            stats['outside_condition'] += 1
                            continue
                        after = tab(sorted((-c[0],) if len(c)==1 and c[0] in changed else c
                                           for c in block), xs)
                        flip = changed & inside
                        if flip & set(xs):
                            sigma = {v: -v if abs(v) in flip else v for x in xs for v in (x,-x)}
                            transported, positions = relabel(before, xs, sigma)
                            assert positions == xs
                            stats['nonidentity'] += 1
                        else:
                            transported = before
                        assert tuple(transported) == tuple(after)
                        stats['interfaces'] += 1
                        stats['partial_inputs'] += len(before)
    # Dropping the first satisfaction can leave a residual. An extra use
    # of a private position can also invalidate the transport.
    def conflicts(block):
        return sum(x is None for x in tab(block, sorted(support(block))))
    premature = [conflicts([clause,(s*2,)]) for s in (1,-1)]
    reused = [conflicts([clause,(3,), (s*2,), (2,5)]) for s in (1,-1)]
    assert premature[0] != premature[1] and reused[0] != reused[1]
    return dict(stats, premature=premature, outside_use=reused)


def union_checks():
    # Every monotone binary response on all six sorted count pairs.
    keys = list(combinations(range(1, 5), 2))
    keys = [(a,b-1) for a,b in keys]
    A = {(1,2), (2,2), (2,3)}
    B = A | {(1,3)}
    tests = []
    for labels in product((1,2), repeat=len(keys)):
        table = dict(zip(keys, labels))
        if all(table[x] <= table[y] for x in keys for y in keys
               if all(i<=j for i,j in zip(x,y))):
            assert {table[x] for x in A} == {table[y] for y in B}
            tests.append(table)
    # An intermediate third value could be lost.
    ternary = {(a,b): (1 if b < 3 else 2 if a == 1 else 3) for a,b in keys}
    assert {ternary[x] for x in A} == {1,3} and {ternary[x] for x in B} == {1,2,3}
    return len(tests)


if __name__ == '__main__':
    print(json.dumps(dict(families=families(), nodes=node_checks(),
                          monotone_tests=union_checks()), indent=2, sort_keys=True))
