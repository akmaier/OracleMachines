"""Verify the refutation frontier and test fresh affine overlap trees after one split."""
from collections import Counter
from hashlib import sha256
from itertools import combinations, product
import json

import z3

from experiments.claude_overlap_frontier import REPORT, dpll
from experiments.claude_overlap_three_valued import SAT, UNKNOWN, UNSAT, evaluate
from experiments.cnf_affine_boundary_panel import parity
from experiments.cnf_affine_overlap import pin
from experiments.cnf_affine_overlap_tree import analyze, path_failure
from experiments.cnf_affine_patterns import extract_affine
from experiments.cnf_polarity_horn import PolarityHornInventory
from experiments.cnf_residual_dag import holds, normalize, restrict
from experiments.compare_cnf_polarity_horn import OPTIONS, selected_nodes
from experiments.measure_cnf_affine_overlap_tree import check_guarded_equivalence, intervals, missed_region
from experiments.measure_cnf_affine_overlap import scramble
from experiments.verify_partial_plan_models import family_model


def independently_unsat(raw):
    variables = {abs(l): z3.Bool(f'x{abs(l)}') for row in raw for l in row}
    solver = z3.Solver()
    solver.add([z3.Or([variables[l] if l > 0 else z3.Not(variables[-l]) for l in row])
                for row in raw])
    return solver.check() == z3.unsat


def switched_intervals(m, sat):
    # In the all-ones cell use the earlier interval family on fresh variables.
    # Outside that cell the three base events and disjoint blockers cover all points.
    base = [(1, 2, 3), (2, 4), (3, 5)]
    raw = list(base)
    for cell in product((False, True), repeat=5):
        if not all(any(cell[l-1] for l in c) for c in base):
            continue
        blocker = tuple(-v if b else v for v, b in enumerate(cell, 1))
        if all(cell):
            for c in intervals(m, sat):
                raw.append(blocker + tuple(l+5 if l > 0 else l-5 for l in c))
        else:
            raw.append(blocker)
    return raw


def fixed_root(source, work):
    # These inputs have no equations at the root. Keep the original clause
    # vertices, including events that become empty under the restriction.
    cnf, names = normalize(source, work)
    assert not extract_affine(cnf, work)['equations']
    root = analyze(source, work, witness=False)
    assert not root['exact']
    return cnf, {name: i for i, name in enumerate(names, 1)}, root['tree']


def fixed_exact(fixed, pivot, bit, work):
    cnf, ids, tree = fixed
    label = ids[pivot]
    basis = pin({}, (-label if bit else label,), work)
    singles = [pin(basis, c, work) for c in cnf]
    return path_failure(len(ids), cnf, singles, tree, work) is None


def controls():
    rows = []
    for m in (3, 5, 12):
        for sat in (False, True):
            raw = switched_intervals(m, sat)
            for seed in (None, 42):
                source = raw if seed is None else scramble(raw, seed)
                fixed_work = Counter()
                fixed = fixed_root(source, fixed_work)
                labels = {abs(l) for c in source for l in c}
                pivots = []
                work = Counter()
                expected = (1 << (m-1)) if sat else 0
                for pivot in sorted(labels):
                    total, both_exact = 0, True
                    fixed_sides = []
                    for bit in (False, True):
                        fixed_sides.append(fixed_exact(fixed, pivot, bit, fixed_work))
                        child = restrict(source, {pivot: bit}, work)
                        row = analyze(child, work, witness=False)
                        both_exact &= row['exact']
                        # Recover free coordinates lost under this restriction.
                        remaining = {abs(l) for c in child for l in c}
                        total += row['lower'] << len(labels - {pivot} - remaining)
                    assert not all(fixed_sides)
                    if both_exact:
                        assert total == expected
                        pivots.append(pivot)
                assert pivots and (seed is not None or 1 in pivots)
                assert independently_unsat(source) == (not sat)
                rows.append(dict(size=m, sat=sat, seed=seed, models=expected, exact_pivots=pivots,
                                 branches=2*len(labels), pair_weights=work['pair_weights']))
    return rows


def splits(cnf):
    names = sorted({abs(l) for c in cnf for l in c})
    work = Counter()
    fixed_work = Counter()
    fixed = fixed_root(cnf, fixed_work)
    uniform = {}
    for bit in (False, True):
        assignment = dict.fromkeys(names, bit)
        uniform[str(bit).lower()] = sum(not holds([clause], assignment) for clause in cnf)
    fixed_branches = []
    exact = []
    highest = None
    for v in names:
        for bit in (False, True):
            if fixed_exact(fixed, v, bit, fixed_work):
                fixed_branches.append(v if bit else -v)
            child = restrict(cnf, {v: bit}, work)
            result = analyze(child, work, witness=False)
            assert result['sat'] is not True
            if result['exact']:
                assert result['lower'] == 0
                exact.append(v if bit else -v)
            score = result['tree_lower']
            highest = score if highest is None else max(highest, score)
    return dict(pivots=len(names), branches=2*len(names), exact_branches=exact,
                failed_clauses_on_constant_assignments=uniform,
                fixed_exact_branches=fixed_branches, fixed_root_pair_weights=fixed_work['pair_weights'],
                fixed_path_checks=fixed_work['path_inclusions'],
                largest_uncorrected_bound=highest, pair_weights=work['pair_weights'],
                path_checks=work['path_inclusions'], restriction_literals=work['restriction_literal_visits'])


