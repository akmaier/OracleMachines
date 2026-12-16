"""AF10: exhaustive check of AE9's variants F2u and F2ur at r = 4 and 5 (AE9 covered r = 2, 3), supporting the all-r
argument in research/opus-results/2026-12-16-AF10-chain-proof.md: for every row set R (all 4,050) every signed
automorphism (AC8.isomorphisms, capped at AC8.CAP) fixes every boundary variable a_j, x_j with sign +.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_af10_chain_proof_check
Written by Opus (Claude Opus 5.5) for todo.md task AF10.
"""
import json
from multiprocessing import Pool
from pathlib import Path

import experiments.claude_ac8_projected_rename as A
import experiments.claude_ae9_chain_asymmetry as AE9

OUT = Path('experiments/results/af10-chain-proof')


def one(args):
    variant, r, mask = args
    R = [A.CLAUSES[i] for i in range(len(A.CLAUSES)) if mask >> i & 1]
    tm = AE9.template(variant, r, R)
    bv = [A.var(b, j) for j in range(r) for b in 'ax']
    auts = A.isomorphisms(tm, tm)
    moved = sum(1 for m in auts if any(m[x] != x for x in bv))
    return dict(variant=variant, r=r, mask=mask, aut=len(auts), moved=moved, capped=len(auts) >= A.CAP)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    masks = [m for m in range(1, 1 << len(A.CLAUSES)) if {u for i, c in enumerate(A.CLAUSES) if m >> i & 1 for _, u in c} == set(A.ROLES)]
    with Pool(3) as pool:
        rows = pool.map(one, [(v, r, m) for v in ('F2u', 'F2ur') for r in (4, 5) for m in masks], chunksize=50)
    s = {f'{v}:r{r}': dict(sets=sum(1 for x in rows if x['variant'] == v and x['r'] == r),
                           moving_boundary=sum(1 for x in rows if x['variant'] == v and x['r'] == r and x['moved']),
                           capped=sum(1 for x in rows if x['variant'] == v and x['r'] == r and x['capped']),
                           max_aut=max(x['aut'] for x in rows if x['variant'] == v and x['r'] == r)) for v in ('F2u', 'F2ur') for r in (4, 5)}
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
