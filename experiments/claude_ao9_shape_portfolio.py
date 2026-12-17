"""AO9: AN8's portfolio behind a cheap clause-shape test -- same decisions, every decline under 0.1 s?
Shape test (width histogram and unit count only):
  xor        unit clauses present and every non-unit clause of width 2 or 3, except one block of equal-width clauses (the
             end clauses)                                          -> linear
  colouring  no units; every clause binary except one width class (the at-least-one clauses; none when k = 2)
                                                                   -> Mycielski, clique, TabuCol
  graceful   no units; widths W = n + 1 (n clauses) and n (2n clauses), plus binary and ternary clauses
                                                                   -> parity, graceful SAT
  other                                                            -> no route
Routes and their order as AN8; the first checked decision wins; on decline the recorded union decision is used.
Sources: AN8's 220. Reported: decisions equal to AN8's per source, decline CPU distribution (shape test included).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ao9_shape_portfolio
Written by Opus (Claude Opus 5.5) for todo.md task AO9.
"""
from collections import Counter
import json
from multiprocessing import Pool
import os
from pathlib import Path
import time

OUT = Path('experiments/results/ao9-shape-portfolio')


def shape(cnf):
    w = Counter(len(c) for c in cnf)
    units = w.get(1, 0)
    other = {k: v for k, v in w.items() if k not in (1, 2, 3)}
    if units and len(other) <= 1:
        return 'xor'
    if not units and set(w) <= {2} | set(other) and len(other) <= 1 and 3 not in w:
        return 'colouring'
    if not units and len(other) == 2:
        W = max(other)
        n = other[W]
        if W == n + 1 and other.get(n, 0) == 2 * n:
            return 'graceful'
    if not units and set(w) == {2}:
        return 'colouring'
    return 'other'


def one(item):
    import experiments.claude_am9_route_matrix as AM9
    import experiments.claude_an8_portfolio as AN8
    import experiments.claude_ak2_linear_chain as AK2
    import experiments.claude_ak6_mycielski_route as AK6
    import experiments.claude_al8_clique_route as AL8
    import experiments.claude_al10_parity_route as AL10
    import experiments.claude_am12_graceful_sat_route as AM12
    cnf, name, truth = AM9.load(item)
    t0 = time.process_time()
    sh = shape(cnf)
    t_shape = time.process_time() - t0
    table = {'xor': [('linear', lambda c: (lambda r: (r[0]['result'], None))(AK2.arm('linear', c)))],
             'colouring': [('mycielski', lambda c: (AK6.timed(c)['result'], None)), ('clique', lambda c: AL8.route(c)[:2]),
                           ('tabucol', AN8.tabucol_route)],
             'graceful': [('parity', lambda c: (AL10.timed(c)['result'], None)), ('graceful_sat', AM12.route)],
             'other': []}
    spent, decision = t_shape, None
    for rname, fn in table[sh]:
        res, cpu = AN8.slice_(fn, cnf)
        spent += cpu
        if res in ('SAT', 'UNSAT'):
            decision = (rname, res)
            break
    return dict(family=item['family'], name=name, truth=truth, shape=sh, portfolio=decision, cpu=round(spent, 4))


def main():
    import experiments.claude_an8_portfolio as AN8
    OUT.mkdir(parents=True, exist_ok=True)
    with Pool(3) as pool:
        rows = pool.map(one, AN8.items(), chunksize=2)
    an8 = {(r['family'], r['name']): r for r in map(json.loads, open('experiments/results/an8-portfolio/run.jsonl'))}
    same = sum((an8[(r['family'], r['name'])]['portfolio'] or [None])[-1:] == (list(r['portfolio']) if r['portfolio'] else [None])[-1:] for r in rows)
    declines = [r['cpu'] for r in rows if r['portfolio'] is None]
    s = dict(load=os.getloadavg(), sources=len(rows), shapes=dict(Counter(f"{r['family']}:{r['shape']}" for r in rows)),
             decision_equal_to_an8=same, decisions=sum(r['portfolio'] is not None for r in rows),
             an8_decisions=sum(an8[(r['family'], r['name'])]['portfolio'] is not None for r in rows),
             declines=len(declines), decline_max=max(declines), decline_over_0_1s=sum(d > 0.1 for d in declines),
             an8_decline_max=max(r['portfolio_cpu'] for r in an8.values() if r['portfolio'] is None))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
