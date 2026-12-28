"""L28-04: completed models at larger caps.

A satisfiable original F is paired with each completed model a as the marked record set M(F, a) = F + {(l) : l in a},
duplicate units merged, the original records marked. b is the least number of classes at one arity over trees with
leaves of at most L records and nodes of at most D children, under every permitted exposure (K28-03 dynamic
program); the SAT spectrum is {b(M(F, a)) : a a model of F}.

Checks:
  * census of every satisfiable original on at most three variables with at most five clauses (up to signed
    renaming), at (L, D) = (1, 2), (2, 2), (1, 3), (2, 3), (3, 3): which spectra occur, smallest mixed examples;
  * the star F_2 and the single clause (x1 | x2 | x3) at each cap pair;
  * the cube minus one point on three variables (one model) needs two at all four cap pairs, and the size at which
    the counting proof applies for every (L, D) up to (8, 16);
  * the empty original and the one-unit original;
  * marked versus unmarked symmetries on the noon four-cycle with a unit: the two models with one false vertex
    opposite or adjacent are identified unmarked, not marked; and in general the marked symmetries are exactly the
    symmetries of F fixing a (checked on every original of the census).

Writes experiments/results/l28-04-models/models.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import options, cube
from experiments.claude_k28_03_caps import dpc

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/l28-04-models'
CAPS = [(1, 2), (2, 2), (1, 3), (2, 3), (3, 3)]
BC = {}


def b(R, L, D):
    R = tuple(sorted(set(R)))
    if (R, L, D) not in BC:
        if not R:
            BC[(R, L, D)] = 1
        else:
            o = options(list(R))
            BC[(R, L, D)] = next(c for c in (1, 2, 3) if dpc(list(R), c, o, L, D))
    return BC[(R, L, D)]


def models(F, n):
    return [p for p in itertools.product((1, -1), repeat=n) if all(any(p[abs(l) - 1] * l > 0 for l in c) for c in F)]


def completed(F, p):
    return sorted(set(F) | {(s * (i + 1),) for i, s in enumerate(p)})


def group(n):
    V = range(1, n + 1)
    return [{s * v: s * sg[i] * q[i] for i, v in enumerate(V) for s in (1, -1)}
            for q in itertools.permutations(V) for sg in itertools.product((1, -1), repeat=n)]


def setkey(S):
    return frozenset(tuple(sorted(c, key=abs)) for c in S)


def img(g, S):
    return setkey([[g[l] for l in c] for c in S])


def spectrum(F, n, L, D):
    return sorted({b(completed(F, p), L, D) for p in models(F, n)})


def census():
    n = 3
    V = range(1, n + 1)
    OM = [tuple(s * v for s, v in zip(sg, c)) for k in range(1, n + 1) for c in itertools.combinations(V, k)
          for sg in itertools.product((1, -1), repeat=k)]
    G = group(n)
    seen, rows = set(), []
    sym_ok = True
    for k in range(1, 6):
        for F in itertools.combinations(OM, k):
            nv = len({abs(l) for c in F for l in c})
            if {abs(l) for c in F for l in c} != set(range(1, nv + 1)) or not models(F, nv):
                continue
            key = min(tuple(sorted(tuple(sorted((g[l] for l in c), key=abs)) for c in F)) for g in group(nv))
            if (nv, key) in seen:
                continue
            seen.add((nv, key))
            rows.append(dict(n=nv, original=[list(c) for c in F],
                             **{f'L{L}D{D}': spectrum(F, nv, L, D) for L, D in CAPS}))
            # marked symmetries = Aut(F) fixing a, for every model
            Gn = group(nv)
            aut = [g for g in Gn if img(g, F) == setkey(F)]
            for p in models(F, nv):
                M = completed(F, p)
                marked = [g for g in Gn if img(g, F) == setkey(F) and img(g, M) == setkey(M)]
                stab = [g for g in aut if tuple(sorted((g[s * (i + 1)] for i, s in enumerate(p)), key=abs)) ==
                        tuple(s * (i + 1) for i, s in enumerate(p))]
                sym_ok &= len(marked) == len(stab) and all(g in stab for g in marked)
    summary = {}
    for L, D in CAPS:
        c = {}
        for r in rows:
            c[str(r[f'L{L}D{D}'])] = c.get(str(r[f'L{L}D{D}']), 0) + 1
        mixed = [r['original'] for r in rows if len(r[f'L{L}D{D}']) > 1]
        summary[f'L{L}D{D}'] = dict(spectra=c, smallest_mixed=mixed[:3])
    return rows, summary, sym_ok


def named():
    out = {}
    for name, F, n in (('star2', [(1, 2), (1, 3)], 3), ('clause3', [(1, 2, 3)], 3),
                       ('cube3_minus_point', [c for c in cube(3) if c != (-1, -2, -3)], 3)):
        out[name] = {f'L{L}D{D}': spectrum(F, n, L, D) for L, D in CAPS}
        out[name]['models'] = len(models(F, n))
    out['empty'] = {f'L{L}D{D}': [b([], L, D)] for L, D in CAPS}
    out['one_unit'] = {f'L{L}D{D}': spectrum([(1,)], 1, L, D) for L, D in CAPS}
    return out


def cube_sizes():
    """Least n with 2^n - 1 > nL (some leaf holds only full clauses) and 2^n - 1 > DL (the large child beats a
    pure leaf): then the cube minus a point forces two classes at arity n for its single model."""
    rows = []
    for L in range(1, 9):
        for D in range(2, 17):
            n = 2
            while not (2 ** n - 1 > n * L and 2 ** n - 1 > D * L):
                n += 1
            rows.append(dict(L=L, D=D, n=n))
    return rows


def four_cycle():
    F = [(1,), (1, 2), (2, 3), (3, 4), (1, 4)]
    a3 = (1, 1, -1, 1)
    a4 = (1, 1, 1, -1)
    G = group(4)
    M3, M4 = completed(F, a3), completed(F, a4)
    unmarked = any(img(g, M3) == setkey(M4) for g in G)
    marked = any(img(g, M3) == setkey(M4) and img(g, F) == setkey(F) for g in G)
    return dict(original=[list(c) for c in F], models=[list(a3), list(a4)], unmarked_identified=unmarked,
                marked_identified=marked, b={f'L{L}D{D}': [b(M3, L, D), b(M4, L, D)] for L, D in CAPS})


def main():
    rows, summary, sym_ok = census()
    print(json.dumps(summary), flush=True)
    nm = named()
    print(json.dumps(nm), flush=True)
    fc = four_cycle()
    print(json.dumps(fc), flush=True)
    out = dict(census_summary=summary, census=rows, named=nm, cube_sizes=cube_sizes(), four_cycle=fc,
               marked_symmetries_equal_stabilizers=sym_ok)
    ok = sym_ok and fc['unmarked_identified'] and not fc['marked_identified']
    ok &= all(nm['cube3_minus_point'][f'L{L}D{D}'] == [2] for L, D in CAPS if L <= 2)
    ok &= all(v == [1] for v in nm['empty'].values()) and all(v == [1] for v in nm['one_unit'].values())
    ok &= nm['star2']['L1D2'] == [1, 2]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'models.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
