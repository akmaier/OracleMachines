"""AR5: complement audit -- AO10's shape-gated routes plus AO5's tour, AP3's magic and AQ9's Costas routes on AQ4's 12
Skyscraper sources (a Latin-square family none of them targets): every route is run on every source (the shape's routes
as AO10 gates them, then tour, magic, Costas), each in its own 10 s slice (AN8.slice_), recording its result and CPU.
Prediction: no route fires, 0 wrong, every decline under 0.1 s.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ar5_skyscraper_audit
Written by Opus (Claude Opus 5.5) for todo.md task AR5.
"""
import json
import os
from pathlib import Path

OUT = Path('experiments/results/ar5-skyscraper-audit')


def main():
    import experiments.claude_am9_route_matrix as AM9
    import experiments.claude_an8_portfolio as AN8
    import experiments.claude_aq4_skyscrapers as AQ4
    import experiments.claude_ao5_tour_route as AO5
    import experiments.claude_ao9_shape_portfolio as AO9
    import experiments.claude_ak2_linear_chain as AK2
    import experiments.claude_ak6_mycielski_route as AK6
    import experiments.claude_al8_clique_route as AL8
    import experiments.claude_al10_parity_route as AL10
    import experiments.claude_am12_graceful_sat_route as AM12
    import experiments.claude_ap3_magic_route as AP3
    import experiments.claude_aq9_costas_route as AQ9
    OUT.mkdir(parents=True, exist_ok=True)
    table = {'xor': [('linear', lambda c: (lambda r: (r[0]['result'], None))(AK2.arm('linear', c)))],
             'colouring': [('mycielski', lambda c: (AK6.timed(c)['result'], None)), ('clique', lambda c: AL8.route(c)[:2]),
                           ('tabucol', AN8.tabucol_route)],
             'graceful': [('parity', lambda c: (AL10.timed(c)['result'], None)), ('graceful_sat', AM12.route)],
             'other': []}
    rows = []
    for meta, _ in AQ4.instances():
        item = dict(family='AQ4', meta=meta, truth=meta['truth'], mod='experiments.claude_aq4_skyscrapers', tag='aq4', res='aq4-skyscrapers')
        cnf, name, truth = AM9.load(item)
        sh = AO9.shape(cnf)
        routes = []
        for rname, fn in table[sh] + [('tour', AO5.route), ('magic', AP3.route), ('costas', AQ9.route)]:
            res, cpu = AN8.slice_(fn, cnf)
            routes.append(dict(route=rname, result=res, cpu=round(cpu, 4)))
        rows.append(dict(n=meta['n'], k=meta['k'], kind=meta['kind'], truth=truth, name=name, shape=sh, routes=routes))
        print(json.dumps(rows[-1]), flush=True)
    fired = [(r['name'], x['route'], x['result']) for r in rows for x in r['routes'] if x['result'] in ('SAT', 'UNSAT')]
    declines = [x['cpu'] for r in rows for x in r['routes'] if x['result'] not in ('SAT', 'UNSAT')]
    s = dict(load=os.getloadavg(), sources=len(rows), route_runs=sum(len(r['routes']) for r in rows), fired=fired,
             wrong=sum(1 for r in rows for x in r['routes'] if x['result'] in ('SAT', 'UNSAT') and (x['result'] == 'SAT') != r['truth']),
             decline_max=max(declines), declines_over_0_1s=sum(c > 0.1 for c in declines))
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
