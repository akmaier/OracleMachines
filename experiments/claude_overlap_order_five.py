"""Which of the 19 order-five candidate leaves close under overlap caps 3, 4 or 5?

Rule of order k. Clauses are joined when one assignment falsifies both; a
set of clauses is jointly falsifiable iff it is a clique (clashing is
pairwise). If the clique number is at most k, no assignment lies in more
than k falsifying sets, so inclusion-exclusion over cliques of size <= k is
exact:  #models = sum over cliques S (including the empty one) of
(-1)^|S| 2^(n - |union S|).

Candidates: the declined leaves of the `polarity` frontier on which neither
the all-false nor the all-true assignment falsifies six normalized clauses
(the filter of experiments/claude_overlap_frontier.py). For each one this
script computes the exact clique number with Bron-Kerbosch (pivoting,
bitsets) and either
  * accepts at the smallest cap in {3,4,5}, counts models, and checks the
    count against a complete truth table and the verdict against DPLL, or
  * returns six distinct normalized clauses and one assignment that falsifies
    all six, checked directly.
Accepted leaves are traced to sources by replaying every unresolved source's
selected plan with the saved options; a source closes additionally only if
every selected unresolved leaf is now decided by the overlap rule (order 2
from the previous experiment, or order <= 5 here).

Run from the repository root: python3 -m experiments.claude_overlap_order_five
Written by the Claude assistant; the archive is not modified.
"""
from collections import Counter
import hashlib
from itertools import product
import json
from pathlib import Path
import time

from experiments.claude_clause_overlap import overlap_rule
from experiments.claude_overlap_frontier import dpll
from experiments.cnf_polarity_horn import PolarityHornInventory
from experiments.cnf_residual_dag import holds, normalize
from experiments.compare_cnf_polarity_horn import OPTIONS, selected_nodes

REPORT = Path('experiments/results/cnf-polarity-horn/report.json')
CAPS = (3, 4, 5)


def compatibility(sets, counts):
    m = len(sets)
    adj = [0] * m
    for i in range(m):
        for j in range(i + 1, m):
            counts['pair_tests'] += 1
            if not any(-lit in sets[j] for lit in sets[i]):
                adj[i] |= 1 << j
                adj[j] |= 1 << i
    return adj


def max_clique(adj, counts):
    """Exact maximum clique (Bron-Kerbosch with Tomita pivot and size bound)."""
    best = [0, 0]  # size, bitmask

    def expand(r_mask, r_size, p, x):
        counts['clique_calls'] += 1
        if not p and not x:
            if r_size > best[0]:
                best[:] = [r_size, r_mask]
            return
        if r_size + bin(p).count('1') <= best[0]:
            return
        u = max(_bits(p | x), key=lambda w: bin(p & adj[w]).count('1'))
        candidates = p & ~adj[u]
        while candidates:
            v = candidates.bit_length() - 1
            candidates &= ~(1 << v)
            expand(r_mask | 1 << v, r_size + 1, p & adj[v], x & adj[v])
            p &= ~(1 << v)
            x |= 1 << v

    expand(0, 0, (1 << len(adj)) - 1, 0)
    return best[0], list(_bits(best[1]))


def _bits(mask):
    while mask:
        v = mask.bit_length() - 1
        yield v
        mask &= ~(1 << v)


def clique_count(sets, adj, n, k, counts):
    """Inclusion-exclusion over all cliques of size <= k (exact when omega <= k)."""
    total = 0

    def extend(last_mask, members_union, size, common):
        nonlocal total
        counts['ie_terms'] += 1
        total += (-1) ** size * (1 << (n - len(members_union)))
        if size == k:
            return
        cand = common & last_mask
        while cand:
            v = cand.bit_length() - 1
            cand &= ~(1 << v)
            extend((1 << v) - 1, members_union | sets[v], size + 1, common & adj[v])

    extend((1 << len(sets)) - 1, frozenset(), 0, (1 << len(sets)) - 1)
    return total


