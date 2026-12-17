"""AQ5: complement audit of AP3's magic-square route on all panel sources of today -- AM9's 196 + AM4 (5), AM10 (5), AN4
(14), AO4 (10), AO11 (8), AP4 (12), AN11 (4): it must fire only on AN11's SAT members (orders 3, 4, 5), with 0 wrong and
declines under 0.1 s.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aq5_magic_audit
Written by Opus (Claude Opus 5.5) for todo.md task AQ5.
"""
from collections import Counter
import importlib
import json
from multiprocessing import Pool
import os
from pathlib import Path

OUT = Path('experiments/results/aq5-magic-audit')
EXTRA = [('AO4', 'experiments.claude_ao4_sudoku', 'ao4', 'ao4-sudoku'),
         ('AO11', 'experiments.claude_ao11_costas', 'ao11', 'ao11-costas'),
         ('AP4', 'experiments.claude_ap4_nonogram', 'ap4', 'ap4-nonogram'),
         ('AN11', 'experiments.claude_an11_magic', 'an11', 'an11-magic')]


def one(item):
    import experiments.claude_am9_route_matrix as AM9
    import experiments.claude_an8_portfolio as AN8
    import experiments.claude_ap3_magic_route as AP3
    cnf, name, truth = AM9.load(item)
    res, cpu = AN8.slice_(lambda c: AP3.route(c), cnf)
    fired = res in ('SAT', 'UNSAT')
    return dict(family=item['family'], name=name, truth=truth, result=res, cpu=cpu, fired=fired, wrong=fired and (res == 'SAT') != bool(truth))


def main():
    import experiments.claude_an8_portfolio as AN8
    OUT.mkdir(parents=True, exist_ok=True)
    items = AN8.items()
    for fam, mod, tag, res in EXTRA:
        for meta, _ in importlib.import_module(mod).instances():
            items.append(dict(family=fam, meta=meta, truth=meta['truth'], mod=mod, tag=tag, res=res))
    with Pool(3) as pool:
        rows = pool.map(one, items, chunksize=2)
    s = dict(load=os.getloadavg(), sources=len(rows), fired=dict(Counter(r['family'] for r in rows if r['fired'])),
             wrong=sum(r['wrong'] for r in rows), decline_max=max(r['cpu'] for r in rows if not r['fired']),
             decline_over_0_1s=sum(r['cpu'] > 0.1 for r in rows if not r['fired']),
             an11=[(r['name'], r['truth'], r['result'], r['cpu']) for r in rows if r['family'] == 'AN11'])
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
