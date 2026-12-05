"""Pairwise clause-overlap counting rule versus the seven root recognizers.

Rule. Normalize the CNF and join two clauses when one assignment falsifies
both, i.e. neither contains the complement of a literal of the other. Clashing
is a pairwise property, so a set of clauses is simultaneously falsifiable iff
it is a clique of this graph. Hence the graph is triangle-free iff every
assignment falsifies at most two clauses, and then truncated
inclusion-exclusion is exact:

    #models = 2^n - sum_C 2^(n-|C|) + sum_{CD in E} 2^(n-|C u D|).

Run from the repository root: python3 -m experiments.claude_clause_overlap
Written by the Claude assistant; no existing file is modified.
"""
from collections import Counter
from itertools import combinations, product
import json
import time

from experiments.cnf_pattern_inventory import FAMILIES, classify
from experiments.cnf_residual_dag import holds, normalize


def compatible(c, d):
    """True iff some assignment falsifies both clauses (no complementary pair)."""
    return not any(-lit in d for lit in c)


def overlap_rule(cnf, universe, counts=None):
    """Return (recognized, model_count over `universe` variables or None, info).

    `universe` is the number of variables in the declared counting universe;
    it must be at least the number of distinct variables of the formula.
    """
    counts = Counter() if counts is None else counts
    if type(universe) is not int or universe < 0:
        raise ValueError('universe must be a nonnegative variable count')
    norm, names = normalize(cnf, counts)
    if norm == ((),):
        return True, 0, dict(edges=0, clauses=1, reason='empty_clause')
    n = len(names)
    if universe < n:
        raise ValueError('universe smaller than the formula support')
    sets = [frozenset(c) for c in norm]
    m = len(sets)
    adj = [set() for _ in range(m)]
    edges = []
    for i, j in combinations(range(m), 2):
        counts['pair_tests'] += 1
        counts['pair_literal_visits'] += len(sets[i])
        if compatible(sets[i], sets[j]):
            adj[i].add(j)
            adj[j].add(i)
            edges.append((i, j))
    for i, j in edges:  # triangle test: O(sum over edges of min degree)
        a, b = (adj[i], adj[j]) if len(adj[i]) <= len(adj[j]) else (adj[j], adj[i])
        counts['triangle_visits'] += len(a)
        k = next((k for k in a if k in b), None)
        if k is not None:
            return False, None, dict(edges=len(edges), clauses=m,
                                     triangle=[list(norm[i]), list(norm[j]), list(norm[k])])
    count = 1 << n
    for c in sets:
        count -= 1 << (n - len(c))
    for i, j in edges:
        count += 1 << (n - len(sets[i] | sets[j]))
    counts['bigint_additions'] += m + len(edges)
    return True, count << (universe - n), dict(edges=len(edges), clauses=m)


def baseline(cnf):
    """Seven root outcomes on the normalized formula, before branching."""
    norm, _ = normalize(cnf)
    profile = classify(norm, 8, Counter())
    return any(profile['outcomes'][f] == 'recognized' for f in FAMILIES), profile


def brute(cnf, nvars):
    """Independent oracle: model count and maximum simultaneously falsified clauses."""
    clauses = [c for c in {tuple(sorted(set(c))) for c in cnf}
               if not any(-l in c for l in c)]
    models, worst = 0, 0
    for bits in product((False, True), repeat=nvars):
        a = {v + 1: bits[v] for v in range(nvars)}
        models += holds(cnf, a)
        worst = max(worst, sum(not any(a[abs(l)] == (l > 0) for l in c) for c in clauses))
    return models, worst


def survey(name, corpus, nvars):
    tally = Counter()
    gaps = []
    for cnf in corpus:
        models, worst = brute(cnf, nvars)
        base, _ = baseline(cnf)
        rec, count, info = overlap_rule(cnf, nvars)
        assert rec == (worst <= 2), (cnf, worst)
        if rec:
            assert count == models, (cnf, count, models)
        else:
            norm, _ = normalize(cnf)
            triangle = {tuple(c) for c in info['triangle']}
            literals = {lit for clause in triangle for lit in clause}
            assert len(triangle) == 3 and triangle.issubset(norm)
            assert all(-lit not in literals for lit in literals)
        sat = 'sat' if models else 'unsat'
        tally['inputs'] += 1
        tally[sat] += 1
        tally['baseline'] += base
        tally['rule'] += rec
        tally['both'] += base and rec
        tally['newly_covered'] += rec and not base
        tally['newly_covered_' + sat] += rec and not base
        tally['rule_only_lost'] += base and not rec
        tally['still_uncovered'] += not base and not rec
        tally['still_uncovered_' + sat] += not base and not rec
        if not base and not rec and len(gaps) < 3:
            gaps.append([list(c) for c in cnf])
    return dict(corpus=name, **dict(sorted(tally.items())), example_gaps=gaps)


