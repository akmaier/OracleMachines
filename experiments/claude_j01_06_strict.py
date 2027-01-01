"""J01-06: is the exchange monotonicity strict on actual scores? (January 1 midnight review, Section 2.)

Rows R_a = (h v b v c), R_b = (h v a v c), R_c = (h v a v b) with h, a, b, c = 2, 3, 4, 5 and a shared tail: none, x or
-x (x = 1, boundary unit (beta) in the core when the tail mentions x). High: units h, a, b, c positive; low: c
negative. High ~> low gives b_high >= b_low for every compatible pinned context; a strict separation needs a context
with b_high = 2 and b_low = 1.

Contexts (fresh units positive; those mentioning x only with a tail on x, each at the signs where compatible):
none, (z), (z v w), (beta v z), (-beta v z), (beta v -z). Exact minima: N29-09 local for every context, N29-10 strict
for the contexts with at most one fresh position. Every separation found carries an explicit one-table tree for the low
type (N29-09 `witness`, re-checked by the T31-05 `check_tree`); the high value 2 is the N29-09 exact decision over
all groupings and exposures (the K28-03 cross-check did not finish within 80 minutes on these record sets). Finite failures are bounded results only.

Writes experiments/results/j01-06-strict/strict.json.
"""
import json
import sys
from pathlib import Path

from experiments.claude_n29_09_biip import one_table, witness
from experiments.claude_n29_10_counts import one_table_strict
from experiments.claude_t31_05_layout import check_tree

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/j01-06-strict'
H, A, B, C = 2, 3, 4, 5
TAILS = {'none': (), 'x': (1,), '-x': (-1,)}


def typ(low, tail, beta):
    rows = [tuple(sorted((H,) + tuple(s for s in (A, B, C) if s != i) + tail, key=abs)) for i in (A, B, C)]
    units = [(H,), (A,), (B,), ((-C,) if low else (C,))]
    return rows + units + ([(beta,)] if tail else [])


def complete(G):
    fresh = sorted({abs(l) for c in G for l in c} - {1, H, A, B, C})
    return [(f,) for f in fresh] + list(G)


def contexts(tail, beta):
    out = [('none', []), ('(z)', [(6,)]), ('(z v w)', [(6, 7)])]
    if tail:
        out += [('(beta v z)', [(beta, 6)]), ('(-beta v z)', [(-beta, 6)]), ('(beta v -z)', [(beta, -6)])]
    return out


def main():
    rows, sep = [], []
    for tn, tail in TAILS.items():
        for beta in ((1, -1) if tail else (1,)):
            for name, G in contexts(tail, beta):
                fresh = len({abs(l) for c in G for l in c} - {1})
                for vis, f in (('local', one_table), ('strict', one_table_strict)):
                    if vis == 'strict' and fresh > 1:
                        continue
                    v = [1 if f(typ(lo, tail, beta) + complete(G)) else 2 for lo in (False, True)]
                    r = dict(tail=tn, beta=beta, context=name, visibility=vis, high=v[0], low=v[1])
                    rows.append(r)
                    print(r, flush=True)
                    if v[0] > v[1]:
                        sep.append(r)
    # certificate for every separation (all local): an explicit one-table tree for the low type, re-checked node by
    # node; the high value 2 rests on the N29-09 exact decision over all groupings
    ctx = {(t, b): dict(contexts(TAILS[t], b)) for t in TAILS for b in (1, -1)}
    for r in sep:
        tail, beta = TAILS[r['tail']], r['beta']
        G = ctx[(r['tail'], beta)][r['context']]
        lo = sorted(set(typ(True, tail, beta) + complete(G)))
        w = witness(lo)
        r['low_tree_checked'] = bool(w) and check_tree(lo, w)[0]
    viol = [r for r in rows if r['high'] < r['low']]
    data = dict(rows=rows, strict_separations=sep, monotonicity_violations=viol)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'strict.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('separations', len(sep), 'violations', len(viol), flush=True)
    ok = not viol and all(r['low_tree_checked'] for r in sep)
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
