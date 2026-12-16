"""AE9: AD10's sufficient condition -- does ambiguity vanish when no interface automorphism can exchange or reorder the
two boundary chains, provided every boundary variable lies on a chain?

AC8 / AD10 family F2: rows a_j, x_j, y_j, binary row clause set R (all 4,050 sets using a, x, y), boundary {a_j, x_j},
a chain (a_0), (-a_j v a_(j+1)). x-chain variants here:
  F2u   (x_0), (x_1), (-x_j v x_(j+1))   an extra unit: the x chain has two units, the a chain one -> no automorphism
                                          can map one chain onto the other (units are preserved); r >= 2
  F2ur  (x_(r-1)), (x_(r-2)), (-x_(j+1) v x_j)   reversed direction plus two units (reversal no longer helps either)
  F2sh  (x_0), (-x_j v x_(j+1)) for j < r - 2   a shorter x chain: x_(r-1) lies on no interface clause (control: the
                                          condition's 'every boundary variable on a chain' fails)
For each variant, R and r = 2, 3: every signed automorphism (AC8.isomorphisms), grouped by boundary map; ambiguous =
>= 2 boundary maps. Prediction: F2u and F2ur have 0 ambiguous sets; F2sh has ambiguous sets (x_(r-1) <-> y_(r-1)).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ae9_chain_asymmetry
Written by Opus (Claude Opus 5.5) for todo.md task AE9.
"""
from collections import Counter
import json
from multiprocessing import Pool
from pathlib import Path

import experiments.claude_ac8_projected_rename as A

OUT = Path('experiments/results/ae9-chain-asymmetry')
VARIANTS = ('F2u', 'F2ur', 'F2sh')


def template(variant, r, R):
    v = A.var
    cl = [tuple(s * v(u, j) for s, u in c) for j in range(r) for c in R]
    cl.append((v('a', 0),))
    cl += [(-v('a', j), v('a', j + 1)) for j in range(r - 1)]
    if variant == 'F2u':
        cl += [(v('x', 0),), (v('x', 1),)]
        cl += [(-v('x', j), v('x', j + 1)) for j in range(r - 1)]
    elif variant == 'F2ur':
        cl += [(v('x', r - 1),), (v('x', r - 2),)]
        cl += [(-v('x', j + 1), v('x', j)) for j in range(r - 1)]
    else:
        cl.append((v('x', 0),))
        cl += [(-v('x', j), v('x', j + 1)) for j in range(r - 2)]
    return cl


def one(args):
    variant, r, mask = args
    R = [A.CLAUSES[i] for i in range(len(A.CLAUSES)) if mask >> i & 1]
    tm = template(variant, r, R)
    bv = [A.var(b, j) for j in range(r) for b in 'ax']
    auts = A.isomorphisms(tm, tm)
    return dict(variant=variant, r=r, mask=mask, aut=len(auts), boundary_maps=len({tuple(m[x] for x in bv) for m in auts}),
                capped=len(auts) >= A.CAP)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    masks = [m for m in range(1, 1 << len(A.CLAUSES)) if {u for i, c in enumerate(A.CLAUSES) if m >> i & 1 for _, u in c} == set(A.ROLES)]
    with Pool(3) as pool:
        rows = pool.map(one, [(v, r, m) for v in VARIANTS for r in (2, 3) for m in masks], chunksize=100)
    s = {f'{v}:r{r}': dict(sets=sum(1 for x in rows if x['variant'] == v and x['r'] == r),
                           ambiguous=sum(1 for x in rows if x['variant'] == v and x['r'] == r and x['boundary_maps'] > 1),
                           capped=sum(1 for x in rows if x['variant'] == v and x['r'] == r and x['capped']))
         for v in VARIANTS for r in (2, 3)}
    for v in VARIANTS:
        amb = [x for x in rows if x['variant'] == v and x['boundary_maps'] > 1]
        s[f'witness_{v}'] = ([[f'{"-" if sg < 0 else ""}{u}' for sg, u in c] for i, c in enumerate(A.CLAUSES) if amb[0]['mask'] >> i & 1]
                             if amb else None)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
