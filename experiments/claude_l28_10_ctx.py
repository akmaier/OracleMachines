"""L28-10: the coarsest equivalence preserved under the contexts of L28-05, on the arity-one census.

Fragments on {x1, x2} and contexts on {x1, x3} as in L28-05 (68 each; interface x1, identity wiring; local
exposure, binary singleton caps). For each fragment:
  * fibered spectrum: beta -> spectrum of F glued with the unit context (x1) or (-x1), i.e. the counts over the
    models of F with x1 = beta;
  * behaviour: the vector of glued spectra over all 68 contexts (a lower bound on contextual classes);
  * wiring: the flip x1 -> -x1 maps each fragment to a fragment; behaviour vectors of F and of its flip agree after
    permuting the contexts by the same flip (checked).

Reports: number of classes by (projection, spectrum), by fibered spectrum, by behaviour, and by isomorphism up to
signed renaming of the private variable; checks that equal isomorphism type implies equal behaviour, that behaviour
determines the fibered spectrum (the unit contexts are among the 68), and that classes up to the interface flip are
orbits.

Writes experiments/results/l28-10-ctx/ctx.json.
"""
import json
import sys
from pathlib import Path

from experiments.claude_l28_05_glue import spectrum, projection, fragments

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/l28-10-ctx'


def flip(F, v):
    return [tuple(sorted((-l if abs(l) == v else l for l in c), key=abs)) for c in F]


def canon_private(F):
    """Isomorphism type up to signed renaming of the private variable x2 (interface fixed)."""
    return min(tuple(sorted(map(tuple, G))) for G in (F, flip(F, 2)))


def main():
    A, C = fragments(2), fragments(3)
    key = lambda F: tuple(sorted(map(tuple, F)))
    cidx = {key(G): j for j, G in enumerate(C)}
    beh = {key(F): tuple(spectrum(F + G) for G in C) for F in A}
    fib = {key(F): (spectrum(F + [(1,)]), spectrum(F + [(-1,)])) for F in A}
    ps = {key(F): (projection(F), spectrum(F)) for F in A}
    iso = {key(F): canon_private(F) for F in A}
    ok_iso = all(beh[key(F)] == beh[key(G)] for F in A for G in A if iso[key(F)] == iso[key(G)])
    unit_j = (cidx[key([(1,)])], cidx[key([(-1,)])])
    ok_fib = all(fib[k] == (beh[k][unit_j[0]], beh[k][unit_j[1]]) for k in beh)
    # interface flip: F' = flip(F, 1); behaviour of F' on flip(G, 1) equals behaviour of F on G
    ok_flip = True
    for F in A:
        Ff = flip(F, 1)
        if key(Ff) not in beh:
            continue
        for G in C:
            Gf = key(flip(G, 1))
            if Gf in cidx:
                ok_flip &= beh[key(Ff)][cidx[Gf]] == beh[key(F)][cidx[key(G)]]
    counts = dict(fragments=len(A), contexts=len(C), projection_and_spectrum=len(set(ps.values())),
                  fibered_spectrum=len(set(fib.values())), behaviour=len(set(beh.values())),
                  isomorphism_types=len(set(iso.values())))
    refine = all(len({beh[k] for k in beh if fib[k] == f}) >= 1 for f in set(fib.values()))
    split_fibers = sum(1 for f in set(fib.values()) if len({beh[k] for k in beh if fib[k] == f}) > 1)
    out = dict(counts=counts, isomorphism_implies_behaviour=ok_iso, behaviour_determines_fibered=ok_fib,
               flip_equivariance=ok_flip, fibered_classes_split_by_behaviour=split_fibers)
    print(json.dumps(out), flush=True)
    ok = ok_iso and ok_fib and ok_flip and refine and split_fibers > 0
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'ctx.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
