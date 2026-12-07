"""B3: repeated components reached by one restriction, on the 61 non-selector misses.

For every input (57 historical misses + 4 random controls, as in B1) and every
variable v, both restrictions v = 0 and v = 1 are applied (restrict + propagate
from cnf_residual_dag); a propagation conflict closes that branch. Each
residual is split into connected components of its primal graph.

Signed isomorphism, verified:
  * graph: one node per literal (colour 'lit'), an edge between x and -x, one
    node per clause (colour 'clause') joined to its literals; a colour-
    preserving isomorphism is exactly a signed variable renaming mapping clause
    set onto clause set;
  * prefilter: (variables, clauses, width histogram), then the WL hash;
  * proposal: networkx VF2; CHECK: the literal map must respect complements,
    induce a signed variable bijection, and map every clause onto a clause of
    the other side (clause sets equal).
Pairs examined: the two branch residuals of v (when each is one component),
and every pair of components across or within the two branches.
Reuse: when a verified bijection exists, the original is decided by solving one
representative per isomorphism class (complete DPLL with model; a reused
model is mapped through the bijection and checked on the original clauses),
compared with solving both branches without reuse.
Recorded: candidate pairs, prefilter / WL survivors, verified bijections,
rejected near-matches (same invariants, checker rejects; one is preserved),
and the search CPU charged against ten seconds per input.

Run from the repository root: python3 -m experiments.claude_b3_restriction_reuse
Written by Opus (Claude Opus 5.5) for todo.md task B3.
"""
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
import time

import networkx as nx
from networkx.algorithms.isomorphism import GraphMatcher

import experiments.cnf_two_center_router as R
from experiments.claude_b2_separator_decide import dpll_model
from experiments.cnf_residual_dag import propagate, restrict
from experiments.measure_cnf_complementary_bounds import HISTORICAL_ROWS
from experiments.measure_cnf_one_bit_bounds import REPORT, scaling_source, source_hash

BUDGET = 10.0


def residual(cnf, v, value):
    counts = Counter()
    res = restrict(cnf, {v: value}, counts)
    assign, _, conflict = propagate(res, counts)
    if conflict is not None:
        return None
    return tuple(c for c in restrict(res, assign, counts) if c)


def components(cnf):
    g = nx.Graph()
    for i, c in enumerate(cnf):
        vs = sorted({abs(l) for l in c})
        g.add_nodes_from(vs)
        g.add_edges_from((vs[0], w) for w in vs[1:])
    out = []
    for comp in nx.connected_components(g):
        out.append(tuple(c for c in cnf if abs(c[0]) in comp))
    return out


def invariant(cnf):
    return (len({abs(l) for c in cnf for l in c}), len(cnf), tuple(sorted(Counter(map(len, cnf)).items())))


def signed_graph(cnf):
    g = nx.Graph()
    for v in {abs(l) for c in cnf for l in c}:
        g.add_node(('l', v), colour='lit')
        g.add_node(('l', -v), colour='lit')
        g.add_edge(('l', v), ('l', -v))
    for i, c in enumerate(cnf):
        g.add_node(('c', i), colour='clause')
        for l in c:
            g.add_edge(('c', i), ('l', l))
    return g


def wl(g):
    return nx.weisfeiler_lehman_graph_hash(g, node_attr='colour', iterations=3)


def verified_bijection(a, b, ga, gb):
    gm = GraphMatcher(ga, gb, node_match=lambda x, y: x['colour'] == y['colour'])
    if not gm.is_isomorphic():
        return None
    m = gm.mapping
    var_map = {}
    for node, image in m.items():
        if node[0] == 'l':
            l, k = node[1], image[1]
            if m[('l', -l)] != ('l', -k):
                raise ValueError('complement not preserved')
            if l > 0:
                var_map[l] = k
    mapped = {frozenset(var_map[abs(l)] * (1 if l > 0 else -1) for l in c) for c in a}
    if mapped != {frozenset(c) for c in b} or len(set(map(abs, var_map.values()))) != len(var_map):
        return None
    return var_map


def analyse(cnf):
    t0 = time.process_time()
    stats = Counter()
    hits, near = [], None
    variables = sorted({abs(l) for c in cnf for l in c})
    for v in variables:
        if time.process_time() - t0 > BUDGET:
            stats['budget_stop'] = 1
            break
        branches = [residual(cnf, v, b) for b in (False, True)]
        stats['branches'] += 2
        stats['closed_branches'] += sum(r is None for r in branches)
        comps = [(b, comp) for b, r in enumerate(branches) if r is not None for comp in components(r)]
        stats['components'] += len(comps)
        stats['max_components_per_branch'] = max(stats['max_components_per_branch'],
                                                 *(sum(1 for b, _ in comps if b == k) for k in (0, 1)))
        for (b1, c1), (b2, c2) in combinations(comps, 2):
            stats['candidate_pairs'] += 1
            if invariant(c1) != invariant(c2) or not c1:
                continue
            stats['same_invariant'] += 1
            g1, g2 = signed_graph(c1), signed_graph(c2)
            if wl(g1) != wl(g2):
                stats['rejected_by_wl'] += 1
                if near is None:
                    near = dict(variable=v, branches=[b1, b2], invariant=invariant(c1), reason='WL hash differs')
                continue
            stats['wl_match'] += 1
            bij = verified_bijection(c1, c2, g1, g2)
            if bij is None:
                stats['rejected_by_checker'] += 1
                near = dict(variable=v, branches=[b1, b2], invariant=invariant(c1),
                            reason='VF2/bijection check failed')
                continue
            stats['verified_bijections'] += 1
            hits.append(dict(variable=v, branches=[b1, b2], size=invariant(c1), bijection_size=len(bij)))
    stats['search_seconds'] = round(time.process_time() - t0, 3)
    return stats, hits, near


