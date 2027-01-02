"""V02-01: independent replay of the two-arm construction of the January 2 evening review, Section 1.

Instance: January 1 afternoon family (record from the noon bridge `case`, unchanged), all-negative chain C_1..C_m.
Layout as stated in the review:
  * peel z_m from C_m (derived copy of C_(m-1)); keep the leaf C_(m-1);
  * arm 0: derived copy + R_0 = (x v -a_1 v -a_2), then the units of a_3, a_4, then half of the other private units;
  * arm 1: leaf C_(m-1) + R_1 = (x v -a_3 v -a_4), then the units of a_1, a_2, then the other half;
  * merge without hiding; append the guard unit and every remaining nonunit;
  * append the fresh units z_(m-1), ..., z_2 hiding each, then z_1 with empty root exposure.

The checker here is written from scratch. At every node it rebuilds the table from the node's own records:
unit propagation on empty input, residual clauses on the exposure after substitution, subsumed residual clauses
dropped. Masks are checked (shared positions exposed, hidden positions complete and fixed, strict containment).
A table is summarised by (forced exposed, residual shape, free exposed); the residual shape is recognised only
as empty, one clause, or a sunflower (all pairwise intersections equal one kernel), which determines the table up
to signed renaming. Anything else is recorded verbatim, so it can only match an identical residual.

Writes experiments/results/v02-01-arms/arms.json.
"""
from collections import defaultdict
from importlib import import_module
from itertools import combinations, product
import json
import sys
from pathlib import Path

bridge = import_module("experiments.results.cnf-opus-jan02-noon-review.bridge")

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/v02-01-arms'


def propagate(rows):
    val = {}
    changed = True
    while changed:
        changed = False
        for c in rows:
            open_ = [l for l in c if abs(l) not in val]
            if any(val.get(abs(l)) == (l > 0) for l in c):
                continue
            assert open_, 'conflict on empty input'
            if len(open_) == 1:
                val[abs(open_[0])] = open_[0] > 0
                changed = True
    return val


def shape(res):
    res = [c for c in res if not any(set(d) < set(c) for d in res)]
    if not res:
        return ()
    if len(res) == 1:
        return ('clause', len(res[0]))
    sets = [frozenset(c) for c in res]
    kernel = frozenset.intersection(*sets)
    if all(a & b == kernel for a, b in combinations(sets, 2)):
        return ('sunflower', len(kernel), tuple(sorted(len(s) - len(kernel) for s in sets)))
    return ('raw', tuple(sorted(tuple(sorted(c)) for c in res)))


class Tree:
    def __init__(self, rows):
        self.rows = rows
        self.left = set(rows)
        self.stack = []
        self.nodes = []
        self.occ = defaultdict(int)
        for c in rows:
            for l in c:
                self.occ[abs(l)] += 1

    def node(self, recs, E, phase, children=None):
        cnt = defaultdict(int)
        for c in recs:
            for l in c:
                cnt[abs(l)] += 1
        support = set(cnt)
        shared = {v for v in support if cnt[v] < self.occ[v]}
        assert shared <= E <= support, phase
        if children:
            assert E <= children[0] | children[1], 'strict'
        val = propagate(recs)
        assert support - E <= set(val), 'hidden position not fixed'
        res = []
        for c in recs:
            if any(val.get(abs(l)) == (l > 0) for l in c):
                continue
            r = tuple(l for l in c if abs(l) not in val)
            assert set(map(abs, r)) <= E
            res.append(r)
        forced = len(set(val) & E)
        var = {abs(l) for c in res for l in c}
        sig = (forced, shape(res), len(E - set(val) - var))
        self.nodes.append((len(E), sig, phase))
        return E

    def leaf(self, c, phase='leaf'):
        self.left.remove(c)
        E = self.node([c], set(map(abs, c)), phase)
        self.stack.append(([c], E))

    def join(self, phase, hide=(), root=False):
        (rb, eb), (ra, ea) = self.stack.pop(), self.stack.pop()
        recs = ra + rb
        E = set() if root else (ea | eb) - set(hide)
        self.node(recs, E, phase, (ea, eb))
        self.stack.append((recs, E))

    def append(self, c, phase, hide=(), root=False):
        self.leaf(c)
        self.join(phase, hide, root)


def build(s, free, m):
    rows, _, chain, _ = bridge.case(s, free, m)
    p = 44 * s + 17 + len(free)
    units = {abs(c[0]): c for c in rows if len(c) == 1}
    R0, R1 = (1, -4, -3), (1, -6, -5)
    R0, R1 = tuple(sorted(R0, key=abs)), tuple(sorted(R1, key=abs))
    assert R0 in rows and R1 in rows and all(units[v] == (v,) for v in (3, 4, 5, 6))
    rest = [v for v in range(2, p + 2) if v not in (3, 4, 5, 6)]
    fresh = chain[-1][1:]
    t = Tree(rows)
    t.leaf(chain[-1])
    t.append(units[fresh[-1]], 'peel', (fresh[-1],))
    t.append(R0, 'arm 0')
    for v in [5, 6] + rest[0::2]:
        t.append(units[v], 'arm 0')
    t.leaf(chain[-2])
    t.append(R1, 'arm 1')
    for v in [3, 4] + rest[1::2]:
        t.append(units[v], 'arm 1')
    t.join('merge')
    t.append((1,), 'guard')
    for c in sorted(c for c in t.left if len(c) > 1):
        t.append(c, 'nonunit')
    for z in fresh[-2:0:-1]:
        t.append(units[z], 'descent', (z,))
    t.append(units[fresh[0]], 'root', root=True)
    assert not t.left and len(t.stack) == 1
    return t, p


def run(s, free, m):
    t, p = build(s, free, m)
    by = defaultdict(set)
    for a, sig, ph in t.nodes:
        by[a].add(sig)
    clashes = {a: sorted(map(str, v)) for a, v in by.items() if len(v) > 1}
    raw = sum(1 for a, sig, ph in t.nodes if sig[1] and sig[1][0] == 'raw')
    arm = [a for a, sig, ph in t.nodes if ph.startswith('arm')]
    desc = [a for a, sig, ph in t.nodes if ph in ('merge', 'guard', 'nonunit', 'descent')]
    return dict(p=p, m=m, nodes=len(t.nodes), clashes=clashes, raw_residuals=raw,
                arm_max=max(arm), descent_min=min(desc), merge=[list(map(str, n)) for n in t.nodes if n[2] == 'merge'])


def main():
    out = []
    for s, f in [(1, 1), (1, 2)]:
        p, G = 44 * s + 17 + f, 10 * s + 4
        for m in range(2 * G - 1, p // 2 + 1):
            for free in product((1, -1), repeat=f):
                r = run(s, free, m)
                r.update(s=s, f=f, key=list(free), expected_one=m <= p // 2 - 1)
                out.append(r)
                print(s, f, m, free, len(r['clashes']), r['arm_max'], r['descent_min'], flush=True)
    bad = [r for r in out if (not r['clashes']) != r['expected_one']]
    data = dict(cases=out, score_one=sum(not r['clashes'] for r in out),
                boundary_clashes=sum(bool(r['clashes']) for r in out), disagreements=len(bad))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'arms.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print({k: v for k, v in data.items() if k != 'cases'}, flush=True)
    return 0 if not bad else 1


if __name__ == '__main__':
    sys.exit(main())
