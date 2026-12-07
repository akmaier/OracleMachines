"""B1: small variable interfaces in the 61 non-selector misses.

Inputs: the 57 historical sources left undecided by the union (archive rows
of HISTORICAL_ROWS with union None) and the 4 random 100-variable 3-CNF
controls (scaling_source), all from the raw CNF; archive hash checked.

Graph: the primal graph of the raw CNF (variables adjacent iff they share a
clause). A set S of variables separates the clause-variable incidence graph
(apart from clauses whose variables all lie in S) iff it separates the primal
graph, so separators are computed there.

Per input (CPU charged against the ten-second budget):
  * articulation points;
  * every two-variable separator, found by deleting each pair and counting
    components;
  * classification: trivial (some side is a single variable, i.e. the pair is
    the neighbourhood of a degree-2 variable) or balanced (every side >= 2
    variables);
  * vertex connectivity and minimum degree.
For the first input with a nontrivial separator (if any), the exact boundary
table is computed: for each assignment of the separator variables, Z3 decides
each side's clauses (clauses meeting that side). The table is checked against
Z3 on the whole formula with the same assignment.

Comparator: bridge_portfolio from cnf_block_forest_join (block-forest join over
bridges and two-port cores), run with trial() under the same budget.

Run from the repository root: python3 -m experiments.claude_b1_separators
Written by Opus (Claude Opus 5.5) for todo.md task B1.
"""
from collections import Counter
from hashlib import sha256
from itertools import combinations, product
import json
import time

import networkx as nx

import experiments.cnf_two_center_router as R
from experiments.cnf_block_forest_join import bridge_portfolio
from experiments.measure_cnf_complementary_bounds import HISTORICAL_ROWS
from experiments.measure_cnf_one_bit_bounds import REPORT, oracle, scaling_source, source_hash
from experiments.measure_cnf_one_type_repair import trial

BUDGET = 10.0


def primal(cnf):
    g = nx.Graph()
    for c in cnf:
        vs = sorted({abs(l) for l in c})
        g.add_nodes_from(vs)
        g.add_edges_from(combinations(vs, 2))
    return g


def two_separators(g):
    out = []
    nodes = list(g.nodes)
    for a, b in combinations(nodes, 2):
        h = g.subgraph(v for v in nodes if v not in (a, b))
        comps = list(nx.connected_components(h))
        if len(comps) > 1:
            out.append(((a, b), sorted(len(c) for c in comps)))
    return out


def boundary_table(cnf, sep, comps):
    rows = []
    sep = list(sep)
    for bits in product((False, True), repeat=len(sep)):
        units = [(v if b else -v,) for v, b in zip(sep, bits)]
        sides = []
        for comp in comps:
            part = [c for c in cnf if {abs(l) for l in c} & comp]
            sides.append(oracle(part + units))
        whole = oracle(cnf + units)
        assert whole == all(sides), 'boundary table disagrees with the whole formula'
        rows.append(dict(assignment=[v if b else -v for v, b in zip(sep, bits)], sides=sides, whole=whole))
    return rows


def analyse(raw):
    t0 = time.process_time()
    cnf = R.physical_normalize(raw, Counter())
    g = primal(cnf)
    arts = sorted(nx.articulation_points(g))
    seps = two_separators(g)
    balanced = [(s, sizes) for s, sizes in seps if min(sizes) >= 2]
    trivial = [(s, sizes) for s, sizes in seps if min(sizes) < 2]
    kappa = nx.node_connectivity(g) if nx.is_connected(g) else 0
    seconds = time.process_time() - t0
    return cnf, g, dict(variables=g.number_of_nodes(), edges=g.number_of_edges(),
                        min_degree=min(dict(g.degree).values()), connectivity=kappa,
                        articulation_points=arts, two_separators=len(seps),
                        trivial_two_separators=len(trivial), balanced_two_separators=len(balanced),
                        best_balanced=balanced[0] if balanced else None,
                        recognition_seconds=round(seconds, 3),
                        within_budget=seconds <= BUDGET)


def main():
    data = REPORT.read_bytes()
    base = json.loads(HISTORICAL_ROWS.read_bytes())['historical']
    assert sha256(data).hexdigest() == base['archive_sha256']
    cases = json.loads(data)['cases']
    inputs = [('archive', r['id'], r['sat'], cases[r['id']]['source'])
              for r in base['archive'] if r['union'] is None]
    inputs += [('random', r['id'], r['sat'], scaling_source(100, r['id'])) for r in base['random']]
    assert len(inputs) == 61
    rows, table = [], None
    # archive 978 first, as requested
    inputs.sort(key=lambda x: (x[1] != 978, x[0], x[1]))
    for panel, i, sat, raw in inputs:
        cnf, g, info = analyse(raw)
        comp = trial(raw, sat, bridge_portfolio, cutoff=True)
        row = dict(panel=panel, id=i, sat=sat, sha256=source_hash(cnf), clauses=len(cnf), **info,
                   block_forest=dict(status=comp['status'], answer=comp['answer'],
                                     cpu_seconds=comp['cpu_seconds']))
        rows.append(row)
        if table is None and (info['articulation_points'] or info['balanced_two_separators']):
            sep = info['articulation_points'][:1] or list(info['best_balanced'][0])
            h = g.subgraph(v for v in g.nodes if v not in sep)
            comps = [set(c) for c in nx.connected_components(h)]
            table = dict(panel=panel, id=i, separator=sep, component_sizes=sorted(len(c) for c in comps),
                         rows=boundary_table(cnf, sep, comps))
        print(json.dumps({k: row[k] for k in ('panel', 'id', 'sat', 'variables', 'min_degree', 'connectivity',
                                              'articulation_points', 'trivial_two_separators',
                                              'balanced_two_separators', 'recognition_seconds')}
                         | {'block_forest': row['block_forest']['status']}), flush=True)
    summary = dict(inputs=len(rows),
                   with_articulation_point=sum(bool(r['articulation_points']) for r in rows),
                   with_any_two_separator=sum(r['two_separators'] > 0 for r in rows),
                   with_balanced_two_separator=sum(r['balanced_two_separators'] > 0 for r in rows),
                   connectivity=dict(Counter(r['connectivity'] for r in rows)),
                   min_degree=dict(Counter(r['min_degree'] for r in rows)),
                   max_recognition_seconds=max(r['recognition_seconds'] for r in rows),
                   block_forest=dict(Counter(r['block_forest']['status'] for r in rows)),
                   block_forest_decided=sum(r['block_forest']['answer'] is not None for r in rows))
    print(json.dumps(dict(summary=summary, boundary_table=table, rows=rows), indent=1, default=str))


if __name__ == '__main__':
    main()
