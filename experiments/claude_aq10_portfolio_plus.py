"""AQ10: complement audit of the portfolio with AP3's magic route and AQ9's Costas route added (after AO10's shape-gated
routes and AO5's tour route, each in its own 10 s slice), on all panel sources of today: AN8's 220 + AO4 (10), AO11 (8),
AP4 (12), AN11 (4). Prediction: each new route fires only on its own family's SAT members (AN11 orders 3-5; AN4 / AO11
plain members with a construction), decisions over the recorded union grow by exactly those, 0 wrong.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aq10_portfolio_plus
Written by Opus (Claude Opus 5.5) for todo.md task AQ10.
"""
from collections import Counter, defaultdict
import importlib
import json
from multiprocessing import Pool
import os
from pathlib import Path
import time

OUT = Path('experiments/results/aq10-portfolio-plus')
EXTRA = [('AO4', 'experiments.claude_ao4_sudoku', 'ao4', 'ao4-sudoku'),
         ('AO11', 'experiments.claude_ao11_costas', 'ao11', 'ao11-costas'),
         ('AP4', 'experiments.claude_ap4_nonogram', 'ap4', 'ap4-nonogram'),
         ('AN11', 'experiments.claude_an11_magic', 'an11', 'an11-magic')]


def one(item):
    import experiments.claude_am9_route_matrix as AM9
    import experiments.claude_an8_portfolio as AN8
    import experiments.claude_ao10_full_portfolio as AO10
    import experiments.claude_ap3_magic_route as AP3
    import experiments.claude_aq9_costas_route as AQ9
    base = AO10.one(item)
    if base['portfolio'] is not None:
        return dict(base, added_route=None)
    cnf, name, truth = AM9.load(item)
    spent, decision = base['cpu'], None
    for rname, fn in (('magic', AP3.route), ('costas', AQ9.route)):
        res, cpu = AN8.slice_(fn, cnf)
        spent += cpu
        if res in ('SAT', 'UNSAT'):
            decision = (rname, res)
            break
    return dict(base, portfolio=decision, added_route=decision[0] if decision else None, cpu=round(spent, 4))


def main():
    import experiments.claude_am9_route_matrix as AM9
    import experiments.claude_an8_portfolio as AN8
    OUT.mkdir(parents=True, exist_ok=True)
    items = AN8.items()
    for fam, mod, tag, res in EXTRA:
        for meta, _ in importlib.import_module(mod).instances():
            items.append(dict(family=fam, meta=meta, truth=meta['truth'], mod=mod, tag=tag, res=res))
    with Pool(3) as pool:
        rows = pool.map(one, items, chunksize=2)
    union = {}
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    for fam, _, _, res in AM9.BLINDED + [(f, m, t, r) for f, m, t, r in AN8.EXTRA] + EXTRA:
        for r in map(json.loads, open(f'experiments/results/{res}/eval.jsonl')):
            union[r['name']] = ok(r)
    for r in map(json.loads, open('experiments/results/ak11-route-audit/run.jsonl')):
        union[r['file']] = r['union']['decided']
    by = defaultdict(Counter)
    for r in rows:
        u = bool(union.get(r['name'], False)) if r['name'] else False
        p = r['portfolio'] is not None
        right = p and ((r['portfolio'][1] == 'SAT') == bool(r['truth']))
        f = by[r['family']]
        f['sources'] += 1
        f['union'] += u
        f['combined'] += (p and right) or u
        f['wrong'] += p and not right
        f['new_route_fired'] += bool(r.get('added_route'))
    s = dict(load=os.getloadavg(), sources=len(rows), by_family={k: dict(v) for k, v in sorted(by.items())},
             new_routes=dict(Counter(f"{r['family']}:{r['added_route']}" for r in rows if r.get('added_route'))),
             totals={k: sum(v[k] for v in by.values()) for k in ('union', 'combined', 'wrong')})
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
