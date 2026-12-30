"""N29-11: small contexts for the strict singleton separations (one private variable, L = 1, D = 2).

Types X, U, I, P, BI, IP as in the morning review (x = 1, private y = 2, positive units). Contexts are completed:
positive units on every context variable, plus compatible nonunits (at least one positive literal). By the pinning
lemma a context is determined by its normalized record set, so all contexts on a fixed support form a finite list.

  * x alone: the only context is X; it does not separate U from I or P under either rule;
  * x and one fresh variable 3: all 8 contexts (subsets of (1,3), (1,-3), (-1,3)); strict minima for U, I, P, BI, IP;
    U vs I and U vs P are separated strictly (e.g. Z = (1,3)), I vs P and BI vs IP are never separated strictly;
  * x and fresh 3, 4: all 137 contexts with at most two of the 16 compatible nonunits: again I vs P and BI vs IP are
    never separated strictly.
Minima: N29-09 local decision and the N29-10 strict decision, both exact.

Writes experiments/results/n29-11-small/small.json.  About 10 minutes.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_n29_09_biip import one_table
from experiments.claude_n29_10_counts import TYPES, one_table_strict

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/n29-11-small'
PAIRS = (('U', 'I'), ('U', 'P'), ('I', 'P'), ('BI', 'IP'))


def nonunits(vs):
    out = []
    for w in range(2, len(vs) + 1):
        for S in itertools.combinations(vs, w):
            for sg in itertools.product((1, -1), repeat=w):
                if 1 in sg:
                    out.append(tuple(s * v for s, v in zip(sg, S)))
    return out


def scan(vs, maxk):
    nu = nonunits(vs)
    seps = {f'{a}/{b}': [] for a, b in PAIRS}
    count = 0
    for k in range(0, min(maxk, len(nu)) + 1):
        for G in itertools.combinations(nu, k):
            H = [(v,) for v in vs] + list(G)
            st = {t: 1 if one_table_strict(TYPES[t] + H) else 2 for t in ('U', 'I', 'P', 'BI', 'IP')}
            count += 1
            for a, b in PAIRS:
                if st[a] != st[b]:
                    seps[f'{a}/{b}'].append([list(c) for c in G])
    return dict(variables=vs, nonunits=len(nu), contexts=count, strict_separations={k: len(v) for k, v in seps.items()},
                examples={k: v[0] for k, v in seps.items() if v})


def main():
    xonly = {t: [1 if one_table(TYPES[t] + [(1,)]) else 2, 1 if one_table_strict(TYPES[t] + [(1,)]) else 2]
             for t in ('U', 'I', 'P')}
    print('x only', xonly, flush=True)
    two = scan([1, 3], 3)
    print(json.dumps(two, sort_keys=True), flush=True)
    three = scan([1, 3, 4], 2)
    print(json.dumps(three, sort_keys=True), flush=True)
    ok = xonly['U'] == xonly['I'] == xonly['P']
    ok &= two['contexts'] == 8 and two['strict_separations']['U/I'] > 0 and two['strict_separations']['U/P'] > 0
    ok &= two['strict_separations']['I/P'] == 0 and two['strict_separations']['BI/IP'] == 0
    ok &= three['contexts'] == 137 and three['strict_separations']['I/P'] == 0
    ok &= three['strict_separations']['BI/IP'] == 0
    data = dict(x_only=xonly, one_fresh=two, two_fresh_up_to_two_nonunits=three)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'small.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
