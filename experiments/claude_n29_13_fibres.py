"""N29-13: can a single pinned context isolate the new member of a larger fibre? (two private variables)

Setting: L = 1, D = 2, local exposure; boundary x = 1 fixed true, private y = 2 and z = 3. A completed type is a set of
nonunit records satisfied by the all-true model (normalized), with the units (1), (2), (3), modulo swapping y and z.
A fibre is the set of types realized at x = 1 by one original.

  * census, rebuilt independently: every set N of the 16 eligible nonunits and every subset of the private units as
    original constraints; the compatible sign choices of y, z give the types; fibre counts by size
    (expected 33,280 / 4,483 / 348 / 18);
  * the 18 four-type fibres and all their proper realizable subfibres (from the census); the nested pairs A < B among
    {subfibres} + {the fibre};
  * a nested pair is separated by a pinned context K when every type of A has the same minimum b on K and some added
    type has the other value. Contexts (positive units on their variables, fresh variables 4..6): X (none),
    A = (1,4,5), C1 = (1,4,5,-6), (1,5) and C2 = (1,-4,-5,-6), (1,4,6). The witness list below names one context per
    separated pair; every claimed separation is recomputed here with the exact one-class-per-arity decision of
    N29-09 (all groupings and exposures, so b = 2 is an all-grouping lower bound and b = 1 has a tree).

Writes experiments/results/n29-13-fibres/fibres.json.
"""
import itertools
import json
import sys
from collections import Counter
from pathlib import Path

from experiments.claude_n29_09_biip import one_table

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/n29-13-fibres'
TESTS = {'X': [], 'A': [(1, 4, 5)], 'C1': [(1, 4, 5, -6), (1, 5)], 'C2': [(1, -4, -5, -6), (1, 4, 6)]}
WITNESS = """
0.0.4.A 0.0.5.C1 0.0.8.A 0.1.4.A 0.1.6.A 0.1.8.A 0.2.5.C1 0.2.7.C1 0.2.8.A 0.3.6.A 0.3.7.C1 0.3.8.A 0.4.8.C2
0.5.8.A 0.7.8.A 4.0.8.A 4.1.6.A 4.1.8.A 4.2.7.A 4.2.8.A 4.3.6.A 4.3.7.A 4.3.8.A 4.4.8.A 4.5.8.A 7.0.4.A
7.0.5.C1 7.0.8.A 7.1.4.A 7.1.6.A 7.1.8.A 7.2.5.C1 7.2.7.C1 7.2.8.A 7.3.6.A 7.3.7.C1 7.3.8.A 7.4.8.C2 7.5.8.A
7.7.8.A 9.0.8.A 9.1.6.A 9.1.8.A 9.2.7.A 9.2.8.A 9.3.6.A 9.3.7.A 9.3.8.A 9.4.8.A 9.5.8.A 10.0.4.X 10.0.5.X
10.0.8.X 10.1.4.X 10.1.6.C1 10.1.8.X 10.2.5.X 10.2.7.A 10.2.8.X 10.3.6.C1 10.3.7.A 10.3.8.X 10.4.8.C1 10.5.8.A
10.6.8.X 10.7.8.X 11.0.4.C1 11.0.5.A 11.0.8.A 11.1.4.C1 11.1.6.C1 11.1.8.A 11.2.5.A 11.2.7.A 11.2.8.A
11.3.6.C1 11.3.7.A 11.3.8.A 11.4.8.A 11.5.8.C1 11.6.8.A 11.7.8.C1 12.0.4.A 12.0.5.A 12.0.8.A 12.1.4.A 12.1.6.A
12.1.8.A 12.2.5.A 12.2.7.A 12.2.8.A 12.3.6.A 12.3.7.A 12.3.8.A 12.4.8.C2 12.5.8.C1 12.7.8.C1 14.0.5.A 14.0.8.A
14.1.6.A 14.1.8.A 14.2.5.A 14.2.8.A 14.3.6.A 14.3.8.A 14.4.8.A 14.7.8.A 15.0.4.A 15.0.5.A 15.0.8.A 15.1.4.A
15.1.6.A 15.1.8.A 15.2.6.A 15.2.7.A 15.2.8.A 15.3.5.A 15.3.7.A 15.3.8.A 15.4.8.C2 15.6.8.C1 15.7.8.C1 16.0.5.A
16.0.8.A 16.1.6.A 16.1.8.A 16.2.5.A 16.2.8.A 16.3.6.A 16.3.8.A 16.4.8.A 16.7.8.A 17.0.4.A 17.0.8.A 17.1.4.A
17.1.6.C1 17.1.8.A 17.2.7.A 17.2.8.A 17.3.6.C1 17.3.7.A 17.3.8.A 17.4.8.C2 17.5.8.A 17.6.8.A 17.7.8.C1
"""
ELIG = [c for w in (2, 3) for S in itertools.combinations((1, 2, 3), w)
        for c in (tuple(s * v for s, v in zip(sg, S)) for sg in itertools.product((1, -1), repeat=w)) if any(l > 0 for l in c)]


