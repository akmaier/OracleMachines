"""A5: encode an arbitrary graph so that minimum repair = minimum vertex cover.

Encoding enc(G) for a graph G = (V, E) without isolated vertices:
  * private bits: b0 (variable 1) and one fresh bit z_e per edge;
  * anchor type A = {+b0}, carried by a REQUIRED width-4 odd-parity table
    (4 ports, so the anchor pair has the highest multiplicity and is recovered
    by the unique-most-frequent complementary-pair rule, re-implemented here
    from the binary clauses alone because the router skips templates when G
    is bipartite);
  * vertex type T_v = {+b0} u {+z_e : e = (v, w), v < w} u {-z_e : e = (u, v), u < v},
    carried by an OPTIONAL width-3 table (3 ports; clause (-s1 v -s2 v -s3) only,
    so all-disabled is allowed).
Every vertex type overlaps supp(A) = {b0} (premise P of A2) and fits A, so all
are retained. Two normalized vertex types disagree exactly on z_e when they
are the endpoints of e: the disagreement graph IS G. By the A2 theorem a
deletion set admits a completion iff it is a vertex cover of G, hence
  minimum type deletions = minimum vertex cover of G   (both inequalities),
and computing an optimal repair is NP-hard for unrestricted inputs.
Input growth: |E| + 1 private bits, |V| + 1 types, 3|V| + 4 ports,
sum_v 3(1 + deg v) + 4 = 3|V| + 6|E| + 4 binary clauses, |V| + 8 table rows.

What it implies for SAT decisions: nothing hard. enc(G) is SAT (enable one
anchor port, everything else off) and every vertex cover, e.g. any
inclusion-minimal one found by greedy, gives a satisfiable strong kernel
because vertex tables are optional. Optimal repair is NP-hard while the
decision is trivial on this family; conversely A1/A4 showed decisions can
require NON-minimum covers. Repair optimality and SAT decision are separate.

Checks (from the CNF, no generator labels):
  * all labelled graphs on 4 vertices without isolated vertices, canonical and
    signed 612383; all on 5 vertices, canonical:
      - anchor recovered from the binary clauses equals {+b0} (through the renaming);
      - recovered disagreement graph equals G (vertex types matched by their
        edge-bit sets);
      - minimum deletion by exhaustive search over subsets of vertex types
        (parity completion per subset) equals brute-force minimum vertex cover;
        every completion-admitting set is a cover and every cover admits one;
  * the router's route decides enc(G) SAT (model lifted) on a sample (K4, C5,
    the Petersen graph), and greedy's set-aside count is recorded against the
    minimum cover.

Run from the repository root: python3 -m experiments.claude_a5_vertex_cover_encoding
Written by Opus (Claude Opus 5.5) for todo.md task A5.
"""
from collections import Counter
from itertools import combinations
import json

import networkx as nx

import experiments.cnf_two_center_router as R
import experiments.claude_cycle_repair as C
import experiments.claude_repair_compose as X
from experiments.cnf_affine_boundary_panel import parity
from experiments.measure_cnf_one_bit_bounds import oracle, presentation
from experiments.measure_cnf_one_type_repair import trial

SIGNED = 612383


def enc(nodes, edges):
    zbit = {e: 2 + i for i, e in enumerate(edges)}
    types = {v: [1] for v in nodes}
    for (u, v), z in zbit.items():
        a, b = min(u, v), max(u, v)
        types[a].append(z)
        types[b].append(-z)
    raw, nxt = [], 1000
    sel = list(range(nxt, nxt + 4))
    nxt += 4
    raw += [tuple(c) for c in parity(sel, 1)]
    raw += [(-s, 1) for s in sel]
    for v in nodes:
        sel = list(range(nxt, nxt + 3))
        nxt += 3
        raw.append(tuple(-s for s in sel))
        raw += [(-s, t) for s in sel for t in types[v]]
    return raw, types, zbit


def recover_types(cnf):
    """Types and anchor from binary clauses alone (same unique-max complementary-pair rule as the router)."""
    long_vars = {abs(l) for c in cnf if len(c) > 2 for l in c}
    demand = {}
    for c in cnf:
        if len(c) == 2:
            a, t = c if abs(c[0]) in long_vars else c[::-1]
            demand.setdefault(-a, set()).add(t)
    ids = sorted({abs(t) for d in demand.values() for t in d})
    index = {v: j for j, v in enumerate(ids)}
    classes = {}
    for s, d in demand.items():
        pos = sum(1 << index[t] for t in d if t > 0)
        neg = sum(1 << index[-t] for t in d if t < 0)
        classes.setdefault((pos, neg), []).append(s)
    scores = Counter()
    for (pos, neg), members in classes.items():
        scores[(pos | neg, min(pos, neg))] += len(members)
    ranked = scores.most_common()
    assert len(ranked) == 1 or ranked[0][1] > ranked[1][1], 'anchor tie'
    support, low = ranked[0][0]
    anchor = next(k for k in classes if (k[0] | k[1]) == support and min(k) == low)
    return classes, anchor, len(ids), ids


