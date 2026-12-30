"""P30-03: can square 16's edge 5 be separated from the full square (16.5.8)? Exact columns on fixed contexts.

Setting: L = 1, D = 2, local exposure; boundary x = 1, private y = 2, z = 3, positive units (1), (2), (3). Square 16 of
the evening census (order of N29-13; read with the evening squares.py, unchanged) has the vertices
    v0 = (1,-3), (1,-2,-3), (1,3)    v1 = (1,-3), (1,-2,3), (1,3)
    v2 = (1,-3), (1,2,-3), (1,3)     v3 = (1,-3), (1,2,3), (1,3)
and edge 5 = {v0, v2}. A separator needs b(v0) = b(v2) and b(v1) or b(v3) different.

  * the vertices and edge are read from the census and checked against the list above;
  * columns: every compatible pinned context on x and fresh 4, 5 with exactly one nonunit (the 16 nonunits of the
    dawn completeness list), every one with exactly two of them (120), the dawn contexts R, R + (1,4), R + (1,-4), and the morning tests X, Z, A, M:
    in every column b(v0) = b(v1) and b(v2) = b(v3) (the ternary's z-sign never matters), so no column separates
    edge 5 from the full square;
  * minima by the exact one-class-per-arity decision of N29-09 (all binary groupings, every local exposure).

Writes experiments/results/p30-03-edge/edge.json.
"""
import itertools
import json
import sys
from importlib import import_module
from pathlib import Path

from experiments.claude_n29_09_biip import one_table

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/p30-03-edge'
squares = import_module('experiments.results.cnf-opus-dec29-evening-review.squares')
U = [(1,), (2,), (3,)]
EXPECTED = [((1, -3), (1, -2, -3), (1, 3)), ((1, -3), (1, -2, 3), (1, 3)),
            ((1, -3), (1, 2, -3), (1, 3)), ((1, -3), (1, 2, 3), (1, 3))]
R = [(1, 4, 5), (-1, 4, 5)]
NAMED = {'R': R, 'R+(1,4)': R + [(1, 4)], 'R+(1,-4)': R + [(1, -4)],
         'X': [], 'Z': [(1, 4)], 'A': [(1, 4, 5)], 'M': [(-1, 4, 5)]}


def single_nonunits():
    out = set()
    for a, b, c in itertools.product((0, -1, 1), (0, -4, 4), (0, -5, 5)):
        row = tuple(t for t in (a, b, c) if t)
        if len(row) >= 2 and max(row) > 0:
            out.add(tuple(sorted(row, key=abs)))
    return sorted(out, key=lambda c: (len(c), c))


def main():
    g = squares.squares()[16]
    verts = [sorted(f)[0] for f in g[:4]]
    ok = verts == EXPECTED and g[5] == frozenset([verts[0], verts[2]]) and g[8] == frozenset(verts)
    cols = {}
    singles = single_nonunits()
    ok &= len(singles) == 16
    contexts = dict(NAMED, **{'single ' + str(c): [c] for c in singles})
    contexts.update({'pair ' + str(a) + ' ' + str(b): [a, b] for a, b in itertools.combinations(singles, 2)})
    for name, G in contexts.items():
        fresh = sorted({abs(l) for c in G for l in c} - {1})
        H = [(f,) for f in fresh] + G
        b = [1 if one_table(U + list(v) + H) else 2 for v in verts]
        sep = b[0] == b[2] and (b[1] != b[0] or b[3] != b[0])
        cols[name] = dict(minima=b, paired=b[0] == b[1] and b[2] == b[3], separates=sep)
        ok &= cols[name]['paired'] and not sep
    ok &= len(cols) == 143
    patterns = {}
    for v in cols.values():
        k = ','.join(map(str, v['minima']))
        patterns[k] = patterns.get(k, 0) + 1
    data = dict(vertices=[list(map(list, v)) for v in verts], columns=cols, patterns=patterns)
    print(json.dumps(dict(columns=len(cols), patterns=patterns)), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'edge.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
