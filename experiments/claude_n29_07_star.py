"""N29-07: positive stars at the named variable, L = 1, D = 2, local exposure.

The original S_s has units (1), (2), ..., (s+1) and the star clauses (1, j) for j = 2..s+1 (named x = 1). Contexts
use x and fresh positions 7, 8 (with positive units), compatible with the all-positive completion. Minima by the exact
N29-09 decision (all binary groupings, every local exposure).

Columns over s = 0..3, one per observed pattern in the scratch scan of 143 contexts, plus dawn vertex 13.0 moved to
fresh positions 7, 8 as a context:
  empty            1 2 2 1
  R                2 2 2 1     R = {(1,7,8), (-1,7,8)}
  R + (1,-7)       2 2 1 1
  (1,-7), (-1,7)   2 1 1 1
  (-7, 8)          1 1 1 1
  vertex 13.0      2 2 2 1
Every pair among S_0..S_3 is separated; in every column, from s = 1 on, a one stays a one.

Writes experiments/results/n29-07-star/star.json.  About 3 minutes.
"""
import itertools
import json
import sys
from importlib import import_module
from pathlib import Path

from experiments.claude_n29_09_biip import one_table

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/n29-07-star'
squares = import_module('experiments.results.cnf-opus-dec29-evening-review.squares')
R = [(1, 7, 8), (-1, 7, 8)]
EXPECT = {'empty': [1, 2, 2, 1], 'R': [2, 2, 2, 1], 'R+(1,-7)': [2, 2, 1, 1], '(1,-7),(-1,7)': [2, 1, 1, 1],
          '(-7,8)': [1, 1, 1, 1], 'vertex 13.0': [2, 2, 2, 1]}


def star(s):
    return [(1,)] + [(2 + j,) for j in range(s)] + [(1, 2 + j) for j in range(s)]


def contexts():
    ren = lambda c: tuple(l if abs(l) == 1 else (l + 5 if l > 0 else l - 5) for l in c)
    v = [ren(c) for c in sorted(squares.squares()[13][0])[0]]
    C = {'empty': [], 'R': R, 'R+(1,-7)': R + [(1, -7)], '(1,-7),(-1,7)': [(1, -7), (-1, 7)],
         '(-7,8)': [(-7, 8)], 'vertex 13.0': v}
    out = {}
    for k, G in C.items():
        fresh = sorted({abs(l) for c in G for l in c} - {1})
        out[k] = [(f,) for f in fresh] + G
    return out


def main():
    cols = {}
    for name, H in contexts().items():
        cols[name] = [1 if one_table(star(s) + H) else 2 for s in range(4)]
        print(name, cols[name], flush=True)
    ok = cols == EXPECT
    pairs = {f'{a}-{b}': [k for k, c in cols.items() if c[a] != c[b]] for a, b in itertools.combinations(range(4), 2)}
    ok &= all(pairs.values())
    ok &= all(c[t] == 1 for c in cols.values() for s in range(1, 4) if c[s] == 1 for t in range(s, 4))
    data = dict(columns=cols, separating=pairs)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'star.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
