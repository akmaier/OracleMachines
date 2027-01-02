"""V02-02: the two-arm construction of the January 2 evening review with one strict drop.

The only private position that can be completed inside an arm without forcing the guard is b = 2: its sole nonunit
(a_1 v b) is satisfied by the unit of b. This module inserts that drop, join (a_1 v b) while hiding b, right after
the unit of b on its arm, in every arm position and at the merge, and replays the tree with the V02-01 checker
(`Tree`, imported unchanged). It records the arm maximum, the descent minimum and every clash, for s = 1, f = 1, 2,
every key and m = 29, 30, 31.

Writes experiments/results/v02-02-drop/drop.json.
"""
from collections import defaultdict
from importlib import import_module
from itertools import product
import json
import sys
from pathlib import Path

from experiments.claude_v02_01_arms import Tree

bridge = import_module("experiments.results.cnf-opus-jan02-noon-review.bridge")
OUT = Path(__file__).resolve().parent.parent / 'experiments/results/v02-02-drop'


def build(s, free, m, where):
    """where = ('arm', i, k): drop on arm i after its k-th further unit (b's unit placed first there);
    ('merge',): hide b at the merge, with (a_1 v b) and b's unit on arm 0."""
    rows, _, chain, _ = bridge.case(s, free, m)
    p = 44 * s + 17 + len(free)
    units = {abs(c[0]): c for c in rows if len(c) == 1}
    R0, R1 = (1, -3, -4), (1, -5, -6)
    ab = (3, 2)
    assert R0 in rows and R1 in rows and ab in rows
    assert [c for c in rows if len(c) > 1 and any(abs(l) == 2 for l in c)] == [ab]
    rest = [v for v in range(7, p + 2)]
    side = 0 if where[0] == 'merge' else where[1]
    halves = [rest[0::2], rest[1::2]]
    halves[side] = [2] + halves[side]
    if len(halves[0]) > len(halves[1]) + 1:
        halves[1].append(halves[0].pop())
    fresh = chain[-1][1:]
    t = Tree(rows)
    t.leaf(chain[-1])
    t.append(units[fresh[-1]], 'peel', (fresh[-1],))

    def arm(i, R, opp):
        t.append(R, 'arm %d' % i)
        seq = opp + halves[i]
        for k, v in enumerate(seq):
            t.append(units[v], 'arm %d' % i)
            if where[0] == 'arm' and where[1] == i and k == where[2]:
                t.append(ab, 'drop', (2,))
        if where[0] == 'merge' and i == 0:
            t.append(ab, 'arm 0')

    arm(0, R0, [5, 6])
    t.leaf(chain[-2])
    arm(1, R1, [3, 4])
    t.join('merge', (2,) if where[0] == 'merge' else ())
    t.append((1,), 'guard')
    for c in sorted(c for c in t.left if len(c) > 1):
        t.append(c, 'nonunit')
    for z in fresh[-2:0:-1]:
        t.append(units[z], 'descent', (z,))
    t.append(units[fresh[0]], 'root', root=True)
    assert not t.left and len(t.stack) == 1
    return t, p, halves


def run(s, free, m, where):
    t, p, halves = build(s, free, m, where)
    by = defaultdict(set)
    for a, sig, ph in t.nodes:
        by[a].add(sig)
    clashes = sorted(a for a, v in by.items() if len(v) > 1)
    arm = [a for a, sig, ph in t.nodes if ph.startswith('arm') or ph == 'drop']
    desc = [a for a, sig, ph in t.nodes if ph in ('merge', 'guard', 'nonunit', 'descent')]
    return dict(p=p, m=m, where=list(where), clashes=clashes, arm_max=max(arm), descent_min=min(desc),
                merge=max(desc))


def main():
    out = []
    for s, f in [(1, 1), (1, 2)]:
        p = 44 * s + 17 + f
        for m in (29, 30, 31):
            for free in product((1, -1), repeat=f):
                n = (p - 6 + 1) // 2 + 2
                places = [('merge',)] + [('arm', i, k) for i in (0, 1) for k in range(2, n)]
                for w in places:
                    try:
                        r = run(s, free, m, w)
                    except AssertionError as e:
                        r = dict(p=p, m=m, where=list(w), illegal=str(e))
                    r.update(s=s, f=f, key=list(free))
                    out.append(r)
    ok = [r for r in out if 'clashes' in r and not r['clashes']]
    summary = defaultdict(lambda: [0, 0, 0])
    for r in out:
        k = '%d/%d' % (r['p'], r['m'])
        summary[k][0] += 1
        summary[k][1] += 'clashes' in r and not r['clashes']
        summary[k][2] += 'illegal' in r
    data = dict(trees=len(out), score_one=len(ok),
                by_length={k: dict(trees=v[0], score_one=v[1], illegal=v[2]) for k, v in sorted(summary.items())},
                cases=out)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'drop.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print(data['by_length'], flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
