"""AP10: complement audit of AO10's full portfolio on the new families -- AO4 Sudoku (10), AN11 magic squares (4), AO11
Costas (8): no route may fire falsely; decisions are compared with the union's recorded decisions on the same bytes.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ap10_portfolio_new
Written by Opus (Claude Opus 5.5) for todo.md task AP10.
"""
from collections import Counter, defaultdict
import importlib
import json
from multiprocessing import Pool
import os
from pathlib import Path

OUT = Path('experiments/results/ap10-portfolio-new')
FAMS = [('AO4', 'experiments.claude_ao4_sudoku', 'ao4', 'ao4-sudoku'),
        ('AN11', 'experiments.claude_an11_magic', 'an11', 'an11-magic'),
        ('AO11', 'experiments.claude_ao11_costas', 'ao11', 'ao11-costas')]


def main():
    import experiments.claude_ao10_full_portfolio as AO10
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    for fam, mod, tag, res in FAMS:
        for meta, _ in importlib.import_module(mod).instances():
            items.append(dict(family=fam, meta=meta, truth=meta['truth'], mod=mod, tag=tag, res=res))
    with Pool(3) as pool:
        rows = pool.map(AO10.one, items, chunksize=1)
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    union = {}
    for fam, _, _, res in FAMS:
        for r in map(json.loads, open(f'experiments/results/{res}/eval.jsonl')):
            union[r['name']] = ok(r)
    by = defaultdict(Counter)
    for r in rows:
        p = r['portfolio'] is not None
        right = p and ((r['portfolio'][1] == 'SAT') == bool(r['truth']))
        f = by[r['family']]
        f['sources'] += 1
        f['union'] += union.get(r['name'], False)
        f['fired'] += p
        f['wrong'] += p and not right
        f['changed'] += p and right and not union.get(r['name'], False)
    s = dict(load=os.getloadavg(), by_family={k: dict(v) for k, v in by.items()},
             fired_by_route=dict(Counter(r['portfolio'][0] for r in rows if r['portfolio'])),
             shapes=dict(Counter(f"{r['family']}:{r['shape']}" for r in rows)), wrong=sum(v['wrong'] for v in by.values()),
             decline_max=max((r['cpu'] for r in rows if r['portfolio'] is None), default=0))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
