"""Does the pairwise clause-overlap rule decide anything the Horn-renaming planner left open?

Inputs (read-only): the `polarity` mode of
experiments/results/cnf-polarity-horn/report.json
  * unresolved original sources: polarity records whose discovery is not closed;
  * distinct unresolved selected leaves: frontiers['polarity'].
The rule is applied directly to each CNF. A source gain counts only when the
rule decides the original source itself.

Every accepted input's SAT verdict is compared with an independent DPLL below
(and, for sources, with the archived answer). Every decline is checked: the
three reported clauses belong to the normalized input and have no
complementary pair, so one assignment falsifies all three.

Run from the repository root: python3 -m experiments.claude_overlap_frontier
Written by the Claude assistant; the archive is not modified.
"""
from collections import Counter
import hashlib
from itertools import product
import json
from pathlib import Path
from statistics import median
import time

from experiments.claude_clause_overlap import overlap_rule
from experiments.cnf_residual_dag import holds, normalize
from experiments.cnf_polarity_horn import PolarityHornInventory
from experiments.compare_cnf_polarity_horn import OPTIONS, selected_nodes

REPORT = Path('experiments/results/cnf-polarity-horn/report.json')


def dpll(cnf):
    """Independent recursive DPLL with unit propagation on the archived inputs."""
    clauses = [frozenset(c) for c in cnf]

    def simplify(cls, lit):
        out = []
        for c in cls:
            if lit in c:
                continue
            if -lit in c:
                c = c - {-lit}
                if not c:
                    return None
            out.append(c)
        return out

    def solve(cls):
        while True:
            if cls is None:
                return False
            if not cls:
                return True
            unit = next((c for c in cls if len(c) == 1), None)
            if unit is None:
                break
            cls = simplify(cls, next(iter(unit)))
        occ = Counter(l for c in cls for l in c)
        lit = max(occ, key=lambda l: (occ[l] + occ[-l], occ[l], -abs(l)))
        return solve(simplify(cls, lit)) or solve(simplify(cls, -lit))

    if any(not c for c in clauses):
        return False
    return solve(clauses)


def falsifiable_together(clauses):
    lits = set().union(*map(set, clauses))
    return not any(-l in lits for l in lits)


def evaluate(cnf):
    counts = Counter()
    t0 = time.perf_counter()
    raw_names = sorted({abs(lit) for c in cnf for lit in c})
    norm, names = normalize(cnf)
    rec, count, info = overlap_rule(cnf, len(raw_names), counts)
    seconds = time.perf_counter() - t0
    truth = dpll(norm)
    row = dict(variables=len(names), clauses=len(norm), raw_variables=len(raw_names),
               recognized=rec, seconds=seconds,
               pair_tests=counts['pair_tests'],
               pair_literal_visits=counts['pair_literal_visits'],
               triangle_visits=counts['triangle_visits'],
               edges=info.get('edges'), dpll_sat=truth)
    if rec:
        assert (count > 0) == truth, ('verdict mismatch', count, truth)
        normalized_assignments = (dict(enumerate(bits, 1))
                                  for bits in product((False, True), repeat=len(names)))
        raw_assignments = (dict(zip(raw_names, bits))
                           for bits in product((False, True), repeat=len(raw_names)))
        normalized_count = sum(holds(norm, a) for a in normalized_assignments)
        assert count == normalized_count << (len(raw_names) - len(names))
        assert count == sum(holds(cnf, a) for a in raw_assignments)
        row['model_count'] = count
        row['normalized_model_count'] = normalized_count
    else:
        tri = [tuple(c) for c in info['triangle']]
        members = set(norm)
        assert all(tuple(sorted(c)) in members for c in tri), 'triangle not in input'
        assert len(set(tri)) == 3 and falsifiable_together(tri), 'bad triangle'
        row['triangle_checked'] = True
        # The all-false and all-true assignments each exhibit a concrete clique.
        row['uniform_lower_bound'] = max(
            sum(all(lit > 0 for lit in c) for c in norm),
            sum(all(lit < 0 for lit in c) for c in norm))
    return row