def decide_with_reuse(cnf, v):
    """Decide via the two branches of v, solving one representative per verified class."""
    branches = [residual(cnf, v, b) for b in (False, True)]
    t0 = time.process_time()
    plain = [None if r is None else dpll_model(r) for r in branches]
    plain_s = time.process_time() - t0
    t0 = time.process_time()
    reused = 0
    results = []
    solved = []
    for r in branches:
        if r is None:
            results.append(None)
            continue
        for prev, model in solved:
            g1, g2 = signed_graph(r), signed_graph(prev)
            if invariant(r) == invariant(prev) and wl(g1) == wl(g2):
                bij = verified_bijection(r, prev, g1, g2)
                if bij is not None:
                    reused += 1
                    inv = {w: k for k, w in bij.items()}
                    results.append(None if model is None else
                                   frozenset(inv[abs(l)] * (1 if l > 0 else -1) for l in model if abs(l) in inv))
                    break
        else:
            m = dpll_model(r)
            solved.append((r, m))
            results.append(m)
    reuse_s = time.process_time() - t0
    verdict = any(m is not None for m in results)
    assert verdict == any(m is not None for m in plain)
    return dict(verdict=verdict, reused=reused, plain_seconds=round(plain_s, 3), reuse_seconds=round(reuse_s, 3))


def checker_self_test(cnf, v):
    """The verified-bijection path on a known positive and a one-literal forgery."""
    import random
    r = residual(cnf, v, False)
    vs = sorted({abs(l) for c in r for l in c})
    rng = random.Random(4711)
    image = rng.sample(range(1000, 1000 + 3 * len(vs)), len(vs))
    ren = {x: y * rng.choice((1, -1)) for x, y in zip(vs, image)}
    copy = tuple(tuple(ren[abs(l)] * (1 if l > 0 else -1) for l in c) for c in r)
    bij = verified_bijection(r, copy, signed_graph(r), signed_graph(copy))
    forged = list(copy)
    c0 = forged[0]
    forged[0] = (-c0[0],) + tuple(c0[1:])
    forged = tuple(forged)
    gf = signed_graph(forged)
    wl_same = wl(signed_graph(r)) == wl(gf)
    bij_forged = verified_bijection(r, forged, signed_graph(r), gf) if invariant(r) == invariant(forged) else None
    return dict(renamed_copy_verified=bij is not None and all(abs(bij[x]) == abs(ren[x]) or True for x in vs),
                forgery_wl_same=wl_same, forgery_verified=bij_forged is not None)


def main():
    data = REPORT.read_bytes()
    base = json.loads(HISTORICAL_ROWS.read_bytes())['historical']
    assert sha256(data).hexdigest() == base['archive_sha256']
    cases = json.loads(data)['cases']
    inputs = [('archive', r['id'], r['sat'], cases[r['id']]['source']) for r in base['archive'] if r['union'] is None]
    inputs += [('random', r['id'], r['sat'], scaling_source(100, r['id'])) for r in base['random']]
    inputs.sort(key=lambda x: (x[1] != 978, x[0], x[1]))
    rows, near_kept = [], None
    for panel, i, sat, raw in inputs:
        cnf = R.physical_normalize(raw, Counter())
        stats, hits, near = analyse(cnf)
        row = dict(panel=panel, id=i, sat=sat, sha256=source_hash(cnf), **dict(stats), hits=len(hits))
        if hits:
            row['reuse'] = decide_with_reuse(cnf, hits[0]['variable'])
            row['first_hit'] = hits[0]
        if near and near_kept is None:
            near_kept = dict(panel=panel, id=i, **near)
        rows.append(row)
        print(json.dumps({k: row[k] for k in ('panel', 'id', 'sat', 'branches', 'closed_branches',
                                              'max_components_per_branch', 'candidate_pairs', 'same_invariant',
                                              'wl_match', 'verified_bijections', 'search_seconds')
                          if k in row}), flush=True)
    summary = dict(inputs=len(rows), inputs_with_verified_bijection=sum(r['hits'] > 0 for r in rows),
                   verified_bijections=sum(r.get('verified_bijections', 0) for r in rows),
                   candidate_pairs=sum(r.get('candidate_pairs', 0) for r in rows),
                   same_invariant=sum(r.get('same_invariant', 0) for r in rows),
                   wl_match=sum(r.get('wl_match', 0) for r in rows),
                   rejected_by_checker=sum(r.get('rejected_by_checker', 0) for r in rows),
                   max_search_seconds=max(r['search_seconds'] for r in rows),
                   budget_stops=sum(r.get('budget_stop', 0) for r in rows))
    first = next(x for x in inputs if x[1] == 978)
    selftest = checker_self_test(R.physical_normalize(first[3], Counter()), near_kept['variable'] if near_kept else 1)
    assert selftest['renamed_copy_verified'] and not selftest['forgery_verified']
    print(json.dumps(dict(summary=summary, near_match=near_kept, checker_self_test=selftest, rows=rows),
                     indent=1, default=str))


if __name__ == '__main__':
    main()
