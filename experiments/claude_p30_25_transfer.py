"""P30-25: transferring nodes between marks by the selector flip, on a miniature of the signed family.

Miniature: core positions 1..6, x = 1, t = 6, one selector P = {5} (r = 1, groups g = 0, 1). Anchor A_g: +1, the
literal on 5 false under g, negative literals on 2, 3, 4, 6. Suffixes S_0 = {4,5,6} (u_0 = 3), S_1 = {3,4,5,6}
(u_1 = 4); one-flip variants V(g, z) for z in S_g \\ P; one group-1 filler F flipping {3, 4}. Model units at mark g:
positive on 1, 2, 3, 4, 6 and the selector unit +5 (g = 1) or -5 (g = 0). Later mark i' = 1, earlier mark i = 0.

sigma flips the sign of position 5. It maps the units of mark 1 to those of mark 0, A_g to A_(1-g), V(1, z) to V(0, z)
for z in S_0 and V(0, z) to V(1, z); V(1, 3) and F have no image. The involution pi takes R to sigma(R) when that
exists and fixes R otherwise.

For every node made of at most two full records and at most three units (exposing its whole support, as in the
P30-25 assumption that all core positions are exposed), compare the class (signed-bijection equivalence, N29-09
search) of the table of pi(node) under mark 0 with that of the node under mark 1:
  * whenever every record without a sigma-image is alone (a leaf) or satisfied inside the node under both marks,
    the tables agree (the transfer lemma);
  * otherwise list the disagreements; every one involves a record without an image that is unsatisfied inside the
    node under one of the marks (the boundary obstruction), and the smallest is reported.

Writes experiments/results/p30-25-transfer/transfer.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import tab
from experiments.claude_n29_09_biip import equiv

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/p30-25-transfer'
POS = range(1, 7)


def anchor(g):
    return tuple(sorted([1, -5 if g == 1 else 5, -2, -3, -4, -6], key=abs))


def variant(g, zs):
    a = dict((abs(l), l) for l in anchor(g))
    for z in zs:
        a[z] = z
    return tuple(sorted(a.values(), key=abs))


S = {0: (4, 6), 1: (3, 4, 6)}
FULL = {'A0': anchor(0), 'A1': anchor(1)}
for g in (0, 1):
    for z in S[g]:
        FULL[f'V{g}_{z}'] = variant(g, [z])
FULL['F'] = variant(1, [3, 4])
INV = {v: k for k, v in FULL.items()}


def sigma(c):
    return tuple(sorted((-l if abs(l) == 5 else l for l in c), key=abs))


def pi(c):
    s = sigma(c)
    return s if s in INV else c


def units(g):
    return [(1,), (2,), (3,), (4,), (6,), (5,) if g == 1 else (-5,)]


def up(clauses, lits):
    lits = set(lits)
    while True:
        ch = False
        for c in clauses:
            if any(l in lits for l in c):
                continue
            rest = [l for l in c if -l not in lits]
            if not rest:
                return None
            if len(rest) == 1:
                lits.add(rest[0]); ch = True
        if not ch:
            return lits


def table(clauses, xs):
    out = {}
    for a in itertools.product((-1, 0, 1), repeat=len(xs)):
        inp = {v * s for v, s in zip(xs, a) if s}
        r = up(clauses, inp)
        out[tuple(a)] = None if r is None else frozenset(l for l in r if abs(l) in xs and l not in inp)
    return out


def sat_inside(c, us):
    return any(u[0] in c for u in us)


def main():
    agree = disagree = 0
    lemma_ok, obstruction_ok = True, True
    examples = []
    names = sorted(FULL)
    for k in (1, 2):
        for recs in itertools.combinations(names, k):
            for nu in range(0, 4):
                for upos in itertools.combinations([2, 3, 4, 5, 6], nu):
                    U1 = [u for u in units(1) if abs(u[0]) in upos]
                    U0 = [u for u in units(0) if abs(u[0]) in upos]
                    R1 = [FULL[r] for r in recs]
                    R0 = [pi(c) for c in R1]
                    xs = sorted(POS)
                    same = equiv(tab(R0 + U0, xs), xs, tab(R1 + U1, xs), xs)
                    fixed = [c for c in R1 if pi(c) == c and sigma(c) != c]
                    cond = all((len(R1) == 1 and not U1) or (sat_inside(c, U1) and sat_inside(c, U0)) for c in fixed)
                    if same:
                        agree += 1
                    else:
                        disagree += 1
                        obstruction_ok &= not cond
                        if len(examples) < 3:
                            examples.append(dict(records=list(recs), units=list(upos)))
                    if cond:
                        lemma_ok &= same
    data = dict(full_records={k: list(v) for k, v in FULL.items()}, no_image=[k for k, v in FULL.items() if pi(v) == v],
                nodes_agree=agree, nodes_disagree=disagree, lemma_holds=lemma_ok,
                every_disagreement_violates_condition=obstruction_ok, smallest_disagreements=examples)
    print(json.dumps(data, sort_keys=True), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'transfer.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    ok = lemma_ok and obstruction_ok and disagree > 0
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
