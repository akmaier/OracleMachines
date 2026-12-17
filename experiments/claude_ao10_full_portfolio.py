"""AO10: the full portfolio -- AO9's shape-gated routes (linear; Mycielski, clique, TabuCol; parity, graceful SAT) plus
AO5's knight's-tour route (tried last on every source; the magic-square route was not built, AO5) -- in front of the
recorded union, on AN8's 220 sources plus AN11's 4 magic squares. Decisions per family versus the union's recorded
decisions; prediction: growth exactly by the new families' misses (AM4 n = 6, 7 by the tour route; nothing for AN11), 0
wrong.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ao10_full_portfolio
Written by Opus (Claude Opus 5.5) for todo.md task AO10.
"""
from collections import Counter, defaultdict
import importlib
import json
from multiprocessing import Pool
import os
from pathlib import Path
import time

OUT = Path('experiments/results/ao10-full-portfolio')


def one(item):
    import experiments.claude_am9_route_matrix as AM9
    import experiments.claude_an8_portfolio as AN8
    import experiments.claude_ao5_tour_route as AO5
    import experiments.claude_ao9_shape_portfolio as AO9
    import experiments.claude_ak2_linear_chain as AK2
    import experiments.claude_ak6_mycielski_route as AK6
    import experiments.claude_al8_clique_route as AL8
    import experiments.claude_al10_parity_route as AL10
    import experiments.claude_am12_graceful_sat_route as AM12
    cnf, name, truth = AM9.load(item)
    t0 = time.process_time()
    sh = AO9.shape(cnf)
    table = {'xor': [('linear', lambda c: (lambda r: (r[0]['result'], None))(AK2.arm('linear', c)))],
             'colouring': [('mycielski', lambda c: (AK6.timed(c)['result'], None)), ('clique', lambda c: AL8.route(c)[:2]),
                           ('tabucol', AN8.tabucol_route)],
             'graceful': [('parity', lambda c: (AL10.timed(c)['result'], None)), ('graceful_sat', AM12.route)],
             'other': []}
    spent, decision = time.process_time() - t0, None
    for rname, fn in table[sh] + [('tour', AO5.route)]:
        res, cpu = AN8.slice_(fn, cnf)
        spent += cpu
        if res in ('SAT', 'UNSAT'):
            decision = (rname, res)
            break
    return dict(family=item['family'], name=name, truth=truth, shape=sh, portfolio=decision, cpu=round(spent, 4))


def main():
    import experiments.claude_an8_portfolio as AN8
    OUT.mkdir(parents=True, exist_ok=True)
    items = AN8.items()
    for meta, _ in importlib.import_module('experiments.claude_an11_magic').instances():
        items.append(dict(family='AN11', meta=meta, truth=meta['truth'], mod='experiments.claude_an11_magic', tag='an11', res='an11-magic'))
    with Pool(3) as pool:
        rows = pool.map(one, items, chunksize=2)
    union = {}
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    import experiments.claude_am9_route_matrix as AM9
    for fam, _, _, res in AM9.BLINDED + [(f, m, t, r) for f, m, t, r in AN8.EXTRA] + [('AN11', None, None, 'an11-magic')]:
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
        f['added'] += (p and right) and not u
    s = dict(load=os.getloadavg(), sources=len(rows), by_family={k: dict(v) for k, v in sorted(by.items())},
             fired_by_route=dict(Counter(r['portfolio'][0] for r in rows if r['portfolio'])),
             totals=dict(union=sum(v['union'] for v in by.values()), combined=sum(v['combined'] for v in by.values()),
                         wrong=sum(v['wrong'] for v in by.values())),
             decline_max=max(r['cpu'] for r in rows if r['portfolio'] is None))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
