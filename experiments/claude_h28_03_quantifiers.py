"""H28-03: given, every and one decomposition per proof, on the review's contradictory-unit trees and a block family.

A pattern is a tree whose leaves partition the clause set of a refutation (premises retained) and whose
nodes carry an interface Y; R1 is checked at every node: a variable occurring both inside and outside the
node's subtree must lie in Y. Node types are the G27-01 tables on Y. They are counted under three
conventions for what a scheme's symbol must determine:
  named   the table on the named variables of Y;
  arity   the table up to signed renaming, including its arity (the review's reading of G27-05 C);
  free    the table up to signed renaming, with the arity supplied as free data (compared per arity).
For upper bounds the module checks structure directly (a non-conflicting node of unit clauses has the table
of its forced units on Y); for lower bounds it uses the renaming invariant
  sig = (single-literal implications l |- l' on Y, literals forced at the empty assignment, conflicting literals).
Families:
  units  U_n: (i), (-i) for i = 1..n, refutation [empty]; the review's narrow tree, its positive/negative
         chain tree, and a mixed-sign chain tree;
  blocks G_m: (1), (-1), m or-blocks (a or b) and m eq-blocks (-a or b)(a or -b), refutation [empty]; the
         width-0 tree and, for every (a, c), a tree with a node keeping a or-blocks and c eq-blocks visible.
Every refutation is checked by check_rup. Construction only; nothing archived is read.
Writes experiments/results/h28-03-quantifiers/quantifiers.json.
"""
import json
import sys
from pathlib import Path

from verifier.verify_certificate import check_rup, normalize
from experiments.claude_g27_01_types import UP, table, norm

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/h28-03-quantifiers'
FULL = 7          # full tables up to this arity


def leaf(clauses, X):
    return dict(clauses=[tuple(c) for c in clauses], Y=sorted(X))


def join(children, Y):
    return dict(children=children, Y=sorted(Y))


def clauses_of(t):
    if 'clauses' in t:
        return list(t['clauses'])
    return [c for ch in t['children'] for c in clauses_of(ch)]


def nodes(t):
    yield t
    for ch in t.get('children', ()):
        yield from nodes(ch)


def vars_of(cls):
    return {abs(l) for c in cls for l in c}


def check_pattern(t, formula, proof, max_leaf):
    """Leaves partition formula + proof; R1 at every node; leaf sizes; returns the width."""
    allc = sorted(map(tuple, formula + proof))
    assert sorted(clauses_of(t)) == allc
    width = 0
    for nd in nodes(t):
        inside = clauses_of(nd)
        outside = list(allc)
        for c in inside:
            outside.remove(c)
        shared = vars_of(inside) & vars_of(outside)
        assert shared <= set(nd['Y']), (shared, nd['Y'])
        assert set(nd['Y']) <= vars_of(inside)
        if 'clauses' in nd:
            assert len(nd['clauses']) <= max_leaf
        width = max(width, len(nd['Y']))
    return width


def sig(cls, Y):
    up = UP([list(c) for c in cls])
    base = up.closure([])
    if base is None:
        return ('conflict',)
    forced = sum(1 for y in Y if y in base)
    imp = confl = 0
    for y in Y:
        for l in (y, -y):
            val = up.closure([l])
            if val is None:
                confl += 1
                continue
            imp += sum(1 for z in Y if z != y and z in val and z not in base)
    return (imp, forced, confl)


def node_types(t):
    out = []
    for nd in nodes(t):
        cls, Y = clauses_of(nd), nd['Y']
        rec = dict(arity=len(Y), sig=sig(cls, Y))
        if len(Y) <= FULL:
            tab = norm(table(UP([list(c) for c in cls]), Y))
            rec['named'] = json.dumps([Y, tab])
            if rec['sig'] != ('conflict',) and all(len(c) == 1 for c in cls):
                units = [c for c in cls if abs(c[0]) in Y]
                rec['forced_units_table'] = tab == norm(table(UP([list(c) for c in units]), Y)) and \
                    vars_of(units) == set(Y)
        out.append(rec)
    return out


def summary(types):
    by_arity = {}
    for r in types:
        by_arity.setdefault(r['arity'], set()).add(json.dumps(r['sig']))
    return dict(nodes=len(types), named=len({r['named'] for r in types if 'named' in r}),
                arity_lower=len({(r['arity'], json.dumps(r['sig'])) for r in types}),
                free_lower=max(len(s) for s in by_arity.values()),
                arities=sorted(by_arity),
                non_conflict_nodes_are_forced_units=all(r.get('forced_units_table', True) for r in types))


def chain(items, Ys):
    t = items[0]
    for it, Y in zip(items[1:], Ys):
        t = join([t, it], Y)
    return t