def analyse(leaf):
    counts = Counter()
    t0 = time.perf_counter()
    norm, names = normalize(leaf['cnf'])
    n = len(names)
    sets = [frozenset(c) for c in norm]
    adj = compatibility(sets, counts)
    omega, clique = max_clique(adj, counts)
    row = dict(key_sha256=leaf['key_sha256'], variables=n, clauses=len(norm),
               clique_number=omega)
    if omega <= max(CAPS):
        cap = max(omega, min(CAPS))
        count = clique_count(sets, adj, n, cap, counts)
        row.update(seconds=time.perf_counter() - t0, accepted_cap=cap, model_count=count)
        truth = sum(holds(norm, dict(enumerate(bits, 1)))
                    for bits in product((False, True), repeat=n))
        assert truth == count, ('count mismatch', truth, count)
        assert (count > 0) == dpll(norm)
        brute_max = max(sum(not any(a[abs(l) - 1] == (l > 0) for l in c) for c in norm)
                        for a in product((False, True), repeat=n))
        assert brute_max == omega
        row['sat'] = count > 0
    else:
        row['seconds'] = time.perf_counter() - t0
        six = [norm[i] for i in sorted(clique)[:6]]
        assignment = {abs(l): l < 0 for c in six for l in c}  # falsify every literal
        assert len(set(six)) == 6 and all(c in set(norm) for c in six)
        assert len(assignment) == len({l for c in six for l in c})  # no clash
        assert all(not any(assignment[abs(l)] == (l > 0) for l in c) for c in six)
        full = {v: assignment.get(v, False) for v in range(1, n + 1)}
        row.update(six_clauses=[list(c) for c in six],
                   falsifying_assignment=[v if full[v] else -v for v in range(1, n + 1)],
                   falsified_by_assignment=sum(not holds([c], full) for c in norm),
                   sat=dpll(norm))
    row.update({k: counts[k] for k in ('pair_tests', 'clique_calls', 'ie_terms')})
    return row


def main():
    raw = REPORT.read_bytes()
    report = json.loads(raw)
    leaves = report['frontiers']['polarity']
    assert len(leaves) == 106
    order_two, candidates = set(), []
    for leaf in leaves:
        norm, names = normalize(leaf['cnf'])
        if overlap_rule(leaf['cnf'], len(names))[0]:
            order_two.add(leaf['key_sha256'])
            continue
        if max(sum(all(l > 0 for l in c) for c in norm),
               sum(all(l < 0 for l in c) for c in norm)) < 6:
            candidates.append(leaf)
    assert len(order_two) == 1 and len(candidates) == 19

    rows = [analyse(leaf) for leaf in candidates]
    closed = {r['key_sha256'] for r in rows if 'accepted_cap' in r}

    # Replay every unresolved source's selected plan.
    sources = [rec for rec in report['records']
               if rec['mode'] == 'polarity' and not rec['discovery']['summary']['closed']]
    assert len(sources) == 87
    decided = order_two | closed
    plan_leaves, t0 = {}, time.perf_counter()
    inventory = PolarityHornInventory(':memory:', **OPTIONS)
    try:
        for rec in sources:
            root = inventory.inspect(report['cases'][rec['case']]['source'])['root']['key']
            assert hashlib.sha256(root.encode()).hexdigest() == rec['discovery']['root_hash']
            keys = {hashlib.sha256(key.encode()).hexdigest()
                    for key, node in selected_nodes(inventory, root) if node['kind'] == 'unresolved'}
            assert len(keys) == rec['discovery']['dag']['unresolved_distinct_leaves']
            plan_leaves[rec['case']] = keys
    finally:
        inventory.close()
    replay_seconds = time.perf_counter() - t0
    all_frontier = {l['key_sha256'] for l in leaves}
    assert set().union(*plan_leaves.values()) == all_frontier
    touching = {c: sorted(k[:12] for k in ks & closed) for c, ks in plan_leaves.items() if ks & closed}
    plan_closed = sorted(c for c, ks in plan_leaves.items() if ks <= decided)

    by_cap = Counter(r.get('accepted_cap', 'declined_omega_ge_6') for r in rows)
    result = dict(
        report_sha256=hashlib.sha256(raw).hexdigest(),
        candidates=len(rows),
        counts_by_cap={str(k): by_cap.get(k, 0) for k in (*CAPS, 'declined_omega_ge_6')},
        clique_numbers=sorted(r['clique_number'] for r in rows),
        newly_closed_leaves=[{k: r[k] for k in ('key_sha256', 'variables', 'clauses',
                                                 'clique_number', 'accepted_cap',
                                                 'model_count', 'sat', 'ie_terms')}
                             for r in rows if 'accepted_cap' in r],
        declines_sat_unsat=dict(Counter('sat' if r['sat'] else 'unsat'
                                        for r in rows if 'accepted_cap' not in r)),
        work=dict(pair_tests=sum(r['pair_tests'] for r in rows),
                  clique_calls=sum(r['clique_calls'] for r in rows),
                  clique_calls_max=max(r['clique_calls'] for r in rows),
                  ie_terms=sum(r['ie_terms'] for r in rows),
                  rule_seconds_total=round(sum(r['seconds'] for r in rows), 4),
                  replay_seconds=round(replay_seconds, 2)),
        sources_whose_plan_contains_newly_closed_leaf=touching,
        sources_closed_by_selected_plan_with_overlap_rule=plan_closed,
        direct_source_decisions_previous=[742],
        declines=[{k: r[k] for k in ('key_sha256', 'variables', 'clauses', 'clique_number',
                                     'six_clauses', 'falsifying_assignment',
                                     'falsified_by_assignment', 'sat', 'clique_calls')}
                  for r in rows if 'accepted_cap' not in r],
    )
    print(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
