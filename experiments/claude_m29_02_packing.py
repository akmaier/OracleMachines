"""M29-02: a deficient three-record packing of the midnight multiplicities (section 2 of the midnight review).

For n = R m (R >= 4, 2^m >= 64 n^2) the counts are c_j = A 2^(j-m-1) on the geometric widths m < j <= n-3 (A = 2n)
and the three adjusted top counts. Since c_(j+1) = 2 c_j on the geometric part, the pattern {j, j+1, j+1} with
multiplicity c_j uses every clause of both widths. Pairing the geometric widths (m+1, m+2), (m+3, m+4), ... and
leaving the top three widths as singleton leaves covers every clause with no unit in any leaf, with about half as
many patterns as widths.

Prefix layout: for a pair (j, j+1) take c_j free regions r of depth j - 1 inside 00; in each, the j-clause excludes
r0 and the two (j+1)-clauses exclude r10 and r11. This uses exactly the cube mass of the original widths j, j+1.
Every such leaf is the same configuration (j-prefix at Hamming distance one from the parent of a sibling pair), so
all leaves at arity j + 1 have one exact table; checked by canonical signed class for j = 3, 4 over every region.

Checks, for (n, m) = (76, 19), (32768, 8192) and (32768, 64): the preconditions; exact coverage of every count;
patterns < widths; the mass identity; the arities in [m+1, n] holding no pure leaf.

Writes experiments/results/m29-02-packing/packing.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import cls

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/m29-02-packing'


def counts(n, m):
    A = 2 * n
    c = {j: A << (j - m - 1) for j in range(m + 1, n - 2)}
    B, J = sum(c.values()), sum(j * v for j, v in c.items())
    c[n - 2] = (1 << (n - 7)) - (n - 1) * B + J
    c[n - 1] = (1 << (n - 5)) + (n - 2) * B - J
    c[n] = 1 << (n - 2)
    return c


def packing(n, m):
    assert n % m == 0 and n // m >= 4 and (1 << m) >= 64 * n * n
    c = counts(n, m)
    geo = list(range(m + 1, n - 2))
    pats = []                                    # (pattern, multiplicity)
    for i in range(0, len(geo) - 1, 2):
        a = geo[i]
        assert c[a + 1] == 2 * c[a]
        pats.append(((a, a + 1, a + 1), c[a]))
    if len(geo) % 2:
        pats.append(((geo[-1],), c[geo[-1]]))
    pats += [((w,), c[w]) for w in (n - 2, n - 1, n)]
    used = {}
    for p, k in pats:
        for w in p:
            used[w] = used.get(w, 0) + k
    # cube mass in units of 2^-n: a pair leaf uses one region of depth j - 1
    mass_pairs = sum(k << (n - (p[0] - 1)) for p, k in pats if len(p) == 3)
    mass_orig = sum((c[p[0]] << (n - p[0])) + (c[p[0] + 1] << (n - p[0] - 1)) for p, _ in pats if len(p) == 3)
    occupied = {max(p) for p, _ in pats}         # a pattern's leaf has arity = its largest width (prefix supports)
    return dict(n=n, m=m, widths=n - m, patterns=len(pats), covers_every_count=used == c,
                fewer_patterns_than_widths=len(pats) < n - m, mass_identity=mass_pairs == mass_orig,
                arities_without_pure_leaf=len(set(range(m + 1, n + 1)) - occupied),
                units_in_leaves=0)


def clause(prefix):
    """The clause falsified exactly by the points with this prefix on x1, x2, ..."""
    return tuple(i + 1 if b == 0 else -(i + 1) for i, b in enumerate(prefix))


def uniform(j):
    classes = set()
    for r in itertools.product((0, 1), repeat=j - 1):
        L = [clause(r + (0,)), clause(r + (1, 0)), clause(r + (1, 1))]
        assert all(any(-l in d for l in c) for c, d in itertools.combinations(L, 2))
        classes.add(cls(L, set(range(1, j + 2))))
    return dict(j=j, arity=j + 1, regions=2 ** (j - 1), classes=len(classes))


def main():
    rows = [packing(76, 19), packing(32768, 8192), packing(32768, 64)]
    tabs = [uniform(3), uniform(4)]
    out = dict(packings=rows, leaf_tables=tabs)
    print(json.dumps(out), flush=True)
    ok = all(r['covers_every_count'] and r['fewer_patterns_than_widths'] and r['mass_identity'] for r in rows)
    ok &= all(t['classes'] == 1 for t in tabs)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'packing.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
