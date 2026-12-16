"""AH12: AF10's open F2ur propagation step -- exhaustive check at r = 6 (AF10 covered r = 2 .. 5).

For every row set R (all 4,050) and r = 6, every signed automorphism of AE9's F2ur template (AC8.isomorphisms, capped
at AC8.CAP) is enumerated; a counterexample is an automorphism moving some boundary variable a_j or x_j. F2u is checked
at r = 6 too (its all-r proof is AF10's; this is a consistency check).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ah12_f2ur_r6
Written by Opus (Claude Opus 5.5) for todo.md task AH12.
"""
import json
from multiprocessing import Pool
from pathlib import Path

import experiments.claude_ac8_projected_rename as A
import experiments.claude_af10_chain_proof_check as AF10

OUT = Path('experiments/results/ah12-f2ur-r6')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    masks = [m for m in range(1, 1 << len(A.CLAUSES)) if {u for i, c in enumerate(A.CLAUSES) if m >> i & 1 for _, u in c} == set(A.ROLES)]
    with Pool(3) as pool:
        rows = pool.map(AF10.one, [(v, 6, m) for v in ('F2ur', 'F2u') for m in masks], chunksize=50)
    s = {v: dict(sets=sum(1 for x in rows if x['variant'] == v), moving_boundary=sum(1 for x in rows if x['variant'] == v and x['moved']),
                 capped=sum(1 for x in rows if x['variant'] == v and x['capped']), max_aut=max(x['aut'] for x in rows if x['variant'] == v),
                 first_counterexample=next((x['mask'] for x in rows if x['variant'] == v and x['moved']), None)) for v in ('F2ur', 'F2u')}
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
