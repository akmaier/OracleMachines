"""M29-01: which width multisets of at most three disjoint clauses does the exact signed table identify?

A pure leaf is a set of at most three distinct nonunit clauses, pairwise clashing (disjoint falsifying sets), with its
whole support exposed. Invariants of its exact signed table used here:
  * j - 1, the least size of an active input (conflict or a new force), j the shortest width;
  * the conflicting fraction of total inputs, the sum of 2^-w over the widths;
  * the set of sizes of the minimal active inputs (no active proper sub-input).

Checks:
  * arithmetic, widths 2..W: the pair (j, fraction) identifies every multiset except exactly the pairs
    {j, a, a} ~ {j, a - 1} with a - 1 >= j;
  * exact tables, n <= 4 (unit propagation through the unchanged table helper): on every pure leaf the minimal active
    inputs are the minimal clause faces, and (fraction, minimal active sizes) determines the multiset;
  * faces only, n = 5, 6: (fraction, minimal face sizes) determines the multiset on every pure leaf with a shortest
    clause fixed to x1 .. xj;
  * an explicit pair {2, 3, 3} / {2, 2} at arity 3 with equal j and fraction, compared by canonical signed class.

Writes experiments/results/m29-01-triples/triples.json.
"""
import itertools
import json
import sys
from fractions import Fraction
from pathlib import Path

from experiments.claude_k28_01_single import cls, tab

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/m29-01-triples'


def coarse(W=16):
    ms = [m for k in (1, 2, 3) for m in itertools.combinations_with_replacement(range(2, W + 1), k)]
    key = {}
    for m in ms:
        key.setdefault((m[0], sum(Fraction(1, 2 ** w) for w in m)), []).append(m)
    amb = sorted(tuple(v) for v in key.values() if len(v) > 1)
    expected = sorted(((j, a - 1), (j, a, a)) for j in range(2, W + 1) for a in range(j + 1, W + 1))
    return dict(widths=[2, W], multisets=len(ms), ambiguous_pairs=len(amb), ambiguity_is_exactly_j_a_a=amb == expected)


def clauses(n):
    out = []
    for w in range(2, n + 1):
        for sup in itertools.combinations(range(1, n + 1), w):
            for s in itertools.product((1, -1), repeat=w):
                out.append(tuple(x * t for x, t in zip(sup, s)))
    return out


def clash(c, d):
    return any(-l in d for l in c)


def leaves(n):
    """Pure leaves on support exactly 1..n with a shortest clause equal to (1, .., j); widths >= j."""
    allc = clauses(n)
    for j in range(2, n + 1):
        c1 = tuple(range(1, j + 1))
        rest = [c for c in allc if len(c) >= j and c != c1 and clash(c, c1)]
        yield (c1,)
        for k in (1, 2):
            for more in itertools.combinations(rest, k):
                if k == 2 and not clash(*more):
                    continue
                yield (c1,) + more


def full(L, n):
    return {abs(l) for c in L for l in c} == set(range(1, n + 1))


def faces(L):
    fs = {frozenset(-x for x in c if x != l) for c in L for l in c}
    return {f for f in fs if not any(g < f for g in fs)}


def fraction(L):
    return sum(Fraction(1, 2 ** len(c)) for c in L)


def active_minimal(L, n):
    xs = list(range(1, n + 1))
    t = tab(L, xs)
    act = set()
    for a, v in zip(itertools.product((-1, 0, 1), repeat=n), t):
        if v is None or v:
            act.add(frozenset(s * x for s, x in zip(a, xs) if s))
    return {f for f in act if not any(g < f for g in act)}


def exact(nmax=4):
    rows, ok_faces, keymap = 0, True, {}
    for n in range(2, nmax + 1):
        for L in leaves(n):
            if not full(L, n):
                continue
            rows += 1
            mins = active_minimal(L, n)
            ok_faces &= mins == faces(L)
            key = (n, fraction(L), tuple(sorted({len(f) for f in mins})))
            keymap.setdefault(key, set()).add(tuple(sorted(len(c) for c in L)))
    return dict(n=[2, nmax], leaves=rows, minimal_active_are_minimal_faces=ok_faces,
                keys=len(keymap), key_determines_multiset=all(len(v) == 1 for v in keymap.values()))


def combinatorial(ns=(5, 6)):
    out = []
    for n in ns:
        rows, keymap, coarse_amb = 0, {}, {}
        for L in leaves(n):
            if not full(L, n):
                continue
            rows += 1
            ms = tuple(sorted(len(c) for c in L))
            f = fraction(L)
            keymap.setdefault((f, tuple(sorted({len(x) for x in faces(L)}))), set()).add(ms)
            coarse_amb.setdefault((ms[0], f), set()).add(ms)
        out.append(dict(n=n, leaves=rows, coarse_ambiguous_keys=sum(len(v) > 1 for v in coarse_amb.values()),
                        key_determines_multiset=all(len(v) == 1 for v in keymap.values())))
    return out


def witness():
    A = [(1, 2), (-1, 3)]
    B = [(1, 2), (-1, -2, 3), (-1, 2, 3)]
    xs = {1, 2, 3}
    at = list(itertools.product((-1, 0, 1), repeat=3)).index((1, 0, 0))   # x1 true: A forces x3, B nothing
    return dict(two=A, three=B, same_j=min(map(len, A)) == min(map(len, B)), same_fraction=fraction(A) == fraction(B),
                classes_differ=cls(A, xs) != cls(B, xs),
                minimal_active_sizes=[sorted({len(f) for f in active_minimal(L, 3)}) for L in (A, B)],
                separating_input_x1_true=[tab(L, [1, 2, 3])[at] for L in (A, B)])


def main():
    a = coarse()
    b = exact()
    c = combinatorial()
    d = witness()
    out = dict(coarse=a, exact_tables=b, faces_only=c, witness=d)
    print(json.dumps(out), flush=True)
    ok = a['ambiguity_is_exactly_j_a_a'] and b['minimal_active_are_minimal_faces'] and b['key_determines_multiset']
    ok &= all(r['key_determines_multiset'] and r['coarse_ambiguous_keys'] > 0 for r in c)
    ok &= d['same_fraction'] and d['classes_differ'] and d['minimal_active_sizes'] == [[1], [1, 2]]
    ok &= d['separating_input_x1_true'] == [(3,), ()]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'triples.json').write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
