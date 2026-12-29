"""N29-12: does the fibre test extend to two private variables? Two tied pairs and their separating attachments.

Setting: L = 1, D = 2, local exposure; boundary x = 1 true, private y = 2, z = 3; types normalized to the all-true
model (units (1), (2), (3)), modulo swapping y and z. The singleton fibres {t} are realized by the originals
N + (2) + (3) (each has the single model with x = 1, y = z = 1), so each response is a single minimum.

  * pairs (from the N29-13 census, two-clause types of the two smallest four-type fibres):
      P1: t = (1,-3), (1,2,3)        versus  t' = (1,-2,3), (1,2)
      P2: t = (1,-3), (1,-2,3)       versus  t' = (1,-2,-3), (1,2)
    the two types of each pair are different families (not equal up to the private swap);
  * the seven morning tests X, Z, A, M, Q, S, R and the noon test K (context variables shifted to 4..6, positive
    units): both members of each pair give the same minimum on all eight;
  * separating attachments: C1 = (1,4,5,-6), (1,5) gives P1 the minima 1 and 2; D = (-1,-4,-5,6), (-1,-4,5,-6),
    (1,-4,-5,-6), (1,-4,5) gives P2 the minima 2 and 1. Decided by the exact one-class-per-arity procedure of N29-09
    (validated against the K28-03 search in N29-09); the b = 1 side comes with an explicit tree.

Writes experiments/results/n29-12-two/two.json.
"""
import json
import sys
from pathlib import Path

from experiments.claude_l28_05_glue import models
from experiments.claude_n29_09_biip import one_table, witness, tree_rows

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/n29-12-two'
U = [(1,), (2,), (3,)]
PAIRS = {'P1': ([(1, -3), (1, 2, 3)], [(1, -2, 3), (1, 2)], 'C1'),
         'P2': ([(1, -3), (1, -2, 3)], [(1, -2, -3), (1, 2)], 'D')}
TESTS = {'X': [], 'Z': [(1, 4)], 'A': [(1, 4, 5)], 'M': [(-1, 4, 5)], 'Q': [(1, 4, 5, 6, 7)],
         'S': [(1, 4, 5, 6), (1, -7)], 'R': [(1, -4, -5, -6), (-1, 7)],
         'K': [(4, 6), (4, 5), (1, -5), (1, -6), (1, 4, 5, 6)]}
SEP = {'C1': [(1, 4, 5, -6), (1, 5)], 'D': [(-1, -4, -5, 6), (-1, -4, 5, -6), (1, -4, -5, -6), (1, -4, 5)]}


def swap(c):
    m = {1: 1, 2: 3, 3: 2}
    return tuple(sorted(((1 if l > 0 else -1) * m[abs(l)] for l in c), key=abs))


def glued(t, G):
    vs = sorted({abs(l) for c in G for l in c} - {1})
    return U + list(t) + [(v,) for v in vs] + G


def b(t, G):
    return 1 if one_table(glued(t, G)) else 2


def main():
    out, ok = {}, True
    for name, (t, s, sep) in PAIRS.items():
        distinct = sorted(t) != sorted(s) and sorted(map(swap, t)) != sorted(s)
        single = [len(list(models(list(x) + [(2,), (3,), (1,)]))) for x in (t, s)]
        tests = {k: [b(t, G), b(s, G)] for k, G in TESTS.items()}
        tied = all(v[0] == v[1] for v in tests.values())
        sv = [b(t, SEP[sep]), b(s, SEP[sep])]
        side = t if sv[0] == 1 else s
        tree = tree_rows(witness(glued(side, SEP[sep])), [])
        row = dict(types=[list(map(list, t)), list(map(list, s))], distinct_families=distinct, models_of_originals=single,
                   tests=tests, tied_on_eight=tied, separator=sep, separator_records=SEP[sep], separator_minima=sv,
                   tree_for_minimum_one=tree)
        ok &= distinct and single == [1, 1] and tied and sorted(sv) == [1, 2]
        out[name] = row
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != 'tree_for_minimum_one'} for k, v in out.items()}), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'two.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
