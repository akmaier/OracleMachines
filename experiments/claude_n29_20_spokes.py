"""N29-20: does the two-spoke local count equal 43 or 45? Exhaustive comparison on small pinned contexts.

Setting: L = 1, D = 2, local exposure; boundary x = 1, private y = 2, z = 3, positive units (1), (2), (3).
  F1 = units + (1,2), (1,-3)        F2 = units + (1,-2), (-1,3)
(after renaming y <-> z the pair differs only in (x | y) versus (-x | y), with the shared spoke (x | -z)).

  * every pinned context on x and two fresh variables 4, 5 (positive units on 4, 5) with one to three distinct
    clauses of width 2 or 3, each containing at least one positive literal and together using all of 1, 4, 5
    (675 contexts): F1 and F2 both get the minimum 1 on every one;
  * the midnight width condition: a context with no clause of width 3 (glued widths {2}) gives 1 on both, as the
    midnight review proves for every context size; checked here on all such contexts;
  * sixteen named contexts: the seven morning tests X, Z, A, M, Q, S, R and K (as shifted in N29-12), the midnight
    tests V, W, Y, H, G, J and the N29-13 contexts C1, C2: 1 on both fragments on every one;
  * minima are decided by the exact one-class-per-arity procedure of N29-09 (all binary groupings, every local
    exposure, classes by signed-bijection search; validated there against the K28-03 search).

No separation is claimed and no equality for all contexts is proved. Writes experiments/results/n29-20-spokes/spokes.json.
"""
import itertools
import json
import sys
from collections import Counter
from pathlib import Path

from experiments.claude_n29_09_biip import one_table
from experiments.claude_n29_12_two import TESTS, SEP

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/n29-20-spokes'
U = [(1,), (2,), (3,)]
F1 = U + [(1, 2), (1, -3)]
F2 = U + [(1, -2), (-1, 3)]
FRESH = [4, 5]
VS = [1] + FRESH
MIDNIGHT = {'V': [(1, 4, -5, 6, 7), (-1, -5, 7)], 'W': [(-1, -4, -5, -6, 7), (4, -5, 7)],
            'Y': [(-1, -4, -5, -6, 7), (1, 4, 7), (-4, 6)], 'H': [(1, -4, -5, 6, -7), (1, 6, -7), (4, 6, -7)],
            'G': [(1, -4, 5, -6, -7), (-1, 5, -7), (1, 4, -6)]}
NAMED = dict(TESTS, **MIDNIGHT, J=SEP['D'], C1=SEP['C1'], C2=[(1, -4, -5, -6), (1, 4, 6)])


def contexts():
    lits = [tuple(s * v for s, v in zip(sg, S)) for w in (2, 3) for S in itertools.combinations(VS, w)
            for sg in itertools.product((1, -1), repeat=w) if 1 in sg]
    for k in (1, 2, 3):
        for G in itertools.combinations(lits, k):
            if {abs(l) for c in G for l in c} == set(VS):
                yield list(G)


def b(R):
    return 1 if one_table(R) else 2


def main():
    rows, ok = [], True
    for G in contexts():
        H = [(v,) for v in FRESH] + G
        r = [b(F1 + H), b(F2 + H)]
        narrow = all(len(c) == 2 for c in G)
        ok &= r == [1, 1]
        rows.append(dict(context=[list(c) for c in G], minima=r, no_width_three=narrow))
    named = {}
    for k, G in NAMED.items():
        H = [(v,) for v in sorted({abs(l) for c in G for l in c} - {1})] + G
        named[k] = [b(F1 + H), b(F2 + H)]
        ok &= named[k] == [1, 1]
    tally = Counter((tuple(x['minima']), x['no_width_three']) for x in rows)
    summary = dict(named=named, contexts=len(rows), split=sum(x['minima'][0] != x['minima'][1] for x in rows),
                   tally={f'{a[0]},{a[1]} no_width_three={n}': c for (a, n), c in sorted(tally.items())})
    print(json.dumps(summary), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'spokes.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1, sort_keys=True) + '\n')
    ok &= summary['contexts'] == 675
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
