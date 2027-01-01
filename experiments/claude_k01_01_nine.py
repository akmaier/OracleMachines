"""K01-01: can the nine-slot exchange be verified independently? (January 1 dawn review, Section 2.)

Spokes a_0, a_1, a_2 = 2, 3, 4 and pendants z_0, z_1, z_2 = 5, 6, 7; rows R_i = (a_j v a_k v z_i v T) for {j, k} the
other spokes, with a shared tail T: empty, (x) or (-x) (x = 1 exterior, no core unit). Slots 0..5 are the units
(spokes then pendants), 6..8 the rows. High: six positive units; low: one spoke unit negative. Written without the
dawn recurrence or its move list.

  * recovery: the six private positions are exactly the positions occurring in the rows, each with its own unit;
  * moves: every permutation of the six unit slots with every choice of negative spoke (2,160); for every slot subset
    S and move, the actual relation at the node: rooted full tables equal (K28 `tab` up to signed bijections of the
    private positions; outside coordinates fixed), the same presence of x, equal private support size inside and no
    larger target private support outside (one-sided capacity);
  * the dawn's sufficient conditions (equal private support size; no larger target support outside; each row in S
    meets a positive private unit on both sides or no incident private unit on either side) must imply the node
    relation, with the proof's explicit map (positions of untouched rows fixed, unit positions paired with signs
    matched, remaining private positions paired, x and outside positions fixed) checked on all partial inputs, on every subset and move where they hold;
  * all trees: with the dawn's sufficient conditions as the node test, a dynamic programme over slot subsets (maximal
    killed move sets, after merging moves with equal good sets and dropping dominated ones) decides whether every
    rooted binary tree on the nine slots admits one move passing every node (2,027,025 trees, not enumerated);
  * exact exclusion with empty tail: on the obstruction tree (spoke units paired cyclically with incident rows, pairs
    joined, pendant units above) no placement of a low completion, allowing every permutation of the rows among row
    slots and of the units among unit slots with any negative spoke, has rooted full tables and exact internal
    counts equal to the source at every node.

Writes experiments/results/k01-01-nine/nine.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import tab

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/k01-01-nine'
SP, PD = (2, 3, 4), (5, 6, 7)
PRIV = SP + PD
TAILS = {'empty': (), 'x': (1,), '-x': (-1,)}
RC = {}
MAPMEMO = {}


def rows(tail):
    return [tuple(sorted(tuple(SP[j] for j in range(3) if j != i) + (PD[i],) + tail, key=abs)) for i in range(3)]


def source(tail):
    return [(p,) for p in PRIV] + rows(tail)


def supp(rs):
    return frozenset(abs(l) for c in rs for l in c)


def rooted(blk):
    """Canonical full table up to signed bijections of private positions (x fixed)."""
    key = tuple(sorted(blk))
    if key not in RC:
        xs = sorted(supp(blk))
        priv = [v for v in xs if v in PRIV]
        best = None
        for perm in itertools.permutations(priv):
            for sg in itertools.product((1, -1), repeat=len(priv)):
                sig = {v: s * w for v, w, s in zip(priv, perm, sg)}
                b = [tuple(sorted((sig[abs(l)] * (1 if l > 0 else -1) if abs(l) in sig else l) for l in c)) for c in blk]
                t = (tuple(sorted(supp(b))), tab(b, sorted(supp(b))))
                best = t if best is None or repr(t) < repr(best) else best
        RC[key] = best
    return RC[key]


def moves(src):
    out = []
    for perm in itertools.permutations(range(6)):
        for neg in SP:
            units = [src[perm[i]] for i in range(6)]
            units = [((-u[0],) if u == (neg,) else u) for u in units]
            out.append(tuple(units) + tuple(src[6:]))
    return out


def node_ok(src, tgt, S):
    a = [src[i] for i in S]
    b = [tgt[i] for i in S]
    if (1 in supp(a)) != (1 in supp(b)):
        return False
    pa, pb = supp(a) - {1}, supp(b) - {1}
    if len(pa) != len(pb):
        return False
    out_a = supp([src[i] for i in range(9) if i not in S]) - {1}
    out_b = supp([tgt[i] for i in range(9) if i not in S]) - {1}
    if len(out_b) > len(out_a):
        return False
    return rooted(a) == rooted(b)


def node_map_ok(src, tgt, S):
    """The dawn's explicit map: unit positions paired in sorted order with signs matched to the unit values, the
    remaining private positions paired in sorted order, outside positions (x) fixed; tables must agree on every
    partial input. Also x presence, equal private support inside and no larger target private support outside."""
    a = [src[i] for i in S]
    b = [tgt[i] for i in S]
    if (1 in supp(a)) != (1 in supp(b)):
        return False
    pa, pb = sorted(supp(a) - {1}), sorted(supp(b) - {1})
    if len(pa) != len(pb):
        return False
    out_a = supp([src[i] for i in range(9) if i not in S]) - {1}
    out_b = supp([tgt[i] for i in range(9) if i not in S]) - {1}
    if len(out_b) > len(out_a):
        return False
    key = (tuple(a), tuple(b))
    if key in MAPMEMO:
        return MAPMEMO[key]
    ua = sorted((u[0] for u in a if len(u) == 1), key=abs)
    ub = sorted((u[0] for u in b if len(u) == 1), key=abs)
    if len(ua) != len(ub):
        return False
    sig = {}
    # positions of rows meeting no incident unit (untouched rows) stay fixed, as in the dawn proof
    ua_pos = {abs(u) for u in ua}
    for c in a:
        if len(c) > 1 and not any(abs(l) in ua_pos for l in c if abs(l) in PRIV):
            for l in c:
                if abs(l) in PRIV:
                    sig[abs(l)] = abs(l)
    for la, lb in zip(ua, ub):
        sig[abs(la)] = abs(lb) * (1 if (la > 0) == (lb > 0) else -1)
    rest_a = [v for v in pa if v not in sig]
    used = {abs(w) for w in sig.values()}
    if len(used) != len(sig):
        MAPMEMO[key] = False
        return False
    rest_b = [v for v in pb if v not in used]
    for va, vb in zip(rest_a, rest_b):
        sig[va] = vb
    img = [tuple(sorted(((sig[abs(l)] if l > 0 else -sig[abs(l)]) if abs(l) in sig else l) for l in c)) for c in a]
    xs = sorted(supp(b))
    MAPMEMO[key] = tab(img, xs) == tab(b, xs)
    return MAPMEMO[key]


def dawn_test(src, tgt, S):
    a = [src[i] for i in S]
    b = [tgt[i] for i in S]
    pa, pb = supp(a) - {1}, supp(b) - {1}
    if len(pa) != len(pb):
        return False
    out_a = supp([src[i] for i in range(9) if i not in S]) - {1}
    out_b = supp([tgt[i] for i in range(9) if i not in S]) - {1}
    if len(out_b) > len(out_a):
        return False
    units_a = {u[0] for u in a if len(u) == 1}
    units_b = {u[0] for u in b if len(u) == 1}
    for r in (i for i in S if i >= 6):
        row = src[r]
        inc = {abs(l) for l in row if abs(l) in PRIV}
        pos_a = any(l in units_a for l in row if abs(l) in PRIV)
        pos_b = any(l in units_b for l in row if abs(l) in PRIV)
        inc_a = any(abs(u) in inc for u in units_a)
        inc_b = any(abs(u) in inc for u in units_b)
        if not ((pos_a and pos_b) or (not inc_a and not inc_b)):
            return False
    return True


def all_trees(bad):
    full = (1 << 9) - 1
    res = {}
    for mask in sorted(range(1, full + 1), key=lambda m: bin(m).count('1')):
        if mask & (mask - 1) == 0:
            res[mask] = {bad[mask]}
            continue
        st, low, sub = set(), mask & -mask, (mask - 1) & mask
        while sub:
            if sub & low:
                for x in res[sub]:
                    for y in res[mask ^ sub]:
                        st.add(x | y | bad[mask])
            sub = (sub - 1) & mask
        keep = []
        for v in sorted(st, key=lambda v: -bin(v).count('1')):
            if not any(v | w == w for w in keep):
                keep.append(v)
        res[mask] = set(keep)
    return res[full]


def obstruction(src):
    """The dawn obstruction tree; every row/unit permutation of every low completion; exact counts."""
    pairs = [frozenset([0, 7]), frozenset([1, 8]), frozenset([2, 6])]     # spoke i with a row containing it (cyclic)
    for i, r in ((0, 7), (1, 8), (2, 6)):
        assert SP[i] in supp([src[r]])
    nodes = [frozenset([i]) for i in range(9)] + pairs
    cur = pairs[0] | pairs[1]
    nodes.append(cur)
    cur = cur | pairs[2]
    nodes.append(cur)
    for p in (3, 4, 5):
        cur = cur | {p}
        nodes.append(cur)
    passing = 0
    for neg in SP:
        low_units = [((-p,) if p == neg else (p,)) for p in PRIV]
        for up in itertools.permutations(low_units):
            for rp in itertools.permutations(src[6:]):
                tgt = list(up) + list(rp)
                ok = True
                for S in nodes:
                    a = [src[i] for i in S]
                    b = [tgt[i] for i in S]
                    ia = len((supp(a) - supp([src[i] for i in range(9) if i not in S])) - {1})
                    ib = len((supp(b) - supp([tgt[i] for i in range(9) if i not in S])) - {1})
                    if ia != ib or len(supp(a)) != len(supp(b)) or rooted(a) != rooted(b):
                        ok = False
                        break
                passing += ok
    return passing


def main():
    data, ok = {}, True
    for tn, tail in TAILS.items():
        src = source(tail)
        recovered = sorted(supp(src[6:]) - {1})
        ok &= tuple(recovered) == PRIV
        mv = moves(src)
        bad, implied, checked, fails = {}, True, 0, []
        for mask in range(1, 1 << 9):
            S = [i for i in range(9) if mask >> i & 1]
            b = 0
            for j, t in enumerate(mv):
                if dawn_test(src, t, S):
                    checked += 1
                    good = node_map_ok(src, t, S)        # explicit map on full tables, x presence, capacity
                    implied &= good
                    if not good and len(fails) < 3:
                        fails.append(dict(slots=S, target=[list(c) for c in t]))
                else:
                    b |= 1 << j
            bad[mask] = b
        # reduce the moves before the tree programme: identical good sets merge, and a move whose good set lies
        # inside another's is dropped; neither changes whether every tree admits a move
        good = [sum(1 << mask for mask in range(1, 1 << 9) if not bad[mask] >> j & 1) for j in range(len(mv))]
        uniq = sorted(set(good), key=lambda g: -bin(g).count('1'))
        kept = []
        for g in uniq:
            if not any(g | h == h for h in kept):
                kept.append(g)
        rbad = {mask: sum(1 << j for j, g in enumerate(kept) if not g >> mask & 1) for mask in range(1, 1 << 9)}
        print(tn, 'moves', len(mv), 'node checks', checked, 'distinct good sets', len(uniq), 'undominated', len(kept),
              flush=True)
        killed = all_trees(rbad)
        every_tree = (1 << len(kept)) - 1 not in killed
        r = dict(private_positions_recovered=recovered, moves=len(mv), node_checks=checked, distinct_good_sets=len(uniq),
                 undominated_moves=len(kept), dawn_test_implies_node_relation=implied, first_failures=fails,
                 every_tree_admits_a_move=every_tree)
        if tn == 'empty':
            r['obstruction_passing_placements'] = obstruction(src)
            ok &= r['obstruction_passing_placements'] == 0
        data[tn] = r
        print(tn, r, flush=True)
        ok &= implied and every_tree
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'nine.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
