"""N29-04: do the dawn upper constructions (sections 3, 4 and 5) preserve tables on every partial input?

Explicit miniature trees, built step by step as in the text, with every node's table computed on all 3^k partial
inputs of its exposure (conflicting inputs included):
  * sec4: the true-c construction, n = 7, m = 3, c = x6, t = x7, one private y = x8, e = n - 2. A joined with the
    fully exposed block {c, t, y}; every other full variant (each changes c) and every ordinary intermediate clause
    attached singly at X + y; the delayed chain clause E_6 at the same interface; E_5 at X_5 hiding c, t, y; the
    descent to m + 1 (unit x5 dropped, E_4 attached at X_4); the block x2..x4 exposing x1; the root;
  * sec5: the several-block upper response, n = 8, m = 3, t = x8, H = x5..x8 in two blocks {x7, x8} and {x5, x6}
    (t in the first), q = 4 private units in two pairs. Ascending arities n + 2, n + 4, descending n + 3, n + 1;
    ordinary clauses after the first block, each full variant after the block holding a changed positive literal,
    delayed chain clauses E_5..E_7 at X + one private, then E_4 at X_4 and the block x2..x4.
For each tree:
  * legality: every exposure contains the variables shared with exterior records and lies in the support; strict
    visibility: every exposed variable of a join is exposed by some child;
  * the text's equalities: each attachment at an unchanged interface leaves the table unchanged; the node after
    attaching E_e equals the singleton leaf E_e on X_e; each descent node equals E_{j-1} on X_{j-1};
  * one class per arity, with classes read off the tables: single clause, fully forced, or the exact table at the
    unique high interface of that arity. Hence b = 1 for the miniature;
  * control: attaching the variant changing x5 right after the first block (before its own block) changes the table
    at that interface and gives a second class there.

Writes experiments/results/n29-04-upper/upper.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import tab

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/n29-04-upper'


class Tree:
    def __init__(self):
        self.nodes = []          # (records, exposure, children indices, label)
        self.claims = []         # (description, node index, expected table)

    def leaf(self, r, E=None):
        self.nodes.append(([r], sorted(E if E is not None else {abs(l) for l in r}), [], 'leaf'))
        return len(self.nodes) - 1

    def join(self, kids, E, label='join'):
        recs = [r for k in kids for r in self.nodes[k][0]]
        self.nodes.append((recs, sorted(E), list(kids), label))
        return len(self.nodes) - 1

    def chain(self, units):
        cur = self.leaf(units[0])
        for i in range(1, len(units)):
            cur = self.join([cur, self.leaf(units[i])], {abs(u[0]) for u in units[:i + 1]}, 'block')
        return cur

    def attach(self, cur, r):
        """Attach r singly at the unchanged interface; the text claims the table does not change."""
        new = self.join([cur, self.leaf(r)], self.nodes[cur][1], 'attach')
        self.claims.append(('attach', new, cur))
        return new


def chain_clause(j):
    return (1,) + tuple(-i for i in range(2, j + 1))


def sig(t, k):
    if k == 0:
        return ('empty', str(t))
    total = [a for a, v in zip(itertools.product((-1, 0, 1), repeat=k), t) if all(a) and v is None]
    xs = list(range(1, k + 1))
    if len(total) == 1:
        clause = tuple(-s * x for s, x in zip(total[0], xs))
        if t == tab([clause], xs):
            return ('clause', k)
    mid = t[(3 ** k - 1) // 2]
    if mid is not None and len(mid) == k and t == tab([(l,) for l in mid], xs):
        return ('forced', k)
    return ('raw', k, str(t))


def check(T, root):
    allrecs = T.nodes[root][0]
    var = lambda rs: {abs(l) for c in rs for l in c}
    legal = strict = True
    tables, classes, conflicts, inputs = {}, {}, 0, 0
    for i, (recs, E, kids, label) in enumerate(T.nodes):
        rest = [r for r in allrecs if r not in recs]
        sh = var(recs) & var(rest)
        legal &= sh <= set(E) <= var(recs)
        if kids:
            strict &= all(any(x in T.nodes[k][1] for k in kids) for x in E)
        ren = {x: j + 1 for j, x in enumerate(E)}
        t = tab([tuple((1 if l > 0 else -1) * ren.get(abs(l), abs(l) + 100) for l in r) for r in recs],
                list(range(1, len(E) + 1)))
        tables[i] = t
        inputs += len(t)
        conflicts += sum(v is None for v in t)
        s = sig(t, len(E))
        if s[0] == 'raw':
            s = ('raw', len(E), tuple(E), s[2])
        classes.setdefault(len(E), set()).add(s)
    claims = []
    for kind, a, b in T.claims:
        if kind == 'attach':
            claims.append(tables[a] == tables[b] and T.nodes[a][1] == T.nodes[b][1])
        else:
            j = len(T.nodes[a][1])
            claims.append(T.nodes[a][1] == list(range(1, j + 1)) and tables[a] == tab([chain_clause(j)], range(1, j + 1)))
    per = {k: len(v) for k, v in sorted(classes.items())}
    kinds = {k: sorted({s[0] for s in v}) for k, v in sorted(classes.items())}
    return dict(nodes=len(T.nodes), records=len(allrecs), legal=legal, strict=strict, claims=len(claims),
                claims_hold=all(claims), partial_inputs=inputs, conflicting_inputs=conflicts,
                classes_per_arity=per, kinds=kinds, b=max(per.values()))


def section4():
    n, m, c, t, y, e = 7, 3, 6, 7, 8, 5
    X = set(range(1, n + 1))
    A = chain_clause(n)
    flip = lambda S: tuple(-l if abs(l) in S else l for l in A)
    variants = [flip({c})] + [flip({c, z}) for z in (2, 3, 4, 5, t)]
    ordinary = [(1, -2, 3, 7), (1, 2, -4, -5, 7), (1, -3, 4, -5, -6, 7)]
    T = Tree()
    cur = T.join([T.leaf(A), T.chain([(c,), (t,), (y,)])], X | {y}, 'high')
    for r in variants + ordinary:
        cur = T.attach(cur, r)
    for j in range(n - 1, e, -1):
        cur = T.attach(cur, chain_clause(j))
    cur = T.join([cur, T.leaf(chain_clause(e))], set(range(1, e + 1)), 'Ee')
    T.claims.append(('chain', cur, None))
    for j in range(e, m + 1, -1):
        cur = T.join([cur, T.leaf((j,))], set(range(1, j)), 'drop')
        T.claims.append(('chain', cur, None))
        cur = T.join([cur, T.leaf(chain_clause(j - 1))], set(range(1, j)), 'Ej')
        T.claims.append(('chain', cur, None))
    cur = T.join([cur, T.chain([(i,) for i in range(2, m + 2)])], {1}, 'x1')
    root = T.join([cur, T.leaf((1,))], set(), 'root')
    return check(T, root)


def section5(early=False):
    n, m, t, e = 8, 3, 8, 4
    X = set(range(1, n + 1))
    blocks = [[7, 8], [5, 6]]
    pairs = [[9, 10], [11, 12]]
    A = chain_clause(n)
    flip = lambda S: tuple(-l if abs(l) in S else l for l in A)
    changes = [{5}, {6}, {7}, {8}, {2, 7}, {3, 5}, {4, 6, 8}]
    ordinary = [(1, -2, 3, 8), (1, 2, -3, -5, 8), (1, -2, 4, -6, -7, 8), (1, 3, -4, 5, -6, 7, 8)]
    T = Tree()
    cur, priv = T.leaf(A), set()
    for p in pairs:
        priv |= set(p)
        cur = T.join([cur, T.chain([(v,) for v in p])], X | priv, 'ascend')
    used = set()
    for i, blk in enumerate(blocks):
        hide = sorted(priv, reverse=True)[:1 if i == 0 else 2]
        priv -= set(hide)
        cur = T.join([cur, T.chain([(v,) for v in blk])], X | priv, 'descend')
        if i == 0:
            for r in ordinary:
                cur = T.attach(cur, r)
            if early:
                used.add(frozenset({5}))
                cur = T.attach(cur, flip({5}))
        for ch in changes:
            if frozenset(ch) not in used and ch & set(blk):
                used.add(frozenset(ch))
                cur = T.attach(cur, flip(ch))
    assert len(used) == len(changes) and len(priv) == 1
    for j in range(n - 1, e, -1):
        cur = T.attach(cur, chain_clause(j))
    cur = T.join([cur, T.leaf(chain_clause(e))], set(range(1, e + 1)), 'Ee')
    T.claims.append(('chain', cur, None))
    cur = T.join([cur, T.chain([(i,) for i in range(2, m + 2)])], {1}, 'x1')
    root = T.join([cur, T.leaf((1,))], set(), 'root')
    return check(T, root)


def main():
    out = dict(sec4=section4(), sec5=section5())
    control = section5(early=True)
    out['control_variant_before_its_block'] = dict(claims_hold=control['claims_hold'], b=control['b'])
    print(json.dumps(out), flush=True)
    ok = all(out[k]['legal'] and out[k]['strict'] and out[k]['claims_hold'] and out[k]['b'] == 1 for k in ('sec4', 'sec5'))
    ok &= not control['claims_hold'] and control['b'] > 1
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'upper.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
