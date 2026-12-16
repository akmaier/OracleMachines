"""AD10: do AC8's F2 ambiguities disappear when the two boundary chains differ?

AC8's F2: rows a_j, x_j, y_j with one binary row clause set R (all 4,050 sets using a, x, y), boundary {a, x}, both
chains identical: units (a_0), (x_0), clauses (-a_j v a_(j+1)), (-x_j v x_(j+1)); 216 sets had two boundary maps (the
a <-> x swap). Variants of the x chain (the a chain is unchanged):
  F2  (AC8)       (x_0),  (-x_j v x_(j+1))                         identical to the a chain
  F2p polarity    (-x_0), (x_j v -x_(j+1))                         the a chain under x -> -x (a signed renaming)
  F2d direction   (x_(r-1)), (-x_(j+1) v x_j)                      runs from the last row to the first
  F2l length      (x_0),  (-x_j v x_(j+2)) (every second row)      a different interface graph
For every R and r = 2, 3: all signed automorphisms (AC8.isomorphisms), grouped by the induced boundary map on
{a_j, x_j}; a set is ambiguous when there are >= 2 boundary maps. Witnesses are kept.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ad10_asymmetric_interface
Written by Opus (Claude Opus 5.5) for todo.md task AD10.
"""
from collections import Counter
import json
from multiprocessing import Pool
from pathlib import Path

import experiments.claude_ac8_projected_rename as A

OUT = Path('experiments/results/ad10-asymmetric-interface')
VARIANTS = ('F2', 'F2p', 'F2d', 'F2l')


def template(variant, r, R):
    v = A.var
    cl = [tuple(s * v(u, j) for s, u in c) for j in range(r) for c in R]
    cl.append((v('a', 0),))
    cl += [(-v('a', j), v('a', j + 1)) for j in range(r - 1)]
    if variant == 'F2':
        cl.append((v('x', 0),))
        cl += [(-v('x', j), v('x', j + 1)) for j in range(r - 1)]
    elif variant == 'F2p':
        cl.append((-v('x', 0),))
        cl += [(v('x', j), -v('x', j + 1)) for j in range(r - 1)]
    elif variant == 'F2d':
        cl.append((v('x', r - 1),))
        cl += [(-v('x', j + 1), v('x', j)) for j in range(r - 1)]
    else:
        cl.append((v('x', 0),))
        cl += [(-v('x', j), v('x', j + 2)) for j in range(r - 2)]
    return cl


def one(args):
    variant, r, mask = args
    R = [A.CLAUSES[i] for i in range(len(A.CLAUSES)) if mask >> i & 1]
    tm = template(variant, r, R)
    bv = [A.var(b, j) for j in range(r) for b in 'ax']
    auts = A.isomorphisms(tm, tm)
    maps = Counter(tuple(m[v] for v in bv) for m in auts)
    return dict(variant=variant, r=r, mask=mask, aut=len(auts), boundary_maps=len(maps), capped=len(auts) >= A.CAP)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    masks = [m for m in range(1, 1 << len(A.CLAUSES)) if {u for i, c in enumerate(A.CLAUSES) if m >> i & 1 for _, u in c} == set(A.ROLES)]
    with Pool(3) as pool:
        rows = pool.map(one, [(v, r, m) for v in VARIANTS for r in (2, 3) for m in masks], chunksize=100)
    s = {f'{v}:r{r}': dict(sets=sum(1 for x in rows if x['variant'] == v and x['r'] == r),
                           ambiguous=sum(1 for x in rows if x['variant'] == v and x['r'] == r and x['boundary_maps'] > 1),
                           capped=sum(1 for x in rows if x['variant'] == v and x['r'] == r and x['capped']))
         for v in VARIANTS for r in (2, 3)}
    amb = {v: sorted({x['mask'] for x in rows if x['variant'] == v and x['boundary_maps'] > 1}) for v in VARIANTS}
    s['ambiguous_masks_equal_F2'] = {v: amb[v] == amb['F2'] for v in VARIANTS}
    s['witness'] = {v: ([[f'{"-" if sg < 0 else ""}{u}' for sg, u in c] for i, c in enumerate(A.CLAUSES) if amb[v][0] >> i & 1] if amb[v] else None) for v in VARIANTS}
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(x) + '\n' for x in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
