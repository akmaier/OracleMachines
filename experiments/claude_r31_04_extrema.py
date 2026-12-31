"""R31-04: families on the two identical triples (x,a,b,c), (x,d,e,f) with positive private counts.

Types T_ij (i <= j, 1 <= i, j <= 3): i true private literals on the first triple and j on the second. The December 31
midnight lemma orders them by componentwise comparison of the sorted pairs (lowering one positive count), giving the
poset 11 < 12 < 13 < 23 < 33, 12 < 22 < 23, with 13 and 22 incomparable.

Abstract part (exact): every original fixes each private position to true, false or free; at a fixed boundary sign
its fibre with positive counts is {sorted(i, j)} over i in the attainable counts of the first triple and j of the
second (both at least 1). For all realizable nonempty fibres:
  * the abstract increasing binary tests are the up-sets U of the poset; the response of a fibre A to U is the set
    {1 if t not in U else 2 : t in A}; fibres are abstractly equivalent iff they agree on every up-set, which is the
    case iff they have the same up-closure and the same down-closure;
  * count the fibres, the abstract classes, the classes with more than one fibre (merged by every increasing test),
    and the pairs of classes; for each pair of distinct classes, the separating up-sets.
Certified columns (exact local decisions, N29-09): b(T_ij + K) for the six types and four pinned contexts:
beta = -1 and beta = +1 with no context clause, and beta = +1 with (-x, z), (z) and beta = -1 with (x, z), (z).
Each column is checked to be increasing on the poset (as the lemma requires); its up-set {t : b = 2} is recorded and
the pairs of abstract classes that it separates are counted.

Writes experiments/results/r31-04-extrema/extrema.json.  About 25 minutes.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_n29_09_biip import one_table

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/r31-04-extrema'
TYPES = [(1, 1), (1, 2), (1, 3), (2, 2), (2, 3), (3, 3)]


def leq(s, t):
    return s[0] <= t[0] and s[1] <= t[1]


def upsets():
    out = []
    for mask in range(1 << len(TYPES)):
        U = {TYPES[k] for k in range(len(TYPES)) if mask >> k & 1}
        if all(t in U for s in U for t in TYPES if leq(s, t)):
            out.append(frozenset(U))
    return out


def fibres():
    counts = set()
    for pins in itertools.product('TF*', repeat=3):
        t, f = pins.count('T'), pins.count('*')
        counts.add(frozenset(c for c in range(t, t + f + 1) if c >= 1))
    counts.discard(frozenset())
    fib = set()
    for c1 in counts:
        for c2 in counts:
            fib.add(frozenset(tuple(sorted((i, j))) for i in c1 for j in c2))
    return sorted(fib, key=lambda f: sorted(f))


def response(A, U):
    return frozenset(2 if t in U else 1 for t in A)


def column(beta, ctx):
    out = {}
    for i, j in TYPES:
        c1 = (1,) + tuple(v if k < i else -v for k, v in enumerate((2, 3, 4)))
        c2 = (1,) + tuple(v if k < j else -v for k, v in enumerate((5, 6, 7)))
        R = [c1, c2, (beta,)] + [(v,) for v in range(2, 8)] + ctx
        out[(i, j)] = 1 if one_table(R) else 2
        print(beta, ctx, (i, j), out[(i, j)], flush=True)
    return out


def main():
    U_all = upsets()
    fib = fibres()
    cls = {}
    for A in fib:
        key = tuple(response(A, U) for U in U_all)
        cls.setdefault(key, []).append(A)
    classes = list(cls.values())
    merged = [c for c in classes if len(c) > 1]
    sep = {}
    for (a, ca), (b, cb) in itertools.combinations(enumerate(classes), 2):
        A, B = ca[0], cb[0]
        sep[(a, b)] = [U for U in U_all if response(A, U) != response(B, U)]
    cols = {}
    for name, beta, ctx in (('beta-1', -1, []), ('beta+1', 1, []),
                            ('beta+1_(-x,z)', 1, [(8,), (-1, 8)]), ('beta-1_(x,z)', -1, [(8,), (1, 8)])):
        cols[name] = column(beta, ctx)
    ok = True
    realized = {}
    for name, col in cols.items():
        ok &= all(col[s] <= col[t] for s in TYPES for t in TYPES if leq(s, t))
        realized[name] = sorted(''.join(map(str, t)) for t in TYPES if col[t] == 2)
    real_sets = [frozenset(t for t in TYPES if cols[n][t] == 2) for n in cols]
    settled = sum(any(U in real_sets for U in us) for us in sep.values())
    data = dict(poset_upsets=len(U_all), fibres=len(fib), abstract_classes=len(classes),
                classes_with_several_fibres=[[sorted(''.join(map(str, t)) for t in A) for A in c] for c in merged],
                class_pairs=len(sep), pairs_separated_by_certified_columns=settled,
                columns={n: {''.join(map(str, t)): v for t, v in c.items()} for n, c in cols.items()},
                column_upsets=realized, columns_increasing=ok)
    print(json.dumps(dict((k, v) for k, v in data.items() if k != 'columns'), sort_keys=True), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'extrema.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
