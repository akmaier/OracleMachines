"""P01-02: mostly negative nested chains (January 1 evening review, afternoon family).

Exact data for the splice theorem of the P01-02 note: attach C_i = (x v z_1 v ... v z_i), i = 1..m, with the z units
negative, to a completed core K by replacing the unit leaf of x in a score-one tree of K with the join of that leaf
and the peeled chain block. The result is a score-one tree whenever every node of the tree of K at an arity in
2..m+1 has the single-clause class.

Domain:
  * p = 2: guard x = 1, private a = 2, b = 3, all core units positive (renaming loses nothing); core nonunits any
    set of at most two rows of width two or three over {1, 2, 3} satisfied by the model;
  * chains m = 1..3 on fresh 4, 5, 6: all units negative, or exactly one positive;
  * exact local minima (N29-09 `one_table`) of K and of every completion;
  * for every all-negative completion whose core scores one: the spliced tree built from the N29-09 witness of K,
    re-checked by T31-05 `check_tree` (local and strict), and whether that witness has the single-clause class at
    every arity in 2..m+1 (the theorem's hypothesis); the check requires success whenever the hypothesis holds.

Writes experiments/results/p01-02-negative/negative.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import tab
from experiments.claude_n29_09_biip import one_table, witness, cid
from experiments.claude_t31_05_layout import check_tree

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/p01-02-negative'
POS = (1, 2, 3)
M = 3


def satisfied_rows():
    rows = []
    for k in (2, 3):
        for sub in itertools.combinations(POS, k):
            for sg in itertools.product((1, -1), repeat=k):
                if 1 in sg:
                    rows.append(tuple(v * s for v, s in zip(sub, sg)))
    return rows


def chain(signs):
    m = len(signs)
    rows = [tuple([1] + [4 + j for j in range(i)]) for i in range(1, m + 1)]
    units = [((4 + j) * s,) for j, s in enumerate(signs)]
    return rows, units


def block(m):
    """Peel the all-negative chain from C_m downwards; the result exposes just x."""
    rows, _ = chain([-1] * m)
    node = (rows[-1], sorted(abs(l) for l in rows[-1]))
    for i in range(m, 0, -1):
        E = [1] + [4 + j for j in range(i - 1)]
        node = (node, ((-(3 + i),), [3 + i]), E)
        if i > 1:
            node = (node, (rows[i - 2], sorted(rows[i - 2])), E)
    return node


def splice(tree, m):
    if len(tree) == 2:
        if tuple(tree[0]) == (1,):
            return (((1,), [1]), block(m), list(tree[1]))
        return tree
    return (splice(tree[0], m), splice(tree[1], m), tree[2])


def clausal(tree, W):
    """Does every node of the tree at an arity in 2..W have the single-clause class?"""
    good = True

    def visit(n):
        nonlocal good
        if len(n) == 2:
            recs, E = [tuple(n[0])], sorted(n[1])
        else:
            recs, E = visit(n[0]) + visit(n[1]), sorted(n[2])
        if 2 <= len(E) <= W:
            good &= cid(tab(recs, E), E) == cid(tab([tuple(E)], E), E)
        return recs

    visit(tree)
    return good


def main():
    rows = satisfied_rows()
    cores = [list(s) for k in range(3) for s in itertools.combinations(rows, k)]
    chains = [s for m in range(1, M + 1) for s in itertools.product((1, -1), repeat=m) if s.count(1) <= 1]
    table, ok = [], True
    stats = dict(neg_score_one=0, neg_score_two=0, neg_core_two=0, spliced_ok=0, spliced_strict=0, splice_failed=0,
                 neg_one_core_two=0, neg_two_core_one=0)
    for core in cores:
        base = sorted(set([(1,), (2,), (3,)] + core))
        k1 = bool(one_table(base))
        wk = witness(base) if k1 else None
        for signs in chains:
            crow, cun = chain(signs)
            R = sorted(set(base + crow + cun))
            one = bool(one_table(R))
            e = dict(core=[list(r) for r in core], signs=list(signs), core_local=1 if k1 else 2, local=1 if one else 2)
            if signs.count(1) == 0:
                stats['neg_score_one' if one else 'neg_score_two'] += 1
                stats['neg_core_two'] += not k1
                stats['neg_one_core_two'] += one and not k1
                stats['neg_two_core_one'] += (not one) and k1
                if k1:
                    t = splice(wk, len(signs))
                    loc, st = check_tree(R, t)
                    e['spliced'] = [loc, st]
                    e['hypothesis'] = clausal(wk, len(signs) + 1)
                    ok &= loc or not e['hypothesis']
                    stats['hypothesis'] = stats.get('hypothesis', 0) + e['hypothesis']
                    if loc:
                        stats['spliced_ok'] += 1
                        stats['spliced_strict'] += st
                        ok &= one
                    else:
                        stats['splice_failed'] += 1
            table.append(e)
            print(e, flush=True)
    onepos = {}
    for e in table:
        if e['signs'].count(1) == 1:
            key = f"m{len(e['signs'])}_z{e['signs'].index(1) + 1}"
            d = onepos.setdefault(key, dict(one=0, two=0))
            d['one' if e['local'] == 1 else 'two'] += 1
    data = dict(cores=len(cores), chains=len(chains), decisions=len(table), all_negative=stats, one_positive=onepos,
                all_checks=ok, table=table)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'negative.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print(stats, onepos, flush=True)
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