def corpus_three_variables(sizes):
    lits = []
    for signs in product((-1, 0, 1), repeat=3):
        clause = tuple(s * (v + 1) for v, s in enumerate(signs) if s)
        if clause:
            lits.append(clause)
    assert len(lits) == 26
    for k in sizes:
        yield from combinations(lits, k)


def corpus_full_width():
    full = [tuple(s * (v + 1) for v, s in enumerate(signs))
            for signs in product((-1, 1), repeat=3)]
    for mask in range(256):
        yield tuple(c for i, c in enumerate(full) if mask >> i & 1)


# ---- growing families -------------------------------------------------------

def sat_family(n):
    """S_n, n>=3, on x_1..x_n and y=x_{n+1}: P, N, E, F; edges P-E and N-F only.

    #models = 3*2^(n-1) - 2.
    """
    y = n + 1
    P = tuple(range(1, n + 1))
    N = tuple(-v for v in range(1, n + 1))
    E = (1, 2, y)
    F = (-1, -2, -y)
    return [P, N, E, F], n + 1, 3 * (1 << (n - 1)) - 2


def tree_literal(i):
    return i if i % 2 else -i


def unsat_family(n):
    """U_n, n>=4: alternating decision-path cover T_1..T_{n+1} plus E=(-x1,x2,y).

    The T clauses have pairwise disjoint falsifying sets covering the cube, so
    U_n is UNSAT. E clashes with T_1, T_2 and meets every T_k, k>=3: a star.
    """
    y = n + 1
    T = []
    for k in range(1, n + 2):
        prefix = [-tree_literal(i) for i in range(1, min(k, n + 1))]
        T.append(tuple(prefix + ([tree_literal(k)] if k <= n else [])))
    E = (-1, 2, y)
    return T + [E], n + 1, 0


def unit_free_unsat_family(n):
    """W_n, n>=4: two variable-disjoint copies of U_n, guarded by z and -z.

    Every clause has width >= 2, so unit propagation does nothing at the root.
    Clauses of different copies clash on z, so the graph is two disjoint stars.
    """
    cnf, nv, _ = unsat_family(n)
    z = 2 * nv + 1
    left = [tuple(sorted(c + (z,))) for c in cnf]
    right = [tuple(sorted(tuple(l + nv if l > 0 else l - nv for l in c) + (-z,)))
             for c in cnf]
    return left + right, z, 0


def control_sat():
    """S_4 plus G=(x1,x3,y): P, E, G pairwise compatible, so the rule declines."""
    cnf, nv, _ = sat_family(4)
    return cnf + [(1, 3, 5)], nv


def control_unsat():
    """U_4 plus G=(-x1,x2,x4,y): E, T_3=(-x1,x2,x3) and G pairwise compatible."""
    cnf, nv, _ = unsat_family(4)
    return cnf + [(-1, 2, 4, 5)], nv


def family_report(builder, sizes, brute_limit=14):
    rows = []
    for n in sizes:
        cnf, nv, expected = builder(n)
        counts = Counter()
        t0 = time.perf_counter()
        rec, count, info = overlap_rule(cnf, nv, counts)
        dt = time.perf_counter() - t0
        base, profile = baseline(cnf)
        assert rec and count == expected and not base, (n, rec, count, profile['cell'])
        if nv <= brute_limit:
            models, worst = brute(cnf, nv)
            assert models == expected and worst <= 2
        rows.append(dict(n=n, variables=nv, clauses=info['clauses'], edges=info['edges'],
                         model_count=count if count < 10**6 else f'~2^{count.bit_length()-1}',
                         baseline_cell=profile['cell'],
                         brute_checked=nv <= brute_limit,
                         pair_tests=counts['pair_tests'],
                         triangle_visits=counts['triangle_visits'],
                         seconds=round(dt, 4)))
    return rows


def main():
    report = dict(
        exhaustive=[survey('<=3 clauses on x1..x3', corpus_three_variables(range(4)), 3),
                    survey('subsets of 8 full-width clauses on x1..x3',
                           corpus_full_width(), 3),
                    survey('exactly 4 clauses on x1..x3', corpus_three_variables([4]), 3)],
        sat_family=family_report(sat_family, [3, 4, 5, 8, 12, 64, 512]),
        unsat_family=family_report(unsat_family, [4, 5, 8, 12, 64, 512]),
        unit_free_unsat_family=family_report(unit_free_unsat_family, [4, 5, 6, 64, 256]),
    )
    controls = []
    for name, (cnf, nv), expected in (('sat_control', control_sat(), 20),
                                      ('unsat_control', control_unsat(), 0)):
        base, profile = baseline(cnf)
        rec, _, info = overlap_rule(cnf, nv)
        models, worst = brute(cnf, nv)
        assert not base and not rec and models == expected and worst == 3
        controls.append(dict(name=name, cnf=[list(c) for c in cnf], variables=nv,
                             baseline_cell=profile['cell'], rule='declined',
                             triangle=info['triangle'], brute_models=models,
                             max_falsified=worst))
    report['controls'] = controls
    print(json.dumps(report, indent=1))


if __name__ == '__main__':
    main()
