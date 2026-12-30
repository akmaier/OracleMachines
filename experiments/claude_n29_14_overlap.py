"""N29-14: what an overlap of fibres implies, checked on the domain x = 1 with two private variables 2, 3.

Originals: all 2^18 sets of clauses of width 1 or 2 on {1, 2, 3} (6 units, 12 binary clauses). A completed type at
boundary value beta is the completed record set (original plus model units, merged) modulo signed renamings of the
private variables (x fixed). Checks:
  * every completed type determines the nonunit records of every original producing it, up to such a renaming
    (so originals sharing a type have equal nonunits up to private signed renaming);
  * for each satisfiable original and beta, the number of distinct types in the fibre equals the number of orbits of
    Aut(N) (renamings fixing x with sigma(N) = N) on the models of N inside the subcube fixed by the original's units
    with x = beta;
  * counts: distinct nonunit classes, distinct fibres, pairs of distinct fibres at the same beta that overlap without
    containment (incomparable overlapping), that are nested, and that are disjoint; and among nested pairs and
    incomparable pairs, how many have every type in their symmetric difference... (reported only).

Writes experiments/results/n29-14-overlap/overlap.json.
"""
import itertools
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/n29-14-overlap'
PRIV = (2, 3)
RENAMES = []
for perm in itertools.permutations(PRIV):
    for sg in itertools.product((1, -1), repeat=2):
        m = {1: 1}
        for v, w, s in zip(PRIV, perm, sg):
            m[v] = s * w
        RENAMES.append(m)


def ren(c, m):
    return tuple(sorted(((1 if l > 0 else -1) * m[abs(l)] for l in c), key=lambda l: (abs(l), l)))


def canon(rs):
    return min(tuple(sorted(ren(c, m) for c in rs)) for m in RENAMES)


def main():
    lits = [l for v in (1, 2, 3) for l in (v, -v)]
    units = [(l,) for l in lits]
    bins = [(a, b) for a, b in itertools.combinations(lits, 2) if abs(a) != abs(b)]
    clauses = units + bins
    assert len(clauses) == 18
    type_nonunits = {}
    fibres = {1: set(), -1: set()}
    orbit_ok, sat = True, 0
    nclasses = set()
    for mask in range(1 << 18):
        F = [clauses[i] for i in range(18) if mask >> i & 1]
        N = [c for c in F if len(c) == 2]
        U = [c for c in F if len(c) == 1]
        cN = canon(N) if N else ()
        aut = [m for m in RENAMES if sorted(ren(c, m) for c in N) == sorted(N)]
        any_model = False
        for beta in (1, -1):
            fib, models = set(), []
            for a in itertools.product((1, -1), repeat=2):
                val = {1: beta, 2: a[0], 3: a[1]}
                if not all(any((l > 0) == (val[abs(l)] > 0) for l in c) for c in F):
                    continue
                models.append(val)
                comp = set(F) | {(val[v] * v,) for v in (1, 2, 3)}
                t = canon(comp)
                fib.add(t)
                type_nonunits.setdefault(t, set()).add(cN)
            if models:
                any_model = True
                orbits = set()
                for val in models:
                    imgs = []
                    for m in aut:
                        im = {abs(m[v]): val[v] * (1 if m[v] > 0 else -1) for v in (2, 3)}
                        imgs.append((im[2], im[3]))
                    orbits.add(min(imgs))
                orbit_ok &= len(orbits) == len(fib)
                fibres[beta].add(frozenset(fib))
        if any_model:
            sat += 1
            nclasses.add(cN)
    determined = all(len(v) == 1 for v in type_nonunits.values())
    stats = {}
    for beta in (1, -1):
        fl = sorted(fibres[beta], key=lambda f: sorted(f))
        inc = nest = disj = 0
        example = None
        for A, B in itertools.combinations(fl, 2):
            if A & B:
                if A <= B or B <= A:
                    nest += 1
                else:
                    inc += 1
                    if example is None:
                        example = [sorted([list(map(list, t)) for t in A]), sorted([list(map(list, t)) for t in B])]
            else:
                disj += 1
        stats[str(beta)] = dict(fibres=len(fl), max_fibre=max(len(f) for f in fl), incomparable_overlapping=inc, example=example,
                                nested=nest, disjoint=disj)
    data = dict(originals=1 << 18, satisfiable=sat, types=len(type_nonunits), nonunit_classes=len(nclasses),
                type_determines_nonunits=determined, fibre_equals_orbits=orbit_ok, fibres=stats)
    print(json.dumps(data, sort_keys=True), flush=True)
    ok = determined and orbit_ok
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'overlap.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
