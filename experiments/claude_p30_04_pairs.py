"""P30-04: which of the four remaining vertex pairs separate? Exact columns on the P30-03 context set.

Setting: L = 1, D = 2, local exposure, positive units (1), (2), (3); squares and vertex order from the evening census
(squares.py, unchanged). Pairs: 0 vs 1 in squares 2 and 8, 2 vs 3 in squares 5 and 16. Square 16 is covered by
P30-03 (b(v2) = b(v3) on all 143 columns there); this module computes the other three pairs on the same 143 contexts
(R, R + (1,4), R + (1,-4), X, Z, A, M and every one or two of the 16 compatible nonunits on x, 4, 5).

A distinguishing column is recorded with both minima (b = 1 by the exact decision with a recorded tree, b = 2 by its
all-groupings lower check). Writes experiments/results/p30-04-pairs/pairs.json.
"""
import itertools
import json
import sys
from importlib import import_module
from pathlib import Path

from experiments.claude_n29_09_biip import one_table, witness, tree_rows
from experiments.claude_p30_03_edge import NAMED, single_nonunits

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/p30-04-pairs'
squares = import_module('experiments.results.cnf-opus-dec29-evening-review.squares')
U = [(1,), (2,), (3,)]
PAIRS = [(2, 0, 1), (8, 0, 1), (5, 2, 3)]


def contexts():
    singles = single_nonunits()
    out = dict(NAMED, **{'single ' + str(c): [c] for c in singles})
    out.update({'pair ' + str(a) + ' ' + str(b): [a, b] for a, b in itertools.combinations(singles, 2)})
    return out


def main():
    g = squares.squares()
    ctx = contexts()
    ok = len(ctx) == 143
    out = {}
    for sq, a, b in PAIRS:
        va, vb = sorted(g[sq][a])[0], sorted(g[sq][b])[0]
        cols, first = {}, None
        for name, G in ctx.items():
            fresh = sorted({abs(l) for c in G for l in c} - {1})
            H = [(f,) for f in fresh] + G
            m = [1 if one_table(U + list(v) + H) else 2 for v in (va, vb)]
            cols[name] = m
            if m[0] != m[1] and first is None:
                first = name
        rec = dict(vertices=[list(map(list, va)), list(map(list, vb))], distinguishing=sorted(k for k, v in cols.items() if v[0] != v[1]),
                   columns=cols)
        if first is not None:
            G = ctx[first]
            fresh = sorted({abs(l) for c in G for l in c} - {1})
            H = [(f,) for f in fresh] + G
            one = va if cols[first][0] == 1 else vb
            rec['first'] = first
            rec['tree_for_one'] = tree_rows(witness(U + list(one) + H), [])
        out[f'{sq}.{a}.{b}'] = rec
        print(sq, a, b, 'distinguishing', len(rec['distinguishing']), first, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'pairs.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