def flip(c, sy, sz):
    m = {1: 1, 2: sy, 3: sz}
    return tuple(sorted((m[abs(l)] * l for l in c), key=abs))


def swap(c):
    m = {1: 1, 2: 3, 3: 2}
    return tuple(sorted(((1 if l > 0 else -1) * m[abs(l)] for l in c), key=abs))


def canon(N):
    return min(tuple(sorted(N)), tuple(sorted(swap(c) for c in N)))


def census():
    fibres = set()
    for k in range(len(ELIG) + 1):
        for N in itertools.combinations(ELIG, k):
            for units in itertools.product((0, 1), repeat=2):
                types = set()
                for sy, sz in itertools.product((1, -1), repeat=2):
                    if units[0] and sy < 0 or units[1] and sz < 0:
                        continue
                    a = {1: True, 2: sy > 0, 3: sz > 0}
                    if all(any(a[abs(l)] == (l > 0) for l in c) for c in N):
                        types.add(canon([flip(c, sy, sz) for c in N]))
                fibres.add(frozenset(types))
    return fibres


CACHE = {}


def value(t, name):
    if (t, name) not in CACHE:
        G = TESTS[name]
        vs = sorted({abs(l) for c in G for l in c} - {1})
        CACHE[t, name] = 1 if one_table([(1,), (2,), (3,)] + list(t) + [(v,) for v in vs] + G) else 2
    return CACHE[t, name]


def main():
    fibres = census()
    sizes = Counter(len(f) for f in fibres if f)
    four = sorted([f for f in fibres if len(f) == 4], key=lambda f: sorted(f))
    chains = [sorted([g for g in fibres if g < F], key=lambda g: (len(g), sorted(g))) + [F] for F in four]
    sub_shapes = Counter(tuple(sorted(Counter(len(g) for g in ch[:-1]).items())) for ch in chains)
    pairs = [(fi, ai, bi) for fi, ch in enumerate(chains) for ai, A in enumerate(ch) for bi, B in enumerate(ch) if A < B]
    wit = {tuple(map(int, w.split('.')[:3])): w.split('.')[3] for w in WITNESS.split()}
    verified, rows = 0, []
    for (fi, ai, bi), name in sorted(wit.items()):
        A, B = chains[fi][ai], chains[fi][bi]
        va = {value(t, name) for t in A}
        c = va.pop() if len(va) == 1 else None
        added = [p for p in sorted(B - A) if c is not None and value(p, name) != c]
        ok = c is not None and bool(added)
        verified += ok
        rows.append(dict(fibre=fi, smaller=[list(map(list, t)) for t in sorted(A)], added=list(map(list, added[0])) if ok else None,
                         context=name, constant=c))
    open_pairs = [p for p in pairs if p not in wit]
    shape = lambda p: (len(chains[p[0]][p[1]]), len(chains[p[0]][p[2]]))
    out = dict(fibre_sizes=dict(sorted(sizes.items())), four_type_fibres=len(four),
               subfibre_shapes=[dict(shape=[list(s) for s in k], fibres=v) for k, v in sub_shapes.items()],
               nested_pairs=len(pairs), nested_by_shape=dict((f'{a}<{b}', n) for (a, b), n in sorted(Counter(map(shape, pairs)).items())),
               separated=verified, separated_by_context=dict(Counter(r['context'] for r in rows)),
               open=len(open_pairs), open_by_shape=dict((f'{a}<{b}', n) for (a, b), n in sorted(Counter(map(shape, open_pairs)).items())),
               witnesses=rows, evaluations=len(CACHE))
    print(json.dumps({k: v for k, v in out.items() if k != 'witnesses'}), flush=True)
    ok = dict(sorted(sizes.items())) == {1: 33280, 2: 4483, 3: 348, 4: 18} and len(pairs) == 288
    ok &= verified == len(wit) == 146
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'fibres.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
