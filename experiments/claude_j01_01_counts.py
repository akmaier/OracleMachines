"""J01-01: are the hidden counts sufficient? (January 1 midnight review, Section 1, mask-count lemma.)

Record sets: completed models of the T31-01 cores (x = 1 at sign +1, private positions 2, 3, 4, all units positive
after orientation) with at most two nonunits.
  * feasibility of hidden counts, exhaustively: for every record set of at most four records (subsets of the
    completed sets containing every unit of the positions they mention), and the five-record completed sets of the
    one-nonunit cores, and every rooted binary tree with leaves of
    one or two records, enumerate every legal mask assignment (local: shared positions within the mask within the
    support; strict: additionally a parent's mask within the union of its children's) and compare the set of
    hidden-count vectors with the inequalities 0 <= h_v <= N - |W_v| (and h_v >= sum of the children's h for strict);
  * the transposition argument on full partial-input tables: for every block of every completed set and every k, all
    hidden sets H of size k within the internal positions give the same table class (N29-09 `cid` of the K28 `tab`
    on the exposed positions V \\ H, shared positions always exposed); the same with one private unit removed, where
    an internal position may be unforced, counting blocks where the class then depends on the choice of H;
  * root convention: at the root the complement is empty, so every position is internal and any subset may be hidden.

Writes experiments/results/j01-01-counts/counts.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import tab
from experiments.claude_n29_09_biip import cid
from experiments.claude_t31_01_matching import cores

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/j01-01-counts'
PRIV = (2, 3, 4)


def completed(core):
    return sorted(set([tuple(sorted(c, key=abs)) for c in core] + [(1,)] + [(p,) for p in PRIV]))


def support(recs):
    return frozenset(abs(l) for c in recs for l in c)


def trees(items, L):
    """Rooted unordered trees over the item tuple: leaves of at most L items, binary joins."""
    items = tuple(items)
    out = []
    if len(items) <= L:
        out.append(('leaf', items))
    if len(items) >= 2:
        first, rest = items[0], items[1:]
        for k in range(0, len(rest)):
            for left_rest in itertools.combinations(rest, k):
                left = (first,) + left_rest
                right = tuple(r for r in rest if r not in left_rest)
                if not right:
                    continue
                for tl in trees(left, L):
                    for tr in trees(right, L):
                        out.append(('join', tl, tr, items))
    return out


def nodes(t):
    if t[0] == 'leaf':
        return [(t[1], [])]
    return nodes(t[1]) + nodes(t[2]) + [(t[3], [t[1], t[2]])]


def items_of(t):
    return t[1] if t[0] == 'leaf' else t[3]


def feasibility(R, t, strict):
    """Hidden-count vectors from all legal masks versus the inequality description."""
    ns = nodes(t)
    allv = support(R)
    N = len(allv)
    info = []
    for its, kids in ns:
        V = support(its)
        W = support([r for r in R if r not in its])
        info.append((V, V & W, [ns.index((items_of(k), nodes(k)[-1][1])) for k in kids]))
    # enumerate masks node by node (children precede parents in `nodes`)
    vecs = set()

    def go(i, masks):
        if i == len(ns):
            vecs.add(tuple(len(info[j][0]) - len(masks[j]) for j in range(len(ns))))
            return
        V, sh, kids = info[i]
        extra = sorted(V - sh)
        allowed = set(V)
        if strict and kids:
            allowed = set().union(*(masks[k] for k in kids)) | set()
        for k in range(len(extra) + 1):
            for add in itertools.combinations(extra, k):
                E = frozenset(sh | set(add))
                if strict and kids and not E <= allowed:
                    continue
                go(i + 1, masks + [E])
    go(0, [])
    ineq = set()
    for hv in itertools.product(*[range(0, len(info[j][0] - info[j][1]) + 1) for j in range(len(ns))]):
        ok = all(hv[j] <= N - len(support([r for r in R if r not in ns[j][0]])) for j in range(len(ns)))
        if strict:
            ok &= all(hv[j] >= sum(hv[k] for k in info[j][2]) for j in range(len(ns)))
        if ok:
            ineq.add(hv)
    return vecs == ineq, len(vecs)


def transposition(R, drop=None):
    """Blocks where the class on V \\ H depends on the choice of H of a given size inside the internal positions."""
    if drop is not None:
        R = [r for r in R if r != (drop,)]
    checked = dependent = 0
    for m in range(1, len(R) + 1):
        for blk in itertools.combinations(R, m):
            V = support(blk)
            W = support([r for r in R if r not in blk])
            I = sorted(V - W)
            sh = V & W
            for k in range(1, len(I) + 1):
                classes = set()
                for H in itertools.combinations(I, k):
                    xs = sorted(V - set(H))
                    classes.add(cid(tab(list(blk), xs), xs))
                checked += 1
                dependent += len(classes) > 1
    return checked, dependent


def main():
    data, ok = {}, True
    cs = [c for c in cores(1) if len(c) <= 2]
    feas = dict(record_sets=0, trees=0, local_mismatch=0, strict_mismatch=0)
    seen = set()
    for core in cs:
        R = completed(core)
        for m in range(1, 6):
            if m == 5 and len(core) > 1:
                continue                     # five-record sets only as the completed sets of one-nonunit cores
            for sub in itertools.combinations(R, m):
                vs = support(sub) - {1}
                if not all((p,) in sub for p in vs) or tuple(sub) in seen:
                    continue
                seen.add(tuple(sub))
                feas['record_sets'] += 1
                for L in (1, 2):
                    for t in trees(sub, L):
                        feas['trees'] += 1
                        a, _ = feasibility(list(sub), t, False)
                        b, _ = feasibility(list(sub), t, True)
                        feas['local_mismatch'] += not a
                        feas['strict_mismatch'] += not b
    ok &= feas['local_mismatch'] == 0 and feas['strict_mismatch'] == 0
    print('feasibility', feas, flush=True)
    tr = dict(completed=dict(cores=0, checked=0, dependent=0), one_unit_removed=dict(checked=0, dependent=0, example=None))
    for core in cs:
        R = completed(core)
        c, d = transposition(R)
        tr['completed']['cores'] += 1
        tr['completed']['checked'] += c
        tr['completed']['dependent'] += d
        for drop in PRIV:
            c2, d2 = transposition(R, drop)
            tr['one_unit_removed']['checked'] += c2
            tr['one_unit_removed']['dependent'] += d2
            if d2 and tr['one_unit_removed']['example'] is None:
                tr['one_unit_removed']['example'] = dict(core=[list(x) for x in core], dropped=drop)
    ok &= tr['completed']['dependent'] == 0
    print('transposition', tr, flush=True)
    data = dict(feasibility=feas, transposition=tr)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'counts.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
