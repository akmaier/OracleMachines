"""R5: can shuffled components actually reuse a separator message? Signed bijections fixing the boundary.

In B2/B4 reuse required the ORDER-PRESERVING map of sorted private variables;
a signed shuffle destroys it (0/24 under shuffle in B2). Here a reuse map is
DISCOVERED as a signed bijection that fixes every separator literal:
  * graph per component: literal nodes (x, -x joined), clause nodes joined to
    their literals; private literals coloured 'lit', clause nodes 'clause',
    and each separator literal its OWN colour ('sep', l), so any colour-
    preserving isomorphism fixes the boundary pointwise and with sign;
  * proposal by VF2 (networkx), after an invariant + WL prefilter;
  * CHECK on every clause: complements preserved, a signed variable bijection,
    the image of the clause set equals the other clause set, separator fixed.
If sigma maps component j onto component i fixing S, then for every boundary
assignment b, (C_i & b) = sigma(C_j & b): the message (SAT/UNSAT) is reused
and a model is transported through sigma, then checked on C_i & b.

Comparison mode 'boundary_free': separator literals share one colour per
variable class ('sep') so sigma may flip a boundary sign. Reusing such a map
is UNSOUND; it is run only to show that the wrong-sign control produces false
matches.

Held-out panel (fresh seeds 400-407, never used before; fresh signed shuffles
6_000_000 + k): for n in {48, 80}, sep in {1, 2}:
  * repeated:   control(seed, n, sep, repeat=True)  (B2 generator);
  * perturbed:  repeated, with one private literal of the copy negated;
  * wrong_sign: repeated, with every separator literal of the copy negated.
Recorded per input: accepted maps, reuse hits, false matches (a reused
message differing from the directly computed one), DPLL calls saved, and the
CPU of discovery + reused solving against recomputing every message.

Run from the repository root: python3 -m experiments.claude_r5_signed_reuse
Written by Opus (Claude Opus 5.5) for todo.md task R5.
"""
from collections import Counter
from itertools import product
import json
import time

import networkx as nx
from networkx.algorithms.isomorphism import GraphMatcher

import experiments.cnf_two_center_router as R
from experiments.claude_b1_separators import primal
from experiments.claude_b2_separator_decide import control, dpll_model
from experiments.claude_b3_restriction_reuse import invariant
from experiments.claude_r1_separator_clauses import find_separator
from experiments.measure_cnf_one_bit_bounds import oracle, presentation, source_hash


def graph(clauses, S, mode):
    g = nx.Graph()
    for v in {abs(l) for c in clauses for l in c}:
        for l in (v, -v):
            if v in S:
                colour = ('sep', l) if mode == 'fixed' else 'sep'
            else:
                colour = 'lit'
            g.add_node(('l', l), colour=colour)
        g.add_edge(('l', v), ('l', -v))
    for i, c in enumerate(clauses):
        g.add_node(('c', i), colour='clause')
        for l in c:
            g.add_edge(('c', i), ('l', l))
    return g


def find_map(a, b, S, mode, counts):
    """Signed map sigma with sigma(a) == b (clause sets), checked; None if none."""
    if invariant(a) != invariant(b):
        return None
    ga, gb = graph(a, S, mode), graph(b, S, mode)
    counts['wl_hashes'] += 2
    if nx.weisfeiler_lehman_graph_hash(ga, node_attr='colour', iterations=3) != \
            nx.weisfeiler_lehman_graph_hash(gb, node_attr='colour', iterations=3):
        return None
    counts['vf2_calls'] += 1
    gm = GraphMatcher(ga, gb, node_match=lambda x, y: x['colour'] == y['colour'])
    if not gm.is_isomorphic():
        return None
    m = gm.mapping
    sigma = {}
    for node, image in m.items():
        if node[0] != 'l':
            continue
        l, k = node[1], image[1]
        if m[('l', -l)] != ('l', -k):
            return None
        if l > 0:
            sigma[l] = k
    if len({abs(k) for k in sigma.values()}) != len(sigma):
        return None
    if mode == 'fixed' and any(sigma[s] != s for s in S if s in sigma):
        return None
    image = {frozenset(sigma[abs(l)] * (1 if l > 0 else -1) for l in c) for c in a}
    counts['clause_checks'] += len(a)
    if image != {frozenset(c) for c in b}:
        counts['rejected_by_check'] += 1
        return None
    return sigma


def decompose(cnf):
    g = primal(cnf)
    sep = find_separator(g)
    if sep is None:
        return None, None
    S = set(sep)
    comps = [sorted(c) for c in nx.connected_components(g.subgraph(v for v in g.nodes if v not in S))]
    return sep, [[c for c in cnf if {abs(l) for l in c} & set(comp)] for comp in comps]


def messages(sep, comp_clauses, mode, counts):
    """Message table with reuse through discovered maps. Returns (table, reused set)."""
    S = set(sep)
    reps, link = [], {}
    for i, cl in enumerate(comp_clauses):
        for j in reps:
            sigma = find_map(comp_clauses[j], cl, S, mode, counts)
            if sigma is not None:
                link[i] = (j, sigma)
                counts['accepted_maps'] += 1
                break
        else:
            reps.append(i)
    table = {}
    for bits in product((False, True), repeat=len(sep)):
        units = [(v if b else -v,) for v, b in zip(sep, bits)]
        for i, cl in enumerate(comp_clauses):
            if i in link:
                j, sigma = link[i]
                if (j, bits) not in table:
                    table[(j, bits)] = dpll_model(comp_clauses[j] + units)
                    counts['dpll_calls'] += 1
                src = table[(j, bits)]
                counts['reuse_hits'] += 1
                if src is None:
                    table[(i, bits)] = None
                else:
                    img = frozenset(sigma[abs(l)] * (1 if l > 0 else -1) if abs(l) in sigma else l for l in src)
                    table[(i, bits)] = img
            elif (i, bits) not in table:
                table[(i, bits)] = dpll_model(cl + units)
                counts['dpll_calls'] += 1
    return table, set(link)


