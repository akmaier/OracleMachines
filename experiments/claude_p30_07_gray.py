"""P30-07: can an unrestricted context separate the Gray edge? Small analogues at L = 1, D = 2, local exposure.

Setting: boundary x = 1 positive; selectors 2, 3 free (the four vertices are the selector words); core positions
4, 5 forced by positive units; every nonunit contains +1, so the original has exactly the four selector models.
A vertex record set is the nonunits with positive units on 1, 4, 5 and the selector units of its word. The isolated-unit
test U_q adds q fresh units (positions 20, 21, ...). The threshold of a vertex is the least q with b = 1.

  * weak analogue W1 = (1,5), (1,2,3,-4): thresholds 00: 0, 01: 1, 10: 1, 11: 1, each certified exactly (b = 1 by the
    one-class-per-arity decision of N29-09 with an explicit tree recorded for 00 at q = 0, b = 2 by its exhaustive
    lower check); the edges {00,01} and {00,10} have the same extremes as the full square, so every isolated-unit
    column gives the edge and the square the same answer;
  * weak analogue W2 = (1,-2), (1,3,-5), (1,-3,-4,5), (1,-3,4,-5): thresholds 00: 1, 01: 2, 10: 1, 11: 1, certified the
    same way; the edges {00,01} and {01,11} collide with the square;
  * three pinned contexts on x and fresh 6, 7 tried on W1 give 1 on all four vertices (no separation).

Neither analogue has four distinct thresholds: no small strict Gray analogue is claimed. Writes
experiments/results/p30-07-gray/gray.json.
"""
import json
import sys
from pathlib import Path

from experiments.claude_n29_09_biip import one_table, witness, tree_rows

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/p30-07-gray'
WORDS = [(0, 0), (0, 1), (1, 0), (1, 1)]
W1 = [(1, 5), (1, 2, 3, -4)]
W2 = [(1, -2), (1, 3, -5), (1, -3, -4, 5), (1, -3, 4, -5)]
EXPECT = {'W1': {(0, 0): 0, (0, 1): 1, (1, 0): 1, (1, 1): 1}, 'W2': {(0, 0): 1, (0, 1): 2, (1, 0): 1, (1, 1): 1}}
CONTEXTS = [[(-7, -1, 6), (-6, -1, 7), (6, 7)], [(-7, 1), (-7, 1, 6)], [(1, 6, 7)]]


def vertex(N, v):
    return [(1,), (4,), (5,), (2 if v[0] else -2,), (3 if v[1] else -3,)] + list(N)


def threshold(N, v, top=3):
    for q in range(top):
        if one_table(vertex(N, v) + [(20 + j,) for j in range(q)]):
            return q
    return None


def extremes_collide(th):
    lo, hi = min(th.values()), max(th.values())
    return [[list(a), list(b)] for i, a in enumerate(WORDS) for b in WORDS[i + 1:]
            if sum(x != y for x, y in zip(a, b)) == 1 and {th[a], th[b]} == {lo, hi}]


def main():
    ok, out = True, {}
    for name, N in (('W1', W1), ('W2', W2)):
        th = {v: threshold(N, v) for v in WORDS}
        ok &= th == EXPECT[name]
        lo = min(th, key=th.get)
        tree = tree_rows(witness(vertex(N, lo) + [(20 + j,) for j in range(th[lo])]), [])
        out[name] = dict(nonunits=[list(c) for c in N], thresholds={''.join(map(str, v)): t for v, t in th.items()},
                         distinct=len(set(th.values())), colliding_edges=extremes_collide(th),
                         tree_at_first_threshold=tree)
        ok &= len(out[name]['colliding_edges']) == 2
    rows = []
    for G in CONTEXTS:
        H = [(6,), (7,)] + G
        b = {''.join(map(str, v)): 1 if one_table(vertex(W1, v) + H) else 2 for v in WORDS}
        rows.append(dict(context=[list(c) for c in G], minima=b))
        ok &= set(b.values()) == {1}
    out['W1_contexts'] = rows
    print(json.dumps({k: (v['thresholds'], v['colliding_edges']) if k != 'W1_contexts' else [r['minima'] for r in v]
                      for k, v in out.items()}), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'gray.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
