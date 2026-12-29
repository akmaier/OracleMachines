"""M29-08: proof-level distinctions hidden by the UNSAT spectra, at binary caps (D = 2, L = 1, 2), two variables.

Operation: for a fixed record set S over the original variables, O_S(P) = P + S on an accepted normalized prefix P
(S is appended after the propagation conflict, then the empty line). Validity is checked by the unchanged verifier on
every image: F with the lemmas of P (in a found RUP order), then S, then the empty clause.

Census: every UNSAT original on {x1, x2} using both variables with at most four records; every accepted prefix
P >= F (closure under RUP additions over the eight records, ending in a propagation conflict). Operations: the
opposite pair on x1, all four signed units, all four full clauses. Reported:
  * spectra S(F) and image spectra S_O(F) = {b(O(P))}, always a subset of S(F);
  * originals with equal S(F) but different S_O(F);
  * one original with two prefixes of equal b but different b after an operation;
  * whether an operation can lower b.

Writes experiments/results/m29-08-proofs/proofs.json.
"""
import itertools
import json
import sys
from pathlib import Path

from verifier.verify_certificate import check_rup
from experiments.claude_g27_01_types import UP
from experiments.claude_k28_01_single import options
from experiments.claude_k28_03_caps import dpc

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/m29-08-proofs'
RECS = [(1,), (-1,), (2,), (-2,), (1, 2), (1, -2), (-1, 2), (-1, -2)]
OPS = {'pair': [(1,), (-1,)], 'units': [(1,), (-1,), (2,), (-2,)], 'full': [(1, 2), (1, -2), (-1, 2), (-1, -2)]}
BC = {}


def srt(R):
    return tuple(sorted(set(R), key=lambda c: (len(c), c)))


def b(R, L):
    R = srt(R)
    if (R, L) not in BC:
        o = options(list(R))
        BC[R, L] = next(c for c in (1, 2, 3, 4) if dpc(list(R), c, o, L, 2))
    return BC[R, L]


def conflicts(R):
    return UP([list(c) for c in R]).run([])[2] is not None


def rup(R, c):
    return UP([list(x) for x in R]).run([-l for l in c])[2] is not None


def unsat(F):
    return not any(all(any(a[abs(l) - 1] * l > 0 for l in c) for c in F) for a in itertools.product((1, -1), repeat=2))


def prefixes(F):
    """Accepted prefixes P >= F with one RUP order of P - F each."""
    start = frozenset(F)
    order = {start: []}
    stack = [start]
    while stack:
        Q = stack.pop()
        for r in RECS:
            if r not in Q and rup(Q, r):
                N = Q | {r}
                if N not in order:
                    order[N] = order[Q] + [r]
                    stack.append(N)
    return {P: o for P, o in order.items() if conflicts(P)}


def census(L):
    rows, valid = {}, True
    for k in range(1, 5):
        for F in itertools.combinations(RECS, k):
            if not unsat(F) or {abs(l) for c in F for l in c} != {1, 2}:
                continue
            Ps = prefixes(F)
            for P, o in Ps.items():
                for S in OPS.values():
                    extra = [s for s in S if s not in P]
                    valid &= check_rup([list(c) for c in F], [list(c) for c in o + extra] + [[]])[0]
            S0 = sorted({b(P, L) for P in Ps})
            img = {name: sorted({b(P | set(S), L) for P in Ps}) for name, S in OPS.items()}
            resp = {}
            for P in Ps:
                resp.setdefault(b(P, L), {}).setdefault(tuple(b(P | set(S), L) for S in OPS.values()), srt(P))
            rows[srt(F)] = dict(spectrum=S0, images=img, responses=resp)
    return rows, valid


def summarize(rows):
    subset = all(set(v) <= set(r['spectrum']) for r in rows.values() for v in r['images'].values())
    by_spec = {}
    for F, r in rows.items():
        by_spec.setdefault(tuple(r['spectrum']), {}).setdefault(tuple(tuple(v) for v in r['images'].values()), F)
    split = {str(list(s)): [dict(original=F, images=dict(zip(OPS, map(list, im)))) for im, F in d.items()]
             for s, d in by_spec.items() if len(d) > 1}
    same_b = None
    for F, r in rows.items():
        for bv, d in r['responses'].items():
            if len(d) > 1:
                (r1, p1), (r2, p2) = list(d.items())[:2]
                same_b = dict(original=F, b=bv, prefixes=[p1, p2], responses=[dict(zip(OPS, r1)), dict(zip(OPS, r2))])
                break
        if same_b:
            break
    lowered = [dict(original=F, b=bv, after=dict(zip(OPS, rr)), prefix=P) for F, r in rows.items()
               for bv, d in r['responses'].items() for rr, P in d.items() if min(rr) < bv][:1]
    return dict(originals=len(rows), images_subset_of_spectrum=subset, spectra=sorted({str(r['spectrum']) for r in
                rows.values()}), split_by_images=split, same_b_different_response=same_b, operation_lowers_b=lowered,
                full_image_always_2=all(r['images']['full'] == [2] for r in rows.values()))


def main():
    out, ok = {}, True
    for L in (1, 2):
        rows, valid = census(L)
        s = summarize(rows)
        s['all_images_accepted_by_verifier'] = valid
        out[f'L{L}'] = s
        ok &= valid and s['images_subset_of_spectrum'] and bool(s['split_by_images']) and bool(s['same_b_different_response'])
    ok &= bool(out['L2']['operation_lowers_b'])
    print(json.dumps(out, default=str), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'proofs.json').write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
