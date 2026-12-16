"""AD1: in AC8's family F1 (rows a_j, x_j, y_j; one binary row clause set R using all three variables in every row;
interface unit (a_0) and (-a_j v a_(j+1))), every automorphism of the chain fixes every a_j, for every r.

Proof (all r). Let sigma be a signed automorphism (a literal permutation mapping the clause multiset onto itself).
  (i) R has only binary clauses, so (a_0) is the only unit clause; sigma maps units to units, hence sigma(a_0) = +a_0.
  (ii) sigma preserves the primal graph G (variables adjacent iff they share a clause). Row clauses stay inside a row
       and the only clauses across rows are (-a_j v a_(j+1)).
  (iii) Induction: suppose sigma fixes a_j (as +a_j), j < r - 1. G - a_j has the component holding rows j + 1 .. r - 1
       (3 (r - 1 - j) >= 3 variables, reached only through a_(j+1)), the components left from row j (x_j, y_j: at most
       2 variables), and for j > 0 the component containing a_0 (fixed by sigma). sigma fixes a_j, so it permutes the
       components of G - a_j preserving size and fixes a_0's; the rows-after-j component is the only other one with >= 3
       variables, so sigma maps it onto itself. a_j's only neighbour in it is a_(j+1), so sigma(a_(j+1)) = +/- a_(j+1);
       the only clause over {a_j, a_(j+1)} is (-a_j v a_(j+1)), which sigma must map to itself, so sigma(a_(j+1)) =
       +a_(j+1).
  Hence sigma fixes every a_j: the induced boundary map is the identity for every r, R (no ambiguous projection in F1).
  Nothing about R beyond "no unit clauses, clauses inside one row" is used.
Check: AC8's exhaustive F1 rows (r = 2, 3), plus every F1 row set at r = 4 and r = 5 (automorphisms enumerated with
AC8's isomorphisms(), capped at 4096 -- for capped sets every enumerated automorphism is checked).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ad1_f1_rigid_boundary
Written by Opus (Claude Opus 5.5) for todo.md task AD1.
"""
from collections import Counter
import json
from multiprocessing import Pool
from pathlib import Path

import experiments.claude_ac8_projected_rename as A

OUT = Path('experiments/results/ad1-f1-rigid-boundary')


def one(args):
    r, mask = args
    R = [A.CLAUSES[i] for i in range(len(A.CLAUSES)) if mask >> i & 1]
    tm = A.template('F1', r, R)
    bv = A.boundary_vars('F1', r)
    auts = A.isomorphisms(tm, tm)
    bad = sum(1 for m in auts if tuple(m[v] for v in bv) != tuple(bv))
    return dict(r=r, mask=mask, aut=len(auts), capped=len(auts) >= A.CAP, moved=bad)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    masks = [m for m in range(1, 1 << len(A.CLAUSES)) if {u for i, c in enumerate(A.CLAUSES) if m >> i & 1 for _, u in c} == set(A.ROLES)]
    rows = []
    with Pool(3) as pool:
        for r in (4, 5):
            rows += pool.map(one, [(r, m) for m in masks], chunksize=50)
    ac8 = [json.loads(l) for l in open('experiments/results/ac8-projected-rename/run.jsonl')]
    s = dict(ac8_f1=dict(Counter((x['r'], x['boundary_maps']) for x in ac8 if x['fam'] == 'F1')),
             new={r: dict(sets=sum(1 for x in rows if x['r'] == r), moved=sum(x['moved'] for x in rows if x['r'] == r),
                          capped=sum(x['capped'] for x in rows if x['r'] == r), max_aut=max(x['aut'] for x in rows if x['r'] == r))
                  for r in (4, 5)})
    s['ac8_f1'] = {f'r{k[0]}/boundary_maps={k[1]}': v for k, v in s['ac8_f1'].items()}
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(x) + '\n' for x in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
