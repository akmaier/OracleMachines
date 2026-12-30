"""P30-05: a cutoff theorem for the isolated-unit fragment, and a checked counterexample to extending it.

Setting: L = 1, D = 2, local exposure; boundary x = 1, private 2, 3, positive units (1), (2), (3); the five dawn
vertices 3.1, 3.2, 3.3, 13.0, 13.1 of the evening census (squares.py, unchanged). Minima by the exact N29-09 decision.

  * isolated-unit columns U_q (q fresh units 4, 5, ...), q = 0 .. 3: all five vertices agree at every q (two for
    q <= 1, one for q >= 2). Since adding an isolated unit preserves one (join it at empty exposure), they agree on
    every isolated-unit context;
  * the dawn context R = {(1,4,5), (-1,4,5)} with units (4), (5) separates them (2, 1, 2, 1, 2).
So agreement on the whole isolated-unit fragment does not imply agreement on all contexts.

Writes experiments/results/p30-05-cutoff/cutoff.json.  About 2.5 minutes.
"""
import json
import sys
from importlib import import_module
from pathlib import Path

from experiments.claude_n29_09_biip import one_table

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/p30-05-cutoff'
squares = import_module('experiments.results.cnf-opus-dec29-evening-review.squares')
U = [(1,), (2,), (3,)]
NAMES = ((3, 1), (3, 2), (3, 3), (13, 0), (13, 1))
R = [(1, 4, 5), (-1, 4, 5)]


def main():
    sq = squares.squares()
    verts = [sorted(sq[s][i])[0] for s, i in NAMES]
    cols = {}
    for q in range(4):
        H = [(4 + j,) for j in range(q)]
        cols[f'U_{q}'] = [1 if one_table(U + list(v) + H) else 2 for v in verts]
        print(f'U_{q}', cols[f'U_{q}'], flush=True)
    cols['R'] = [1 if one_table(U + list(v) + [(4,), (5,)] + R) else 2 for v in verts]
    print('R', cols['R'], flush=True)
    ok = all(cols[f'U_{q}'] == [2] * 5 for q in (0, 1)) and all(cols[f'U_{q}'] == [1] * 5 for q in (2, 3))
    ok &= cols['R'] == [2, 1, 2, 1, 2]
    data = dict(vertices={f'{s}.{i}': [list(c) for c in v] for (s, i), v in zip(NAMES, verts)}, columns=cols,
                unit_fragment_agrees=all(len(set(cols[f'U_{q}'])) == 1 for q in range(4)),
                R_separates=len(set(cols['R'])) > 1)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'cutoff.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
