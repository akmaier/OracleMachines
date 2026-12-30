"""Cross-check N29-18 using supplied completed records and the earlier table checker.
Run with python3 -B -m experiments.results.cnf-opus-dec31-midnight-review.fibres.
"""
from collections import Counter
from functools import lru_cache
from importlib import import_module
from itertools import combinations, product
import json
from pathlib import Path

from experiments.claude_n29_14_overlap import canon

mid = import_module("experiments.results.cnf-opus-dec30-midnight-review.nested")
support = mid.morning.support
tab = mid.morning.tab
source = Path(__file__).parent.parent / "n29-18-fibres/fibres.json"


def census():
    # Generate from marked models and subsets of their nine compatible binaries.
    groups = {}
    for y, z in product((2, -2), (3, -3)):
        mark = (1, y, z)
        pairs = [(a, b) for i, j in combinations(mark, 2)
                 for a, b in ((i, j), (i, -j), (-i, j))]
        for mask in range(512):
            core = tuple(p for i, p in enumerate(pairs) if mask >> i & 1)
            key = canon(core + tuple((u,) for u in mark))
            for signs in product((0, 1), repeat=2):
                pin = tuple(u*v for u, v in zip(mark[1:], signs))
                groups.setdefault((tuple(sorted(core)), pin), set()).add(key)
    return {frozenset(g) for g in groups.values() if len(g) == 2}


def upper(rows):
    # Find sufficient certificates with each previously seen arity checked
    # against its reference table. Only the replay is needed for correctness.
    n = len(rows)
    full = (1 << n)-1
    @lru_cache(None)
    def sub(mask):
        return [r for i, r in enumerate(rows) if mask >> i & 1]
    @lru_cache(None)
    def sup(mask):
        return support(sub(mask))
    @lru_cache(None)
    def label(mask, xs):
        return tab(sub(mask), xs)
    @lru_cache(None)
    def same(mask, xs, old, ys):
        a = label(mask, xs)
        b = label(old, ys)
        zero = len(a)//2
        if len(a[zero]) != len(b[zero]) or sum(o is None for o in a) != sum(o is None for o in b):
            return False
        return mid.equiv(a, list(xs), b, list(ys))

    fixed = {len(row): (1 << i, tuple(sorted(map(abs, row)))) for i, row in enumerate(rows)}
    # All one-record leaves of a given width are signed isomorphic.
    failed = set()
    def visit(mask, refs):
        if not mask & (mask-1):
            yield mask.bit_length(), refs
            return
        state = mask, tuple(sorted(refs.items()))
        if state in failed:
            return
        produced = False
        S = sup(mask)
        shared = S & sup(full ^ mask)
        for k in ([0] if mask == full else range(len(S),len(shared)-1,-1)):
            for extra in combinations(sorted(S-shared), k-len(shared)):
                xs = tuple(sorted(shared.union(extra)))
                if k in fixed and k >= 2 and any(len(c)==1 for c in sub(mask) if abs(c[0]) in xs):
                    continue
                if k in refs and not same(mask, xs, *refs[k]):
                    continue
                new = refs if k in refs else {**refs, k: (mask, xs)}
                left = (mask-1) & mask
                while left:
                    right = mask ^ left
                    if left > right:
                        for a, ar in visit(left, new):
                            for b, br in visit(right, ar):
                                produced = True
                                yield [a, b, ''.join(map(str, xs))], br
                    left = (left-1) & mask
        if not produced:
            failed.add(state)
    return next(visit(full, fixed))[0]


def check():
    saved = json.loads(source.read_text())
    def decode(text):
        return tuple(map(tuple, json.loads(text)))
    sets = {frozenset(map(decode, f)) for f in saved["fibres"]}
    M = {decode(t): tuple(v) for t, v in saved["minima"].items()}
    assert census() == sets and set.union(*(set(f) for f in sets)) == set(M)
    single = {tuple(x for x in xyz if x) for xyz in product((0, 1, -1), (0, 4, -4), (0, 5, -5))
              if sum(bool(x) for x in xyz) >= 2 and max(xyz) > 0}
    columns = {'X': (), 'Z': (1, 4), 'A': (1, 4, 5), 'M': (-1, 4, 5)}
    columns.update({'s'+str(c): c for c in single})
    assert len(single) == 16 and set(columns) == set(saved['columns'])
    def perm(c, swap):
        return tuple(sorted((x if abs(x) < 4 or not swap else
                             (9-abs(x))*(1 if x > 0 else -1) for x in c), key=abs))
    orbits = [min(perm(columns[k], False), perm(columns[k], True)) for k in saved['columns']]
    stats = Counter()
    for core, row in M.items():
        values = {}
        for c, claim in zip(orbits, row):
            if c not in values:
                rows = list(core)+[(x,) for x in sorted(support([c])-{1})]+([c] if c else [])
                if claim == 2:
                    result = mid.morning.signature_check(rows, False)
                    assert result['root_states'] == 0
                    stats['lower_subsets'] += result['subsets']
                    stats['lower'] += 1
                else:
                    assert claim == 1
                    stats['partial_inputs'] += mid.one(rows, upper(rows))
                    stats['upper'] += 1
                values[c] = claim
        assert tuple(values[c] for c in orbits) == row
    patterns = set(M.values())
    def answers(f):
        return tuple(frozenset(v) for v in zip(*(M[t] for t in f)))
    pairs = Counter()
    def nonunits(f):
        keys = {canon([c for c in t if len(c)>1]) for t in f}
        assert len(keys) == 1
        return keys.pop()

    for a, b in combinations(sets, 2):
        if a & b:
            continue
        assert nonunits(a) != nonunits(b)
        common = [j for j, (x, y) in enumerate(zip(answers(a), answers(b))) if x == y]
        profiles = {tuple(M[t][j] for j in common) for t in a | b}
        pairs[len(common)==len(orbits), len(profiles)] += 1
    assert sum(pairs.values()) == 1268 and max(k for _, k in pairs) == 2
    assert sum(v for (all_equal, _), v in pairs.items() if all_equal) == 437
    assert saved['result']['profiles'] == len(patterns) == 5
    return dict(types=len(M), fibres=len(sets), distinct_profiles=len(patterns),
                labelled_columns=len(orbits), fresh_orbits=len(set(orbits)), **stats,
                profiles_on_agreeing_columns={str(k): v for k, v in sorted(pairs.items())})


if __name__ == '__main__':
    print(json.dumps(check(), indent=2, sort_keys=True))