def summarize(rows):
    s = Counter()
    for r in rows:
        s['inputs'] += 1
        s['sat' if r['dpll_sat'] else 'unsat'] += 1
        s['accepted' if r['recognized'] else 'declined'] += 1
        if r['recognized']:
            s['accepted_' + ('sat' if r['dpll_sat'] else 'unsat')] += 1
        else:
            s['declines_triangle_checked'] += r.get('triangle_checked', False)
            s['declines_with_uniform_six_clause_witness'] += r['uniform_lower_bound'] >= 6
        for k in ('pair_tests', 'pair_literal_visits', 'triangle_visits'):
            s[k] += r[k]
    out = dict(sorted(s.items()))
    out['rule_seconds_total'] = round(sum(r['seconds'] for r in rows), 4)
    out['rule_seconds_max'] = round(max(r['seconds'] for r in rows), 5)
    out['triangle_visits_max'] = max(r['triangle_visits'] for r in rows)
    out['triangle_work_upper_bound_median'] = median(r['triangle_visits'] for r in rows)
    return out


def main():
    raw = REPORT.read_bytes()
    report = json.loads(raw)
    sources = [rec for rec in report['records']
               if rec['mode'] == 'polarity' and not rec['discovery']['summary']['closed']]
    leaves = report['frontiers']['polarity']
    assert len(sources) == 87 and len({r['case'] for r in sources}) == 87
    assert len(leaves) == 106 and len({l['key_sha256'] for l in leaves}) == 106

    source_rows = []
    for rec in sources:
        case = report['cases'][rec['case']]
        row = evaluate(case['source'])
        assert row['dpll_sat'] == rec['answer'], ('archive disagrees', rec['case'])
        row.update(case=rec['case'], group=case['group'], archived_answer=rec['answer'])
        source_rows.append(row)
    leaf_rows = []
    for leaf in leaves:
        row = evaluate(leaf['cnf'])
        row.update(key_sha256=leaf['key_sha256'])
        leaf_rows.append(row)

    accepted_sources = [r for r in source_rows if r['recognized']]
    accepted_leaves = {r['key_sha256'] for r in leaf_rows if r['recognized']}
    selected_unresolved = {}
    inventory = PolarityHornInventory(':memory:', **OPTIONS)
    try:
        for row in accepted_sources:
            case = row['case']
            root = inventory.inspect(report['cases'][case]['source'])['root']['key']
            saved = next(s for s in sources if s['case'] == case)
            assert hashlib.sha256(root.encode()).hexdigest() == saved['discovery']['root_hash']
            selected_unresolved[case] = [
                hashlib.sha256(key.encode()).hexdigest() for key, node in selected_nodes(inventory, root)
                if node['kind'] == 'unresolved']
    finally:
        inventory.close()
    assert set(selected_unresolved) == {742} and len(selected_unresolved[742]) == 1
    assert set(selected_unresolved[742]) == accepted_leaves
    result = dict(
        report_sha256=hashlib.sha256(raw).hexdigest(),
        sources=summarize(source_rows),
        leaves=summarize(leaf_rows),
        source_gains=[dict(case=r['case'], group=r['group'], sat=r['dpll_sat'],
                           raw_models=r['model_count'], normalized_models=r['normalized_model_count'],
                           raw_variables=r['raw_variables'], normalized_variables=r['variables'],
                           edges=r['edges'], selected_unresolved=selected_unresolved[r['case']])
                      for r in accepted_sources],
        leaf_gains=[dict(key_sha256=r['key_sha256'], sat=r['dpll_sat'],
                         models=r['model_count'], edges=r['edges'])
                    for r in leaf_rows if r['recognized']],
        source_shape_range=[min((r['variables'], r['clauses']) for r in source_rows),
                            max((r['variables'], r['clauses']) for r in source_rows)],
        leaf_shape_range=[min((r['variables'], r['clauses']) for r in leaf_rows),
                          max((r['variables'], r['clauses']) for r in leaf_rows)],
    )
    print(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
