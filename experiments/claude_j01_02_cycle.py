"""J01-02: can the exchange break at an edge cut? (January 1 midnight review, Section 2.)

Private positions h, a, b, c = 2, 3, 4, 5; rows R_a = (h v b v c), R_b = (h v a v c), R_c = (h v a v b), each with the
same tail (none, x, or -x; x = 1 exterior, no unit in the core); units h, a, b, c positive (high). Seven slots:
R_a, R_b, R_c, u_h, u_a, u_b, u_c. Target (low): one spoke negative. Written independently of the review's replay.

For every unordered rooted binary tree on the seven slots (10,395):
  * direct reversal of spoke i: blocked when some node contains a row incident to i and the i unit but no other
    positive private unit of that row; the in-place placement is checked against full tables and internal counts
    whenever it is not blocked (retained-unit test sufficient);
  * trees with no direct reversal: the blocking map j is checked to be a three-cycle; both exclusions are computed
    (a rooted subtree whose rows are exactly R_i, R_j(i); an edge cut with one side holding the h unit and exactly the
    row R_i) and each is checked to select at most one index; for every remaining i the swap placement (positive h
    unit in the old i slot, negative i unit in the old h slot) must agree at every node: full-support tables up to a
    signed bijection (N29-09 `cid` of the K28 `tab`) and equal numbers of internal positions; both sides of every
    edge cut (rooted subtree and complement) are compared;
  * alternative swaps: for every tree, the number of single-unit-slot placements of a low target (any spoke
    negative, units permuted among the four unit slots) that pass, and whether at least one passes.

Writes experiments/results/j01-02-cycle/cycle.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import tab
from experiments.claude_n29_09_biip import cid

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/j01-02-cycle'
H, SP = 2, (3, 4, 5)
TAILS = {'none': (), 'x': (1,), '-x': (-1,)}
MEMO = {}


def rows(tail):
    return [tuple(sorted((H,) + tuple(s for s in SP if s != i) + tail, key=abs)) for i in SP]


def source(tail):
    return rows(tail) + [(H,)] + [(s,) for s in SP]


def trees(leaves):
    leaves = tuple(leaves)
    if len(leaves) == 1:
        return [frozenset()]
    out = []
    first, rest = leaves[0], leaves[1:]
    for k in range(0, len(rest)):
        for lr in itertools.combinations(rest, k):
            left = (first,) + lr
            right = tuple(r for r in rest if r not in lr)
            for tl in trees(left):
                for tr in trees(right):
                    out.append(tl | tr | {frozenset(left), frozenset(right)})
    return out


def supp(recs):
    return frozenset(abs(l) for c in recs for l in c)


def node_ok(src, tgt, S, allslots):
    """Full-support table class and internal count agree at the node with slot set S."""
    a = [src[i] for i in sorted(S)]
    b = [tgt[i] for i in sorted(S)]
    out_a = supp([src[i] for i in allslots - S]) | {1}
    out_b = supp([tgt[i] for i in allslots - S]) | {1}
    ia, ib = len(supp(a) - out_a), len(supp(b) - out_b)
    if ia != ib:
        return False
    key = (tuple(a), tuple(b))
    if key not in MEMO:
        xa, xb = sorted(supp(a)), sorted(supp(b))
        MEMO[key] = len(xa) == len(xb) and cid(tab(a, xa), xa) == cid(tab(b, xb), xb)
    return MEMO[key]


def passes(src, tgt, clusters, allslots):
    return all(node_ok(src, tgt, S, allslots) for S in clusters)


def blocks(src, clusters, i):
    """Rows incident to spoke i that block reversing it: a node with the row and u_i but no other positive unit."""
    ui = 4 + SP.index(i)
    out = set()
    for r in range(3):
        if i not in src[r]:
            continue
        others = [3] + [4 + SP.index(s) for s in SP if s in src[r] and s != i]
        for S in clusters:
            if r in S and ui in S and not any(o in S for o in others):
                out.add(r)
    return out


def main():
    allslots = frozenset(range(7))
    ts = [t | {allslots} | {frozenset([i]) for i in range(7)} for t in trees(range(7))]
    data, ok = {'trees': len(ts)}, True
    for tn, tail in TAILS.items():
        src = source(tail)
        stat = dict(no_direct=0, direct_passes_when_unblocked=True, three_cycle=True, pair_exclusions_at_most_one=True,
                    h_cut_exclusions_at_most_one=True, remaining_nonempty=True, swap_passes=True,
                    some_alternative_passes=0, alternative_pass_counts={})
        for cl in ts:
            blocked = {}
            for idx, i in enumerate(SP):
                b = blocks(src, cl, i)
                blocked[i] = b
                if not b:
                    tgt = [(-c[0],) if c == (i,) else c for c in src]
                    stat['direct_passes_when_unblocked'] &= passes(src, tgt, cl, allslots)
            # alternative swaps: permute units among the unit slots, one spoke negative
            units = [(H,)] + [(s,) for s in SP]
            passing = 0
            for neg in SP:
                tu = [((-u[0],) if u == (neg,) else u) for u in units]
                for perm in itertools.permutations(tu):
                    tgt = src[:3] + list(perm)
                    passing += passes(src, tgt, cl, allslots)
            stat['some_alternative_passes'] += passing > 0
            stat['alternative_pass_counts'][str(passing)] = stat['alternative_pass_counts'].get(str(passing), 0) + 1
            if all(blocked[i] for i in SP):
                stat['no_direct'] += 1
                # each row blocks at most one spoke and j is a permutation without fixed points
                jmap = {}
                for i in SP:
                    for r in blocked[i]:
                        jmap.setdefault(r, set()).add(i)
                cyc = all(len(v) == 1 for v in jmap.values()) and len(jmap) == 3
                stat['three_cycle'] &= cyc
                j = {next(iter(blocked[i])): i for i in SP}          # row index -> blocked spoke
                jrow = {i: next(iter(blocked[i])) for i in SP}      # spoke -> blocking row index
                rowof = {SP[k]: k for k in range(3)}                # R_i has index of i
                pair_ex = set()
                for S in cl:
                    rs = {r for r in range(3) if r in S}
                    for i in SP:
                        if rs == {rowof[i], jrow[i]}:
                            pair_ex.add(i)
                hcut = set()
                for S in cl:
                    for side in (S, allslots - S):
                        rs = {r for r in range(3) if r in side}
                        if 3 in side and len(rs) == 1:
                            (r,) = rs
                            hcut.add(SP[r])
                stat['pair_exclusions_at_most_one'] &= len(pair_ex) <= 1
                stat['h_cut_exclusions_at_most_one'] &= len(hcut) <= 1
                remaining = [i for i in SP if i not in pair_ex | hcut]
                stat['remaining_nonempty'] &= bool(remaining)
                for i in remaining:
                    ui = 4 + SP.index(i)
                    tgt = list(src)
                    tgt[ui], tgt[3] = (H,), (-i,)
                    stat['swap_passes'] &= passes(src, tgt, cl, allslots)
        data[tn] = stat
        print(tn, stat, flush=True)
        ok &= stat['direct_passes_when_unblocked'] and stat['three_cycle'] and stat['pair_exclusions_at_most_one']
        ok &= stat['h_cut_exclusions_at_most_one'] and stat['remaining_nonempty'] and stat['swap_passes']
        ok &= stat['some_alternative_passes'] == len(ts)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'cycle.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
