"""P30-26: which residual full records could separate the Gray endpoints from an interior mark? (miniature, r = 2)

Miniature of the signed family: core positions 1..7, x = 1, selectors P = {5, 6}, t = 7. Marks in Gray order
00, 01, 11, 10 (ranks 1..4) with nested suffixes S_1 = {5,6,7}, S_2 = {4,...,7}, S_3 = {3,...,7}, S_4 = {2,...,7}.
Anchor A_g: +1, selector literals false under g, negative literals elsewhere; one-flip variants V(g, z) for
z in S_g \\ P (no fillers fit: S_1 \\ P has one position). Model units at mark g: positive on 1, 2, 3, 4, 7 and the
selector units of g. All records are common to the four marks; only the selector units change.

A node shape is one full record with at most three units (positions 2..7), exposing its whole
support (all core positions exposed above m). For each shape and each mark, the table class (signed-bijection
equivalence, N29-09 registry) and whether some full record is residual (unsatisfied by the units inside). Counts:
  * shapes whose class pattern over ranks 1..4 is not constant;
  * shapes with equal classes at both endpoints (ranks 1 and 4) and a different class at rank 2 or 3: the only
    node-level constraints that could distinguish the endpoints from an interior mark;
  * among those, the ones whose difference involves a residual full record at some mark.
A class difference of one shape at one node is a failure of that single mapping, not of every regrouping.

Writes experiments/results/p30-26-residual/residual.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import tab
from experiments.claude_n29_09_biip import cid

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/p30-26-residual'
MARKS = [(0, 0), (0, 1), (1, 1), (1, 0)]  # Gray ranks 1..4, bits for selectors 5, 6
SUFFIX = {0: [7], 1: [4, 7], 2: [3, 4, 7], 3: [2, 3, 4, 7]}  # nonselector suffix positions per rank


def anchor(bits):
    lits = [1] + [(-p if b else p) for p, b in zip((5, 6), bits)] + [-v for v in (2, 3, 4, 7)]
    return tuple(sorted(lits, key=abs))


def variant(bits, z):
    a = {abs(l): l for l in anchor(bits)}
    a[z] = z
    return tuple(sorted(a.values(), key=abs))


FULL = {}
for k, bits in enumerate(MARKS):
    FULL[f'A{k + 1}'] = anchor(bits)
    for z in SUFFIX[k]:
        FULL[f'V{k + 1}_{z}'] = variant(bits, z)


def units(bits):
    return [(v,) for v in (1, 2, 3, 4, 7)] + [((p if b else -p),) for p, b in zip((5, 6), bits)]


def main():
    names = sorted(FULL)
    shapes = nonconst = endpoint_sep = endpoint_sep_residual = 0
    examples = []
    for k in (1,):
        for recs in itertools.combinations(names, k):
            R = [FULL[r] for r in recs]
            for nu in range(4):
                for upos in itertools.combinations(range(2, 8), nu):
                    shapes += 1
                    cls, resid = [], []
                    for bits in MARKS:
                        U = [u for u in units(bits) if abs(u[0]) in upos]
                        xs = sorted({abs(l) for c in R + U for l in c})
                        cls.append(cid(tab(R + U, xs), xs))
                        lits = {u[0] for u in U}
                        resid.append(any(not (set(c) & lits) for c in R))
                    if len(set(cls)) > 1:
                        nonconst += 1
                    if cls[0] == cls[3] and (cls[1] != cls[0] or cls[2] != cls[0]):
                        endpoint_sep += 1
                        if any(resid):
                            endpoint_sep_residual += 1
                        if len(examples) < 5:
                            examples.append(dict(records=list(recs), units=list(upos),
                                                 pattern=[cls.index(c) for c in cls], residual=resid))
    data = dict(full_records={k: list(v) for k, v in FULL.items()}, shapes=shapes, nonconstant=nonconst,
                endpoints_equal_interior_differs=endpoint_sep, with_residual=endpoint_sep_residual,
                examples=examples)
    print(json.dumps(data, sort_keys=True), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'residual.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('done', flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
