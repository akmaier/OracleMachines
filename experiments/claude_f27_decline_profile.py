"""F27: profile the 84 in-budget declines (no route change).

F24 found 84 remaining unknowns that every dispatcher step declines within
the ten-second budget (57 historical, 27 B4 holdout). Here: F23's frozen
dispatcher on exactly those inputs (F24 rows with stop == 'all_declined'),
recording the full work counter (the router's decline counters among them),
plus structure statistics of the normalized CNF: variables, clauses,
clause-width histogram, maximum and mean variable occurrence, fraction of
pure literals, primal-graph minimum degree and articulation points.

Run from the repository root: python3 -m experiments.claude_f27_decline_profile
Written by Opus (Claude Opus 5.5) for todo.md task F27.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import statistics

import networkx as nx

import experiments.claude_f22_union as F22
import experiments.claude_f23_union as F23
import experiments.cnf_two_center_router as R
from experiments.claude_b1_separators import primal
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f27-decline-profile')


def structure(raw):
    cnf = R.physical_normalize(raw, Counter())
    occ, signs = Counter(), defaultdict(set)
    for c in cnf:
        for l in c:
            occ[abs(l)] += 1
            signs[abs(l)].add(l > 0)
    g = primal(cnf)
    return dict(vars=len(occ), clauses=len(cnf), widths=dict(sorted(Counter(len(c) for c in cnf).items())),
                max_occ=max(occ.values(), default=0),
                mean_occ=round(statistics.mean(occ.values()), 2) if occ else 0,
                pure=sum(len(s) == 1 for s in signs.values()),
                min_degree=min((d for _, d in g.degree()), default=0),
                articulation=sum(1 for _ in nx.articulation_points(g)), components=nx.number_connected_components(g))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    f24 = json.loads(Path('experiments/results/claude-f24-unknown-steps/run.json').read_text())['rows']
    want = {(r['panel'], r['name']): r for r in f24 if r['stop'] == 'all_declined'}
    assert len(want) == 84
    rows = []
    for x in F22.inputs():
        p = want.get((x['panel'], x['name']))
        if p is None:
            continue
        res = trial(x['raw'], p['truth'], F23.new_route, cutoff=True)
        row = dict(panel=x['panel'], name=x['name'], truth=p['truth'], status=res['status'],
                   cpu=round(res['cpu_seconds'], 3), work={k: v for k, v in sorted(res['work'].items()) if v},
                   **structure(x['raw']))
        rows.append(row)
        print(json.dumps(row), flush=True)
    summary = {}
    for panel in sorted({r['panel'] for r in rows}) + ['ALL']:
        g = [r for r in rows if panel in ('ALL', r['panel'])]
        keys = Counter(k for r in g for k in r['work'])
        widths = Counter()
        for r in g:
            widths.update({int(k): v for k, v in r['widths'].items()})
        summary[panel] = dict(
            inputs=len(g), sat=sum(r['truth'] for r in g), status=dict(Counter(r['status'] for r in g)),
            work_keys_by_inputs=dict(keys.most_common()),
            vars=dict(min=min(r['vars'] for r in g), median=statistics.median(r['vars'] for r in g),
                      max=max(r['vars'] for r in g)),
            clause_widths=dict(sorted(widths.items())),
            max_occ_median=statistics.median(r['max_occ'] for r in g),
            min_degree=dict(Counter(r['min_degree'] for r in g)),
            with_articulation=sum(r['articulation'] > 0 for r in g),
            with_pure=sum(r['pure'] > 0 for r in g))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
