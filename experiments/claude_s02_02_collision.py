"""S02-02: the Section 2 layout of the January 2 noon review at m = floor(p/2) - 1.

The noon bridge checker `verify` stops at the first arity with two table signatures. This module replays the same
layout one step past its stated range, without the assertion `len(rest)//2 > r`, and records every node: its
exposure size, the signature used by `verify` (exposed forced units, residual widths, free exposed positions) and
the phase of the layout. The signature computation is a copy of `verify`; on every length inside the proved range it
is checked against `verify` itself.

Writes experiments/results/s02-02-collision/collision.json.
"""
from collections import Counter, defaultdict
from importlib import import_module
from itertools import product
import json
import sys
from pathlib import Path

bridge = import_module("experiments.results.cnf-opus-jan02-noon-review.bridge")

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/s02-02-collision'


def layout(rows, anchors, chain, r):
    """bridge.layout with the range assertion removed and phase labels attached to joins."""
    units = {abs(c[0]): c for c in rows if len(c) == 1}
    fresh = chain[-1][1:]
    P = set(units) - set(chain[-1])
    A, B = [set(map(abs, c)) for c in anchors]
    assert A.isdisjoint(B) and len(A) == len(B) and A | B <= P
    rest = sorted(P - A - B)
    events, phases = [], []
    left = set(rows)
    index = {c: i for i, c in enumerate(rows)}

    def leaf(c):
        left.remove(c)
        events.append(index[c])
        phases.append(None)

    def append(c, phase, hide=()):
        leaf(c)
        events.append(hide)
        phases.append(phase)

    leaf(chain[-1])
    for j in range(len(fresh) - 1, r - 1, -1):
        append(units[fresh[j]], 'chain', (fresh[j],))
        if j > r:
            append(chain[j - 1], 'chain')
    for side, opposite in enumerate((B, A)):
        if side:
            leaf(chain[r - 1])
        append(anchors[side], 'branch %d' % side)
        for v in sorted(opposite) + rest[side::2]:
            append(units[v], 'branch %d' % side)
    events.append(())
    phases.append('merge')
    for c in sorted(left):
        if len(c) > 1 and any(abs(x) == 2 for x in c):
            assert any(units[abs(x)] == (x,) and abs(x) in P for x in c)
            append(c, 'merge')
    append((1,), 'descent', (2,))
    for c in sorted(left):
        if len(c) > 1:
            append(c, 'descent')
    for v in fresh[1:r]:
        append(units[v], 'descent', (v,))
    append(units[fresh[0]], 'root', None)
    assert not left
    return events, phases, len(rest)


def record(rows, events, phases):
    """The node loop of bridge.verify, recording signatures instead of asserting one per arity."""
    assert len(set(rows)) == len(rows)
    degrees = Counter(abs(x) for c in rows for x in c)
    stack, nodes = [], []
    for e, phase in zip(events, phases):
        if isinstance(e, int):
            c = rows[e]
            support = set(map(abs, c))
            counts = Counter(support)
            u, clauses = ({c[0]}, set()) if len(c) == 1 else (set(), {c})
            E = support
        else:
            d, v, b, y = stack.pop()
            counts, u, clauses, x = stack.pop()
            counts.update(d)
            u.update(v)
            clauses.update(b)
            E = set() if e is None else (x | y) - set(e)
            assert e is None or set(e) <= x | y
        forced = set(map(abs, u))
        assert all(counts[v] == degrees[v] and v in forced for v in counts.keys() - E)
        residual = {tuple(x for x in c if -x not in u) for c in clauses if u.isdisjoint(c)}
        variables = [abs(x) for c in residual for x in c]
        assert all(len(c) >= 2 for c in residual)
        assert len(set(variables)) == len(variables) and set(variables) <= E - forced
        signature = (len(forced & E), tuple(sorted(map(len, residual))), len(E - forced) - len(variables))
        nodes.append((len(E), signature, 'leaf' if phase is None else phase))
        stack.append((counts, u, residual, E))
    return nodes


def summary(nodes):
    by = defaultdict(Counter)
    for a, sig, phase in nodes:
        by[a][(sig, phase)] += 1
    table = []
    for a in sorted(by):
        sigs = sorted({sig for sig, _ in by[a]})
        table.append(dict(arity=a, signatures=[dict(forced=s[0], residual=list(s[1]), free=s[2],
                                                    phases=sorted({ph for (t, ph) in by[a] if t == s}))
                                               for s in sigs]))
    return table


def run(s, free, m, varied, tiny=False):
    rows, anchors, chain, r = bridge.case(s, free, m, varied, tiny)
    events, phases, q = layout(rows, anchors, chain, r)
    nodes = record(rows, events, phases)
    table = summary(nodes)
    return rows, events, r, q, table


def main():
    out = dict(cases=[], inside_range_agrees_with_verify=0)
    settings = [('tiny', 0, None, None, (0,))] + [('family', s, f, 44 * s + 17 + f, None) for s, f in [(1, 1), (1, 2)]]
    for name, s, f, p, _ in settings:
        if name == 'tiny':
            p, g = 8, 2
            keys = [()]
        else:
            g = 10 * s + 4
            keys = list(product((-1, 1), repeat=f))
        lo, hi = 2 * g - 1, p // 2 - 2
        # Inside the proved range the copy of the signature loop must agree with bridge.verify.
        for m in range(lo, hi + 1):
            for varied in (False, True):
                for free in keys:
                    rows, events, r, q, table = run(s, free, m, varied, name == 'tiny')
                    ref = bridge.verify(rows, bridge.layout(rows, *bridge.case(s, free, m, varied, name == 'tiny')[1:]))
                    mine = {t['arity']: t['signatures'] for t in table}
                    assert all(len(v) == 1 for v in mine.values())
                    assert {a: (v[0]['forced'], tuple(v[0]['residual']), v[0]['free']) for a, v in mine.items()} == ref
                    out['inside_range_agrees_with_verify'] += 1
        m = p // 2 - 1
        for varied in (False, True):
            common = None
            for free in keys:
                rows, events, r, q, table = run(s, free, m, varied, name == 'tiny')
                if common is None:
                    common = table
                assert table == common
            collisions = [t for t in common if len(t['signatures']) > 1]
            out['cases'].append(dict(name=name, s=s, f=f, p=p, G=g, m=m, r=r, q=q, W=m + 1, H=r + 1 + p,
                                     varied=varied, keys=len(keys), collisions=collisions,
                                     high=[t for t in common if t['arity'] > m + 1]))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'collision.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    for c in out['cases']:
        print(c['name'], c['p'], c['m'], c['varied'], [(t['arity'], len(t['signatures'])) for t in c['collisions']])
    print('inside range agrees', out['inside_range_agrees_with_verify'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
