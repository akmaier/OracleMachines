"""P30-10: one added nonunit on the two-table orbits of the two spokes (local exposure, L = 1, D = 2).

The spokes F1 = U + {(1,2), (1,-3)} and F2 = U + {(1,-2), (-1,3)} come from N29-20. The morning review's trees.json
lists the 26 completed-context orbits on x = 1 and fresh 4, 5, 6 (with units (4), (5), (6)) whose exact local minimum
is two on both spokes. For the first two orbits this module adds every compatible nonunit on {1, 4, 5, 6} of width
2 to 4 (positive on x, not already present) and decides both minima exactly with the N29-09 one-table decision over
all binary groupings and every local exposure. A split (different minima) would be a pinned separation.

Expected: no split; orbit 0 gives (1,1) x 8 and (2,2) x 51, orbit 1 gives (1,1) x 14 and (2,2) x 45; both orbits
without the addition give (2,2).

Writes experiments/results/p30-10-transfer/transfer.json.  About 45 minutes.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_n29_09_biip import one_table
from experiments.claude_n29_20_spokes import F1, F2

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'experiments/results/p30-10-transfer'
TREES = ROOT / 'experiments/results/cnf-opus-dec30-morning-review/trees.json'
ORBITS = (0, 1)
EXPECT = {0: {'1,1': 8, '2,2': 51}, 1: {'1,1': 14, '2,2': 45}}
UNITS = [(4,), (5,), (6,)]


def minima(H):
    return [1 if one_table(F + H) else 2 for F in (F1, F2)]


def additions():
    vs = [1, 4, 5, 6]
    return [tuple(s * v for s, v in zip(sg, S)) for w in range(2, 5) for S in itertools.combinations(vs, w)
            for sg in itertools.product((1, -1), repeat=w) if 1 in sg]


def main():
    cells = json.loads(TREES.read_text())[2]
    two = [tuple(map(tuple, d)) for d, m, t0, t1 in cells if t0 is None and t1 is None]
    ok = len(two) == 26
    res = []
    for oi in ORBITS:
        g = two[oi]
        base = minima(UNITS + list(g))
        rows, tally = [], {}
        for c in additions():
            if c in g:
                continue
            r = minima(UNITS + list(g) + [c])
            key = ','.join(map(str, r))
            tally[key] = tally.get(key, 0) + 1
            rows.append([list(c), r])
        splits = [x for x in rows if x[1][0] != x[1][1]]
        ok &= base == [2, 2] and not splits and tally == EXPECT[oi]
        res.append(dict(orbit=oi, nonunits=[list(c) for c in g], base=base, tally=tally, splits=splits, rows=rows))
        print(json.dumps(dict(orbit=oi, base=base, tally=tally, splits=len(splits))), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'transfer.json').write_text(json.dumps(dict(orbits_total=len(two), checked=res), indent=1,
                                                  sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
