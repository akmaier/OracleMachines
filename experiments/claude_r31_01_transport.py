"""R31-01: exhaustive check of the first-meeting transport (December 31 midnight proof, Sections 1-2) on small blocks.

Universe: positions x = 1, private a, b, c = 2, 3, 4 and an outside position e = 5. Records of a completed type: the
clause C = (s1*1, s2*2, s3*3, s4*4) for every sign vector (negative literals included), an outside clause (1, 5)
with unit (5), the unit on x at either boundary sign beta, and the private units of a mark (a sign per private
position). Only marks with the outside clause compatible (beta = +1 or unit (5)) and C true are kept.

For every mark with c >= 2 true private literals of C, every survivor s among them, every target count d in 1..c-1
and every choice of the d - 1 other retained units, the reversed units are the remaining true ones. For every block
(a subset of the records) and every legal exposure (all positions shared with records outside the block, plus any
subset of the others), compare the table of the new block with the table of the old block after flipping the
exposed positions of reversed units whose unit records lie in the block, exactly on all partial inputs:
  * blocks that are consistent with a tree (whenever C and a reversed unit are in the block, the survivor is too):
    every comparison must agree;
  * inconsistent blocks (C and a reversed unit without the survivor): count the disagreements and record the
    smallest; and reproduce the review's counts 27 -> 29 for (x,a,b,c),(a) fully exposed.
Strict legality is unaffected: supports and exposures do not change.

Writes experiments/results/r31-01-transport/transport.json.
"""
import itertools
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/r31-01-transport'
PRIV = (2, 3, 4)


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
        out[a] = None if r is None else frozenset(l for l in r if abs(l) in xs and l not in inp)
    return out


def flip_table(t, xs, F):
    out = {}
    for a, o in t.items():
        b = tuple(-s if v in F else s for v, s in zip(xs, a))
        out[b] = None if o is None else frozenset(-l if abs(l) in F else l for l in o)
    return out


def conflicts(t):
    return sum(o is None for o in t.values())


def support(recs):
    return {abs(l) for c in recs for l in c}


def main():
    consistent_ok, cons_cases, incons_cases, incons_bad = True, 0, 0, 0
    smallest = None
    for signs in itertools.product((1, -1), repeat=4):
        C = tuple(s * v for s, v in zip(signs, (1, 2, 3, 4)))
        for beta in (1, -1):
            for mark in itertools.product((1, -1), repeat=3):
                units = {v: (m * v,) for v, m in zip(PRIV, mark)}
                true = [v for v in PRIV if (units[v][0] in C)]
                if beta == 1 and 1 in C:
                    pass
                if len(true) < 2:
                    continue
                base = [C, (1, 5), (5,), (beta,)] + [units[v] for v in PRIV]
                for surv in true:
                    others = [v for v in true if v != surv]
                    for d in range(1, len(true)):
                        for keep in itertools.combinations(others, d - 1):
                            rev = [v for v in others if v not in keep]
                            new_units = {v: ((-units[v][0],) if v in rev else units[v]) for v in PRIV}
                            new = [C, (1, 5), (5,), (beta,)] + [new_units[v] for v in PRIV]
                            for k in range(1, len(base) + 1):
                                for idx in itertools.combinations(range(len(base)), k):
                                    B_old = [base[i] for i in idx]
                                    B_new = [new[i] for i in idx]
                                    outside = [base[i] for i in range(len(base)) if i not in idx]
                                    sup = support(B_old)
                                    shared = sup & support(outside)
                                    extra = sorted(sup - shared)
                                    inC = C in B_old
                                    rev_in = [v for v in rev if units[v] in B_old]
                                    consistent = not (inC and rev_in) or units[surv] in B_old
                                    for kk in range(len(extra) + 1):
                                        for add in itertools.combinations(extra, kk):
                                            xs = sorted(shared | set(add))
                                            F = {v for v in rev_in if v in xs}
                                            t_old = flip_table(table(B_old, xs), xs, F)
                                            t_new = table(B_new, xs)
                                            same = t_old == t_new
                                            if consistent:
                                                cons_cases += 1
                                                consistent_ok &= same
                                            else:
                                                incons_cases += 1
                                                if not same:
                                                    incons_bad += 1
                                                    key = (len(B_old), len(xs))
                                                    if smallest is None or key < smallest[0]:
                                                        smallest = (key, dict(block=[list(c) for c in B_old],
                                                                              exposure=xs, reversed=rev))
    ex = table([(1, 2, 3, 4), (2,)], [1, 2, 3, 4])
    ex2 = table([(1, 2, 3, 4), (-2,)], [1, 2, 3, 4])
    data = dict(consistent_comparisons=cons_cases, consistent_all_agree=consistent_ok,
                inconsistent_comparisons=incons_cases, inconsistent_disagreeing=incons_bad,
                smallest_failure=smallest[1] if smallest else None,
                review_example_conflicts=[conflicts(ex), conflicts(ex2)])
    print(json.dumps(data, sort_keys=True), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'transport.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    ok = consistent_ok and incons_bad > 0 and data['review_example_conflicts'] == [27, 29]
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
