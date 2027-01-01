"""N01-03: can a dense exterior distinguish two actual pin patterns? (January 1 afternoon / noon reviews.)

The four-position original of the noon review (Section 4, "two versus three"): x = 1, a = 2, b = 3, c = 4 with x, b
pinned positive and rows (x v a), (b v c), (a v b). All four assignments of (a, c) are models; a pin pattern fixes a
and c to +, - or free (9 patterns). Singleton leaves and binary joins.

  * exteriors attached through x with positive fresh units, the same for every completion: none; single clauses
    (x v z), (x v z v w), (x v -z v -w) as controls; nested dense intervals (x v z1), (x v z1 v z2) and
    (x v z1 v z2), (x v z1 v z2 v z3); disjoint widths {2, 3};
  * exact minima of every completion (N29-09 local, N29-10 strict); every local value 1 carries an explicit
    N29-09 witness tree re-checked node by node (T31-05 `check_tree`); every value 2 is the exact decision over all
    groupings and exposures;
  * for every pair of pin patterns: least endpoint (different minima over the fibres under some exterior) and
    greatest endpoint (different maxima), separately, for each exterior class (dense only, or all).

The larger N01 family (at least 106 positions) is far beyond exact decisions and is not run.

Writes experiments/results/n01-03-patterns/patterns.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_n29_09_biip import one_table, witness
from experiments.claude_n29_10_counts import one_table_strict
from experiments.claude_t31_05_layout import check_tree

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/n01-03-patterns'
ROWS = [(1, 2), (3, 4), (2, 3)]
EXTERIORS = {
    'none': ([], False),
    '(x v z)': ([(1, 10)], False),
    '(x v z v w)': ([(1, 10, 11)], False),
    '(x v -z v -w)': ([(1, -10, -11)], False),
    'nested {2,3}': ([(1, 10), (1, 10, 11)], True),
    'nested {3,4}': ([(1, 10, 11), (1, 10, 11, 12)], True),
    'disjoint {2,3}': ([(1, 10), (1, 11, 12)], True),
}


def completion(a, c, G):
    fresh = sorted({abs(l) for cl in G for l in cl} - {1})
    return sorted(set(ROWS + [(1,), (3,), ((2,) if a > 0 else (-2,)), ((4,) if c > 0 else (-4,))]
                      + [(f,) for f in fresh] + list(G)))


def main():
    assigns = list(itertools.product((1, -1), repeat=2))
    scores, trees_ok = {}, True
    for (a, c) in assigns:
        for name, (G, _) in EXTERIORS.items():
            R = completion(a, c, G)
            loc = one_table(R)
            st = one_table_strict(R)
            scores[((a, c), name)] = (1 if loc else 2, 1 if st else 2)
            if loc:
                w = witness(R)
                trees_ok &= bool(w) and check_tree(R, w)[0]
            print((a, c), name, scores[((a, c), name)], flush=True)
    pins = list(itertools.product((1, -1, 0), repeat=2))
    fib = {p: [x for x in assigns if all(q == 0 or x[i] == q for i, q in enumerate(p))] for p in pins}
    res = {}
    for cls in ('dense', 'all'):
        names = [n for n, (_, d) in EXTERIORS.items() if d or cls == 'all']
        for vi, vis in enumerate(('local', 'strict')):
            least = greatest = neither = 0
            unres = []
            for p, q in itertools.combinations(pins, 2):
                ls = any(min(scores[(x, n)][vi] for x in fib[p]) != min(scores[(x, n)][vi] for x in fib[q]) for n in names)
                gs = any(max(scores[(x, n)][vi] for x in fib[p]) != max(scores[(x, n)][vi] for x in fib[q]) for n in names)
                least += ls
                greatest += gs
                if not (ls or gs):
                    neither += 1
                    unres.append([list(p), list(q)])
            res[f'{cls}_{vis}'] = dict(pairs=36, least=least, greatest=greatest, unresolved=neither, first=unres[:4])
            print(cls, vis, res[f'{cls}_{vis}'], flush=True)
    data = dict(scores={f'{"+" if x[0] > 0 else "-"}a{"+" if x[1] > 0 else "-"}c|{n}': list(v)
                        for (x, n), v in scores.items()}, upper_trees_checked=trees_ok, pin_pairs=res)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'patterns.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if trees_ok else 'a check differs', flush=True)
    return 0 if trees_ok else 1


if __name__ == '__main__':
    sys.exit(main())
