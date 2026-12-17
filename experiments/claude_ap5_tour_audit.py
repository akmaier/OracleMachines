"""AP5: complement audit of AO5's knight's-tour route on the other exactly-one-heavy families -- AO4 Sudoku (10), AN4 (14)
and AO11 (8) Costas arrays, AN11 magic squares (4), AK4 queens colourings (8) -- whose clause shapes (exactly-one groups,
pairwise at-most-one) resemble the position-time Hamiltonian-path encoding. The route must decline on all 44.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ap5_tour_audit
Written by Opus (Claude Opus 5.5) for todo.md task AP5.
"""
from collections import Counter
import importlib
import json
from multiprocessing import Pool
import os
from pathlib import Path

OUT = Path('experiments/results/ap5-tour-audit')
FAMS = [('AO4', 'experiments.claude_ao4_sudoku', 'ao4', 'ao4-sudoku'),
        ('AN4', 'experiments.claude_an4_costas', 'an4', 'an4-costas'),
        ('AO11', 'experiments.claude_ao11_costas', 'ao11', 'ao11-costas'),
        ('AN11', 'experiments.claude_an11_magic', 'an11', 'an11-magic'),
        ('AK4', 'experiments.claude_ak4_queens_colouring', 'ak4', 'ak4-queens-colouring')]


def one(item):
    import experiments.claude_am9_route_matrix as AM9
    import experiments.claude_an8_portfolio as AN8
    import experiments.claude_ao5_tour_route as AO5
    cnf, name, truth = AM9.load(item)
    res, cpu = AN8.slice_(lambda c: AO5.route(c), cnf)
    why = AO5.route(cnf)[1] if res == 'declined' else None
    return dict(family=item['family'], name=name, truth=truth, result=res, reason=why, cpu=cpu)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    for fam, mod, tag, res in FAMS:
        M = importlib.import_module(mod)
        for meta, _ in M.instances():
            items.append(dict(family=fam, meta=meta, truth=meta['truth'], mod=mod, tag=tag, res=res))
    with Pool(3) as pool:
        rows = pool.map(one, items, chunksize=1)
    s = dict(load=os.getloadavg(), sources=len(rows), fired=sum(r['result'] in ('SAT', 'UNSAT') for r in rows),
             reasons=dict(Counter(f"{r['family']}: {r['reason']}" for r in rows)), max_cpu=max(r['cpu'] for r in rows))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
