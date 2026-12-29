"""M29-06: is the interval 16-26 for the contextual classes of the 68 arity-one originals sharp?

Census of L28-05 (fragments on {x1, x2}, b at (L, D) = (1, 2), local exposure, identity wiring on x1).
  * completion families (midnight review section 8): for each fragment the set of (x1 value, completed record set up
    to signed renaming of x2); count families and behaviour classes on the 68 contexts on {x1, x3};
  * sufficiency check: fragments with equal families have equal glued spectra on every census context;
  * the nonisomorphic pair (x1), (-x1 v x2) and the same plus (x2): equal families, different record counts;
  * the behaviour classes holding more than one family; for each family its completed record described by the binary
    clauses on {x1, x2} and which literal of the model satisfies each (interface, private or both);
  * extended contexts: every satisfiable set of one to three clauses of width <= 2 over {x1, x3, x4} using x1, x3 and
    x4 (708 contexts); whether any of them splits a multi-family behaviour class.

Writes experiments/results/m29-06-sharp/sharp.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_l28_05_glue import spectrum, fragments, models, completed

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/m29-06-sharp'


def key(F):
    return tuple(sorted(tuple(sorted(c, key=abs)) for c in F))


def orbit(rows):
    return min(key([tuple(x if abs(x) == 1 else s * x for x in c) for c in rows]) for s in (-1, 1))


def family(F):
    return frozenset((a[1], orbit(completed(F, a))) for a in models(F))


def describe(rec):
    """Binary clauses on {x1, x2} of a completed record (in orbit form) by which unit literals satisfy them."""
    units = {c[0] for c in rec if len(c) == 1}
    out = []
    for c in rec:
        if len(c) == 2:
            sat = [l for l in c if l in units]
            out.append('both' if len(sat) == 2 else 'interface' if abs(sat[0]) == 1 else 'private')
    return sorted(out)


def extended():
    vs = (3, 4)
    lits = [(1,), (-1,)] + [(s * v,) for v in vs for s in (1, -1)]
    for v in (1,) + vs:
        for u in vs:
            if u > v:
                lits += [(a * v, b * u) for a in (1, -1) for b in (1, -1)]
    return [list(G) for k in range(1, 4) for G in itertools.combinations(lits, k)
            if {1, 3, 4} <= {abs(l) for c in G for l in c} and any(True for _ in models(list(G)))]


def main():
    A, C = fragments(2), fragments(3)
    beh = {key(F): tuple(spectrum(F + G) for G in C) for F in A}
    fam = {key(F): family(F) for F in A}
    suff = all(beh[k] == beh[j] for k in beh for j in beh if fam[k] == fam[j])
    first, second = [(1,), (-1, 2)], [(1,), (-1, 2), (2,)]
    pair = dict(equal_family=family(first) == family(second), record_counts=[len(first), len(second)],
                both_in_census=key(first) in beh and key(second) in beh)
    classes = []
    for b in sorted(set(beh.values())):
        d = {}
        for k in sorted(beh):
            if beh[k] == b:
                d.setdefault(fam[k], k)
        if len(d) > 1:
            classes.append(dict(representatives=list(d.values()),
                                single_orbit=all(len(f) == 1 for f in d),
                                clauses=[describe(next(iter(f))[1]) for f in d]))
    ctx = extended()
    split = []
    for cl in classes:
        reps = [list(r) for r in cl['representatives']]
        hit = None
        for G in ctx:
            sp = [spectrum(F + G) for F in reps]
            if len(set(sp)) > 1:
                hit = dict(context=G, spectra=sp)
                break
        split.append(hit)
    out = dict(fragments=len(A), contexts=len(C), behaviour_classes=len(set(beh.values())),
               completion_families=len(set(fam.values())), families_suffice_on_census=suff, pair=pair,
               multi_family_classes=classes, extended_contexts=len(ctx), extended_splits=split)
    print(json.dumps(out), flush=True)
    ok = out['behaviour_classes'] == 16 and out['completion_families'] == 26 and suff
    ok &= pair['equal_family'] and pair['both_in_census'] and len(classes) == 6
    ok &= all(s is None for s in split)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'sharp.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
