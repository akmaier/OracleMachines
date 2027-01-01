"""J01-04: are complement sizes ever necessary for transporting exposed arities?

For a placement on a fixed tree with equal full tables at every node, the exposed arity vectors a source can realise
are exactly the hidden-count vectors h with 0 <= h_v <= I(v) (I = positions internal to the node; x always counts as
shared with the exterior) and, under strict visibility, h_v >= sum of the children's h (J01-01). Hence a target
realises every source vector iff I_t(v) >= I_s(v) at every node (one-sided capacity): if I_t(v) < I_s(v), hide
I_s(v) positions at v and at all its ancestors and nothing elsewhere, which is legal for the source and not for the
target. Exact equality is needed only for transport in both directions.

This module measures how often the count condition matters, over all trees:
  * domain: x = 1 at sign +1, private positions 2, 3, 4, every twentieth two-nonunit core in the T31-01 order, source
    all units positive, targets every other completed model of the core, support-preserving placements (W31-01
    `placements`);
  * per tree (rooted binary trees on the core slots) three conditions on a single placement at every node:
    A: rooted full-table equality (x fixed with its sign); B: A and I_t(v) >= I_s(v); C: A and I_t(v) = I_s(v);
  * per pair: whether every tree admits a placement under A, B, C; pairs where A holds on all trees but B fails on
    some tree (counts necessary), and pairs where B holds on all trees but C fails on some (one-sided weaker than
    exact).

Writes experiments/results/j01-04-capacity/capacity.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_t31_01_matching import cores
from experiments.claude_w31_01_trade import placements
from experiments.claude_w31_04_projection import rooted, models, recs

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/j01-04-capacity'
PRIV = (2, 3, 4)


def supp(rs):
    return frozenset(abs(l) for c in rs for l in c)


def internal(rs, ins):
    blk = [rs[i] for i in ins]
    out = [rs[i] for i in range(len(rs)) if i not in ins]
    return len(supp(blk) - supp(out) - {1})


def all_trees(src, places, cond):
    """True iff every rooted binary tree over the slots admits one placement meeting cond at every node."""
    n = len(src)
    full = (1 << n) - 1
    bad = {}
    for mask in range(1, full + 1):
        ins = [i for i in range(n) if mask >> i & 1]
        r0 = rooted([src[i] for i in ins])
        i0 = internal(src, ins)
        b = 0
        for j, (slots, _) in enumerate(places):
            if rooted([slots[i] for i in ins]) != r0:
                b |= 1 << j
                continue
            it = internal(list(slots), ins)
            if (cond == 'B' and it < i0) or (cond == 'C' and it != i0):
                b |= 1 << j
        bad[mask] = b
    res = {}
    for mask in sorted(range(1, full + 1), key=lambda m: bin(m).count('1')):
        if mask & (mask - 1) == 0:
            res[mask] = {bad[mask]}
            continue
        st, low, sub = set(), mask & -mask, (mask - 1) & mask
        while sub:
            if sub & low:
                for a in res[sub]:
                    for b in res[mask ^ sub]:
                        st.add(a | b | bad[mask])
            sub = (sub - 1) & mask
        keep = []
        for v in sorted(st, key=lambda v: -bin(v).count('1')):
            if not any(v | w == w for w in keep):
                keep.append(v)
        res[mask] = set(keep)
    return (1 << len(places)) - 1 not in res[full]


def main():
    cs = [c for c in cores(1) if len(c) == 2][::20]
    st = dict(cores=len(cs), pairs=0, A=0, B=0, C=0, A_not_B=0, B_not_C=0, examples_A_not_B=[], examples_B_not_C=[])
    for core in cs:
        ms = models(core)
        sv = {p: 1 for p in PRIV}
        if sv not in ms:
            continue
        for tv in ms:
            if tv == sv:
                continue
            src, tgt = recs(core, sv), recs(core, tv)
            pl = placements(src, list(PRIV), tgt)
            if not pl:
                continue
            st['pairs'] += 1
            a, b, c = (all_trees(src, pl, k) for k in 'ABC')
            st['A'] += a
            st['B'] += b
            st['C'] += c
            ex = dict(core=[list(x) for x in core], target=list(tv.values()))
            if a and not b:
                st['A_not_B'] += 1
                st['examples_A_not_B'] = (st['examples_A_not_B'] + [ex])[:3]
            if b and not c:
                st['B_not_C'] += 1
                st['examples_B_not_C'] = (st['examples_B_not_C'] + [ex])[:3]
    print(st, flush=True)
    ok = st['B'] <= st['A'] and st['C'] <= st['B']
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'capacity.json').write_text(json.dumps(st, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