def guarded_restrictions(seed, depth=2, cap=2):
    pair_count = depth + max(3, cap+1)
    source, padded, guard, pairs = missed_region(seed, pair_count)
    check_guarded_equivalence(source, padded, guard, pairs)
    names = sorted({abs(l) for c in source for l in c})
    counts = Counter()
    for size in range(depth+1):
        for prefix in combinations(names, size):
            assigned = dict.fromkeys(prefix, True)
            # Follow one consistent path through any adaptive choice of variables.
            cnf, labels = normalize(restrict(source, assigned))
            ids = {v: i for i, v in enumerate(labels, 1)}
            leftovers = set(extract_affine(cnf, Counter())['leftovers'])
            untouched = [pair for pair in pairs if assigned.keys().isdisjoint(pair)]
            events = {}
            for a, b in untouched:
                literals = [ids[a], ids[b]]
                if guard not in assigned:
                    literals.append(-ids[guard])
                events[a, b] = cnf.index(tuple(sorted(literals)))
            assert leftovers.issuperset(events.values())
            for selected in [*combinations(untouched, 2), untouched]:
                off = {v for pair in selected for v in pair}
                failed = {i for i, clause in enumerate(cnf)
                          if all((labels[abs(l)-1] not in off) != (l > 0) for l in clause)}
                assert failed == {events[pair] for pair in selected}
                counts['assignment_checks'] += 1
            assert len(untouched) > cap and len(untouched) >= 3
            counts['prefixes'] += 1
    return dict(pairs=pair_count, depth=depth, cap=cap, clauses=len(source),
                seed_unsat=independently_unsat(seed), **counts)


def main():
    data = REPORT.read_bytes()
    report = json.loads(data)
    targets = [rec for rec in report['records'] if rec['mode'] == 'polarity' and
               not rec['discovery']['summary']['closed'] and rec['answer'] is False]
    leaves = {row['key_sha256']: row['cnf'] for row in report['frontiers']['polarity']}
    rows, seen = [], set()
    frontier_work = Counter()
    inventory = PolarityHornInventory(':memory:', **OPTIONS)
    try:
        for rec in targets:
            source = report['cases'][rec['case']]['source']
            assert independently_unsat(source)
            root = inventory.inspect(source)['root']['key']
            root_hash = sha256(root.encode()).hexdigest()
            assert root_hash == rec['discovery']['root_hash']
            nodes = list(selected_nodes(inventory, root))
            leaf_keys = {sha256(key.encode()).hexdigest(): key for key, node in nodes
                         if node['kind'] == 'unresolved'}
            needed = set(leaf_keys)
            frontier_work['selected_nodes'] += len(nodes)
            assert len(needed) == rec['discovery']['dag']['unresolved_distinct_leaves']
            assert needed.isdisjoint(seen)
            seen.update(needed)
            values = {}
            for key, node in nodes:
                if node['kind'] == 'family':
                    answer = family_model(node, Counter()) is not None
                    assert answer == dpll(node['cnf'])
                    values[key] = SAT if answer else UNSAT
            for size in range(len(needed)+1):
                for subset in combinations(sorted(needed), size):
                    memo = {k: UNSAT if digest in subset else UNKNOWN for digest, k in leaf_keys.items()}
                    value = evaluate(inventory, root, False, memo, values, frontier_work)
                    assert value == (UNSAT if size == len(needed) else UNKNOWN)
                    frontier_work['subsets_checked'] += 1
            results = {}
            for leaf in sorted(needed):
                assert inventory._load(leaf_keys[leaf])['cnf'] == leaves[leaf]
                assert independently_unsat(leaves[leaf])
                results[leaf] = splits(leaves[leaf])
            rows.append(dict(case=rec['case'], root=root_hash, leaves=results))
    finally:
        inventory.close()
    assert len(rows) == 14 and len(seen) == 15
    return dict(archive_sha256=sha256(data).hexdigest(), frontier_work=frontier_work,
                sources=rows, controls=controls(), guarded=[
                    guarded_restrictions([[1, 2, 3]]),
                    guarded_restrictions(parity((1, 2, 3), 0) + parity((1, 2, 3), 1))])


if __name__ == '__main__':
    print(json.dumps(main(), indent=1, sort_keys=True))
