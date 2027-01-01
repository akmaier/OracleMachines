"""L01-03: can a missing profile be detected after optimizing? (January 1 morning review, Section 6.)

Prefix family: positive unit x (x = 1) and rows (x v -a_1 v ... v -a_{i-1} v a_i), i = 1..k, with k = 2, 3 private
positions a_i = 1 + i. Every assignment of the a_i is a model; its completion adds the units. A pin pattern fixes
each a_i to +, - or free; its fibre is the set of assignments consistent with it (3^k distinct subcubes). By the
review, one tree gives each assignment a profile no other assignment has, so distinct pin patterns have distinct
profile unions.

  * scores: the exact minimum of every completion under the contexts none, (x v z), (x v z v w), (-x v z v w) with
    positive fresh units (N29-09 local, N29-10 strict);
  * for every pair of pin patterns: least endpoint separated when some context gives different minima over the two
    fibres, greatest endpoint when it gives different maxima; unresolved pairs separate at neither endpoint;
  * upper trees: for every completion and context with value 1 under local exposure, an explicit N29-09 witness
    re-checked node by node (T31-05 `check_tree`); value 2 is the exact decision over all groupings.

Writes experiments/results/l01-03-prefix/prefix.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_n29_09_biip import one_table, witness
from experiments.claude_n29_10_counts import one_table_strict
from experiments.claude_t31_05_layout import check_tree

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/l01-03-prefix'
CONTEXTS = {'none': [], '(x v z)': [(1, 20)], '(x v z v w)': [(1, 20, 21)], '(-x v z v w)': [(-1, 20, 21)]}


def rows(k):
    return [tuple([1] + [-(1 + j) for j in range(1, i)] + [1 + i]) for i in range(1, k + 1)]


def completion(k, bits, G):
    fresh = sorted({abs(l) for c in G for l in c} - {1})
    return sorted(set(rows(k) + [(1,)] + [((1 + i,) if b > 0 else (-(1 + i),)) for i, b in zip(range(1, k + 1), bits)]
                      + [(f,) for f in fresh] + list(G)))


def main():
    data, ok = {}, True
    for k in (2, 3):
        assigns = list(itertools.product((1, -1), repeat=k))
        scores, trees_ok = {}, True
        for bits in assigns:
            for name, G in CONTEXTS.items():
                R = completion(k, bits, G)
                loc = one_table(R)
                st = one_table_strict(R)
                scores[(bits, name, 'local')] = 1 if loc else 2
                scores[(bits, name, 'strict')] = 1 if st else 2
                if loc:
                    w = witness(R)
                    trees_ok &= bool(w) and check_tree(R, w)[0]
        ok &= trees_ok
        pins = list(itertools.product((1, -1, 0), repeat=k))
        fib = {p: [a for a in assigns if all(q == 0 or a[i] == q for i, q in enumerate(p))] for p in pins}
        res = {}
        for vis in ('local', 'strict'):
            least = greatest = both = neither = 0
            unresolved = []
            for p, q in itertools.combinations(pins, 2):
                ls = any(min(scores[(a, n, vis)] for a in fib[p]) != min(scores[(a, n, vis)] for a in fib[q])
                         for n in CONTEXTS)
                gs = any(max(scores[(a, n, vis)] for a in fib[p]) != max(scores[(a, n, vis)] for a in fib[q])
                         for n in CONTEXTS)
                least += ls
                greatest += gs
                both += ls and gs
                if not (ls or gs):
                    neither += 1
                    unresolved.append([list(p), list(q)])
            res[vis] = dict(pairs=len(pins) * (len(pins) - 1) // 2, least_separated=least, greatest_separated=greatest,
                            both=both, unresolved=neither, first_unresolved=unresolved[:5])
            print(k, vis, {kk: v for kk, v in res[vis].items() if kk != 'first_unresolved'}, flush=True)
        data[f'k{k}'] = dict(score_vectors={''.join('+' if b > 0 else '-' for b in a):
                                            {f'{n}|{v}': scores[(a, n, v)] for n in CONTEXTS for v in ('local', 'strict')}
                                            for a in assigns}, upper_trees_checked=trees_ok, comparison=res)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'prefix.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
