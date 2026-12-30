"""Independent orbit counts for supplied three-position binary fragments.
Also distinguish fixed declarations from deleting unused fresh positions.
"""
from collections import Counter
from itertools import combinations, product
from pathlib import Path
import json

from experiments.claude_n29_09_biip import K, one_table
from experiments.claude_n29_10_counts import TYPES

RESULTS = Path(__file__).parent.parent


def mark(N, bits):
    # Force private units positive. Only their swap remains.
    def key(perm):
        return tuple(sorted(tuple(sorted((1 if l > 0 else -1)*perm[abs(l)-1]
                                         for l in c)) for c in N))
    _, a, b = bits
    return bits[0], min(key((1, 2*a, 3*b)), key((1, 3*a, 2*b)))


def fibres():
    archive = json.loads((RESULTS/'n29-14-overlap/overlap.json').read_text())
    pool = [(i*s, j*t) for i, j in combinations((1, 2, 3), 2)
            for s, t in product((1, -1), repeat=2)]
    # For each of the eight supplied marks collect nonunit subsets and
    # all original unit masks it extends. Unhit masks are counted separately.
    hits = {}
    for bits in product((1, -1), repeat=3):
        model = {s*i for i, s in enumerate(bits, 1)}
        ok = [c for c in pool if model.intersection(c)]
        assert len(ok) == 9
        for mask in range(512):
            N = tuple(c for j, c in enumerate(ok) if mask >> j & 1)
            key = mark(N, bits)
            for keep in range(8):
                units = tuple(s*i for i, s in enumerate(bits, 1) if keep >> (i-1) & 1)
                hits.setdefault((N, units), set()).add(key)
    assert len(hits) == archive['satisfiable']
    assert len(set.union(*hits.values())) == archive['types']
    distributions = []
    for beta in (1, -1):
        types = {frozenset(t for t in values if t[0] == beta) for values in hits.values()}
        empty = frozenset()
        assert empty in types
        types.remove(empty)
        cases = Counter()
        for a, b in combinations(types, 2):
            z, w = sorted([len(a), len(b)])
            case = "disjoint" if not a & b else "nested" if a < b or b < a else "incomparable_overlapping"
            cases[case, z, w] += 1
        spec = archive['fibres'][str(beta)]
        assert len(types) == spec['fibres']
        for k in ('disjoint', 'nested', 'incomparable_overlapping'):
            assert sum(v for (c, a, b), v in cases.items() if c == k) == spec[k]
        distributions.append({f"{k}_{a}_{b}": n for (k, a, b), n in cases.items()})
    assert distributions[0] == distributions[1]
    return dict(originals=1 << 18, covered=len(hits), remaining=(1 << 18)-len(hits),
                incidences=sum(map(len, hits.values())), pairs_per_sign=distributions[0])


def deletion():
    def b(name, variables, clauses):
        return 1 if one_table(TYPES[name]+[(v,) for v in variables]+list(clauses)) else 2
    checks = {}
    for name in ('B', 'BI', 'X'):
        checks[name] = [b(name, (3,), rows) for rows in
                        [[], [(1, 3)], [(1, 3), (1, -3)]]]+[b(name, (), [])]
    assert checks == {'B': [1, 2, 1, 2], 'BI': [1, 1, 1, 2], 'X': [1, 2, 2, 1]}
    old = json.loads((RESULTS/'n29-15-deletions/deletions.json').read_text())
    # All support-preserving masks already have exactly the declared units.
    changed = {}
    for k in range(len(K)+1):
        for subset in combinations(K, k):
            if {3, 4, 5} <= {abs(l) for c in subset for l in c}:
                continue
            fixed = [b(name, (3, 4, 5), subset) for name in ('BI', 'IP')]
            assert fixed[0] == fixed[1]
            changed[str(list(subset))] = dict(fixed=fixed, pruned=old['K_subsets'][str(list(subset))])
    assert len(old['K_subsets']) == 32 and old['proper_separators'] == 0
    return dict(ordered_tests=checks, K_missing_names=changed)


if __name__ == "__main__":
    print(json.dumps(dict(overlap=fibres(), deletion=deletion()), sort_keys=True, indent=2))