def units_family(n):
    formula = [(i,) for i in range(1, n + 1)] + [(-i,) for i in range(1, n + 1)]
    proof = [()]
    closed = leaf([(1,), (-1,), ()], [])
    pairs = [join([leaf([(i,)], [i]), leaf([(-i,)], [i])], []) for i in range(2, n + 1)]
    narrow = chain([closed] + pairs, [[]] * len(pairs))

    def sides(signs):
        vs = list(range(2, n + 1))
        a = chain([leaf([(s * v,)], [v]) for s, v in zip(signs, vs)], [vs[:k + 1] for k in range(1, len(vs))])
        b = chain([leaf([(-s * v,)], [v]) for s, v in zip(signs, vs)], [vs[:k + 1] for k in range(1, len(vs))])
        return join([closed, join([a, b], [])], [])
    wide = sides([1] * (n - 1))
    mixed = sides([(-1) ** v for v in range(2, n + 1)])
    ok = check_rup(normalize([list(c) for c in formula]), [list(c) for c in proof])[0]
    out = dict(n=n, refutation_accepted=ok)
    for name, t in (('narrow', narrow), ('wide', wide), ('mixed', mixed)):
        out[name] = dict(width=check_pattern(t, formula, proof, 3), **summary(node_types(t)))
    return out


def blocks_family(m):
    ors = [(2 + 2 * k, 3 + 2 * k) for k in range(m)]
    eqs = [(2 + 2 * m + 2 * k, 3 + 2 * m + 2 * k) for k in range(m)]
    blk_or = [[(a, b)] for a, b in ors]
    blk_eq = [[(-a, b), (a, -b)] for a, b in eqs]
    formula = [(1,), (-1,)] + [c for b in blk_or + blk_eq for c in b]
    proof = [()]
    closed = leaf([(1,), (-1,), ()], [])
    narrow = chain([closed] + [leaf(b, []) for b in blk_or + blk_eq], [[]] * (2 * m))
    res = dict(m=m, refutation_accepted=check_rup(normalize([list(c) for c in formula]), [[]])[0],
               narrow=dict(width=check_pattern(narrow, formula, proof, 3), **summary(node_types(narrow))))
    wide_types, widths = [], []
    for a in range(m + 1):
        for c in range(m + 1):
            if a + c == 0:
                continue
            vis = [leaf(b, vars_of(b)) for b in blk_or[:a] + blk_eq[:c]]
            Ys, acc = [], set(vars_of(vis[0]['clauses']))
            for v in vis[1:]:
                acc |= vars_of(v['clauses'])
                Ys.append(sorted(acc))
            node = chain(vis, Ys)
            rest = [leaf(b, []) for b in blk_or[a:] + blk_eq[c:]]
            t = chain([closed, join([node], [])] + rest, [[]] * (1 + len(rest)))
            widths.append(check_pattern(t, formula, proof, 3))
            top = node
            wide_types.append(dict(a=a, c=c, arity=len(top['Y']), sig=sig(clauses_of(top), top['Y'])))
    by_arity = {}
    for r in wide_types:
        by_arity.setdefault(r['arity'], set()).add(json.dumps(r['sig']))
    res['wide'] = dict(patterns=len(wide_types), max_width=max(widths),
                       signatures=[dict(a=r['a'], c=r['c'], arity=r['arity'], sig=r['sig']) for r in wide_types],
                       free_lower=max(len(s) for s in by_arity.values()),
                       per_arity={str(k): len(v) for k, v in sorted(by_arity.items())},
                       sig_is_2a_plus_4c=all(r['sig'][0] == 2 * r['a'] + 4 * r['c'] for r in wide_types))
    return res


def main():
    res = dict(units=[units_family(n) for n in range(2, 9)], blocks=[blocks_family(m) for m in range(1, 5)])
    for k, v in res.items():
        print(k, json.dumps(v)[:600], flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'quantifiers.json').write_text(json.dumps(res, indent=1, sort_keys=True) + '\n')
    U, B = res['units'], res['blocks']
    ok = (all(u['refutation_accepted'] for u in U + B)
          and all(u['narrow']['width'] <= 1 and u['wide']['width'] == u['n'] - 1 and u['mixed']['width'] == u['n'] - 1
                  for u in U)
          and all(u[k]['non_conflict_nodes_are_forced_units'] for u in U for k in ('narrow', 'wide', 'mixed'))
          and all(u['wide']['arity_lower'] >= u['n'] for u in U)
          and all(b['narrow']['width'] == 0 and b['wide']['sig_is_2a_plus_4c'] and b['wide']['free_lower'] == b['m'] + 1
                  for b in B))
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