def min_vertex_cover(nodes, edges):
    for k in range(len(nodes) + 1):
        for s in combinations(nodes, k):
            if all(u in s or v in s for u, v in edges):
                return k
    return None


def check_graph(nodes, edges, shuffle):
    raw, types, zbit = enc(nodes, edges)
    source, mapping = presentation(raw, shuffle)
    cnf = R.physical_normalize(source, Counter())
    classes, anchor, size, ids = recover_types(cnf)
    lit = lambda p, n: frozenset([ids[j] for j in range(size) if p >> j & 1] +
                                 [-ids[j] for j in range(size) if n >> j & 1])
    m = (lambda l: l) if shuffle is None else (lambda l: mapping[abs(l)] * (1 if l > 0 else -1))
    anchor_ok = lit(*anchor) == frozenset({m(1)})
    # Vertex types as recovered, keyed back to vertices by their edge-bit sets.
    want = {frozenset(m(l) for l in t): v for v, t in types.items()}
    key_of = {}
    for key in classes:
        t = lit(*key)
        if t in want:
            key_of[want[t]] = key
    types_ok = set(key_of) == set(nodes)
    # Disagreement graph on recovered vertex types (normalized: all positive on b0).
    rec_edges = set()
    for u, v in combinations(nodes, 2):
        tu, tv = lit(*key_of[u]), lit(*key_of[v])
        if any(-l in tv for l in tu):
            rec_edges.add(frozenset((u, v)))
    graph_ok = rec_edges == {frozenset(e) for e in edges}
    # Exhaustive minimum deletion via the parity completion.
    admits = {}
    for k in range(len(nodes) + 1):
        for s in combinations(nodes, k):
            skip = {key_of[v] for v in s}
            values, _ = C._solve(X._edges_skip(classes, anchor, size, skip), size, Counter())
            admits[s] = values is not None
    covers = {s for s in admits if all(u in s or v in s for u, v in edges)}
    both = all(admits[s] == (s in covers) for s in admits)
    min_del = min(len(s) for s in admits if admits[s])
    mvc = min_vertex_cover(nodes, edges)
    return dict(anchor_ok=anchor_ok, types_ok=types_ok, graph_ok=graph_ok, both_inequalities=both,
                min_deletion=min_del, min_vertex_cover=mvc, equal=min_del == mvc,
                bits=size, clauses=len(cnf))


def all_graphs(n):
    nodes = list(range(1, n + 1))
    pairs = list(combinations(nodes, 2))
    for mask in range(1, 1 << len(pairs)):
        edges = [p for i, p in enumerate(pairs) if mask >> i & 1]
        if {v for e in edges for v in e} == set(nodes):
            yield nodes, edges


def main():
    report = {}
    for n, shuffles in ((4, (None, SIGNED)), (5, (None,))):
        for shuffle in shuffles:
            stats = Counter()
            dist = Counter()
            for nodes, edges in all_graphs(n):
                r = check_graph(nodes, edges, shuffle)
                assert r['anchor_ok'] and r['types_ok'] and r['graph_ok'] and r['both_inequalities'] and r['equal']
                stats['graphs'] += 1
                dist[r['min_vertex_cover']] += 1
            report[f'n{n}_{shuffle}'] = dict(graphs=stats['graphs'], all_checks_pass=True,
                                             min_vertex_cover_distribution=dict(sorted(dist.items())))
            print(json.dumps({f'n{n}_{shuffle}': report[f'n{n}_{shuffle}']}), flush=True)
    samples = {'K4': nx.complete_graph(range(1, 5)), 'C5': nx.cycle_graph(range(1, 6)),
               'Petersen': nx.relabel_nodes(nx.petersen_graph(), {i: i + 1 for i in range(10)})}
    route = {}
    for name, g in samples.items():
        nodes, edges = sorted(g.nodes), sorted(tuple(sorted(e)) for e in g.edges)
        raw, _, _ = enc(nodes, edges)
        for shuffle in (None, SIGNED):
            source, _ = presentation(raw, shuffle)
            res = trial(source, True, X.iterated_route, cutoff=True)
            cnf = R.physical_normalize(source, Counter())
            with X.patched():
                cert = R.discover(cnf, Counter(), completion=True)
            steps = sum(len(rep) for rep in cert['repairs'] if isinstance(rep, list)) if cert else None
            route[f'{name}_{shuffle}'] = dict(vertices=len(nodes), edges=len(edges), clauses=len(raw),
                                              source_sat=oracle(cnf), decided=res['answer'],
                                              cpu_seconds=res['cpu_seconds'], greedy_set_asides=steps,
                                              min_vertex_cover=min_vertex_cover(nodes, edges))
            print(json.dumps({f'{name}_{shuffle}': route[f'{name}_{shuffle}']}), flush=True)
    print(json.dumps(dict(exhaustive=report, route=route), indent=1))


if __name__ == '__main__':
    main()