def direct(sep, comp_clauses, counts):
    table = {}
    for bits in product((False, True), repeat=len(sep)):
        units = [(v if b else -v,) for v, b in zip(sep, bits)]
        for i, cl in enumerate(comp_clauses):
            table[(i, bits)] = dpll_model(cl + units)
            counts['dpll_calls'] += 1
    return table


def holds(clauses, lits):
    val = {abs(l): l > 0 for l in lits}
    return all(any(val.get(abs(l)) == (l > 0) for l in c) for c in clauses)


def variant(base, n, sep, kind, seed):
    side = (n - sep) // 2
    if kind == 'repeated':
        return base
    copy_start = len(base) // 2                     # control(): a + b with |a| == |b|
    out = list(base[:copy_start])
    tail = [list(c) for c in base[copy_start:]]
    if kind == 'perturbed':
        k = seed % len(tail)
        idx = next(t for t, l in enumerate(tail[k]) if abs(l) > sep)
        tail[k][idx] = -tail[k][idx]
    elif kind == 'wrong_sign':
        tail = [[-l if abs(l) <= sep else l for l in c] for c in tail]
    return out + [tuple(c) for c in tail]


def main():
    rows = []
    summary = Counter()
    k = 0
    for seed in range(400, 408):
        for n in (48, 80):
            for sep in (1, 2):
                base = control(seed, n, sep, True)
                for kind in ('repeated', 'perturbed', 'wrong_sign'):
                    raw = variant(base, n, sep, kind, seed)
                    source, _ = presentation(raw, 6_000_000 + k)
                    cnf = R.physical_normalize(source, Counter())
                    sepv, comp_clauses = decompose(cnf)
                    row = dict(seed=seed, n=n, sep=sep, kind=kind, shuffle=6_000_000 + k, sha256=source_hash(cnf),
                               separator=sepv, components=None if sepv is None else len(comp_clauses))
                    if sepv is None:
                        rows.append(row)
                        summary[f'{kind}|no_separator'] += 1
                        continue
                    dc = Counter()
                    t0 = time.process_time()
                    truth_table = direct(sepv, comp_clauses, dc)
                    t_direct = time.process_time() - t0
                    for mode in ('fixed', 'boundary_free'):
                        rc = Counter()
                        t0 = time.process_time()
                        table, reused = messages(sepv, comp_clauses, mode, rc)
                        t_reuse = time.process_time() - t0
                        false = 0
                        for (i, bits), m in table.items():
                            if i not in reused:
                                continue
                            units = [(v if b else -v,) for v, b in zip(sepv, bits)]
                            want = truth_table[(i, bits)] is not None
                            got = m is not None
                            if got and not holds(comp_clauses[i] + units, m):
                                got = 'model_fails'
                            false += got != want
                        row[mode] = dict(accepted_maps=rc['accepted_maps'], reuse_hits=rc['reuse_hits'],
                                         false_matches=false, dpll_calls=rc['dpll_calls'],
                                         vf2_calls=rc['vf2_calls'], rejected_by_check=rc['rejected_by_check'],
                                         cpu=round(t_reuse, 4))
                        summary[f'{kind}|{mode}|accepted'] += rc['accepted_maps']
                        summary[f'{kind}|{mode}|false_matches'] += false
                        summary[f'{kind}|{mode}|dpll_saved'] += dc['dpll_calls'] - rc['dpll_calls']
                        summary[f'{kind}|{mode}|cpu'] += t_reuse
                    verdict = any(all(truth_table[(i, bits)] is not None for i in range(len(comp_clauses)))
                                  for bits in product((False, True), repeat=len(sepv)))
                    assert verdict == oracle(cnf)
                    row['truth'] = verdict
                    row['direct'] = dict(dpll_calls=dc['dpll_calls'], cpu=round(t_direct, 4))
                    summary[f'{kind}|inputs'] += 1
                    summary[f'{kind}|direct_cpu'] += t_direct
                    rows.append(row)
                    print(json.dumps(row), flush=True)
                k += 1
    # Checker self-test: an accepted map with one private sign flipped, and one with a boundary sign
    # flipped, must both fail the clause-by-clause check.
    first = next(r for r in rows if r['kind'] == 'repeated')
    source, _ = presentation(control(first['seed'], first['n'], first['sep'], True), first['shuffle'])
    cnf = R.physical_normalize(source, Counter())
    sepv, cc = decompose(cnf)
    sigma = find_map(cc[0], cc[1], set(sepv), 'fixed', Counter())
    image = lambda sg: {frozenset(sg[abs(l)] * (1 if l > 0 else -1) for l in c) for c in cc[0]}
    target = {frozenset(c) for c in cc[1]}
    private = next(v for v in sorted(sigma) if v not in sepv)
    forged_private = {**sigma, private: -sigma[private]}
    forged_boundary = {**sigma, sepv[0]: -sepv[0]}
    selftest = dict(genuine=image(sigma) == target, forged_private_sign=image(forged_private) == target,
                    forged_boundary_sign=image(forged_boundary) == target)
    assert selftest == dict(genuine=True, forged_private_sign=False, forged_boundary_sign=False)
    print(json.dumps(dict(checker_self_test=selftest)), flush=True)
    summary = {key: round(v, 3) if isinstance(v, float) else v for key, v in sorted(summary.items())}
    print(json.dumps(dict(summary=summary, checker_self_test=selftest, rows=rows), indent=1))


if __name__ == '__main__':
    main()
