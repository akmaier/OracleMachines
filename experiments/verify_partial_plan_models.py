"""Construct and check original-label witnesses from partially closed polarity plans."""
from collections import Counter
from hashlib import sha256
from itertools import product
import json

from experiments.claude_overlap_frontier import REPORT
from experiments.claude_overlap_order_five import clique_count, compatibility
from experiments.cnf_affine_overlap import analyze
from experiments.cnf_polarity_horn import PolarityHornInventory
from experiments.cnf_residual_dag import holds, matching_structure, propagate, restrict_scan, solve_matching, two_cnf
from experiments.compare_cnf_polarity_horn import OPTIONS, UNARY, selected_nodes


def has_clique(adj, candidates, needed, counts):
    """Bound the search depth by the requested cap plus one."""
    counts['bounded_clique_states'] += 1
    while candidates.bit_count() >= needed:
        if needed == 1:
            return True
        bit = candidates & -candidates
        candidates ^= bit
        if has_clique(adj, candidates & adj[bit.bit_length()-1], needed-1, counts):
            return True
    return False


def overlap_model(cnf, cap, counts):
    for sign in (-1, 1):
        hits = 0
        for c in cnf:
            counts['prefilter_clause_queries'] += 1
            if all(l * sign > 0 for l in c):
                hits += 1
                if hits > cap:
                    return None
    sets = list(map(frozenset, cnf))
    adj = compatibility(sets, counts)
    if has_clique(adj, (1 << len(cnf))-1, cap+1, counts):
        return None
    names = sorted({abs(l) for c in cnf for l in c})
    if not clique_count(sets, adj, len(names), cap, counts):
        return None
    assigned = {}
    for i, v in enumerate(names, 1):
        assigned[v] = False
        # Restriction preserves the cap even if two residual clauses coincide:
        # each occurrence still came from a distinct original event.
        rows = list(map(frozenset, restrict_scan(cnf, assigned, counts)))
        remaining = clique_count(rows, compatibility(rows, counts), len(names)-i, cap, counts)
        assigned[v] = remaining == 0
    return assigned


def small_model(cnf, counts):
    variables = sorted({abs(l) for c in cnf for l in c})
    counts['size_check_literals'] += sum(map(len, cnf))
    if len(variables) <= 7:
        for bits in product((False, True), repeat=len(variables)):
            counts['small_assignments'] += 1
            candidate = dict(zip(variables, bits))
            if holds(cnf, candidate):
                return candidate
    return None


def family_model(node, counts):
    cnf = node['cnf']
    outcomes = {k for k, v in node['profile']['outcomes'].items() if v == 'recognized'}
    if [] in cnf or 'affine_conflict' in outcomes:
        return None
    if 'zero_valid' in outcomes:
        return {}
    if 'one_valid' in outcomes:
        return {abs(l): True for c in cnf for l in c}
    if {'horn', 'dual_horn'} & outcomes:
        assigned, _, conflict = propagate(cnf, counts)
        if conflict is not None:
            return None
        default = 'horn' not in outcomes
        return {abs(l): assigned.get(abs(l), default) for c in cnf for l in c}
    if 'two_cnf' in outcomes:
        return two_cnf(cnf, counts)[0]
    if 'matching' in outcomes:
        return solve_matching(matching_structure(cnf, counts), counts)[0]
    if {'explicit_affine', 'single_parity'} & outcomes:
        return analyze(cnf, counts).get('model')
    raise ValueError(f'Unsupported recognized outcomes: {outcomes}')


def transport(edge, model):
    return {v: model[i] for i, v in enumerate(edge['names'], 1)}


def checked_model(cnf, candidate, counts):
    if candidate is None:
        return None
    full = {abs(l): candidate.get(abs(l), False) for c in cnf for l in c}
    counts['model_check_literal_payload'] += sum(map(len, cnf))
    if not holds(cnf, full):
        raise ValueError('Lifted model violates a source clause')
    return full


def selected_model(inventory, key, terminal, memo, counts):
    if key in memo:
        return memo[key]
    node = inventory._load(key)
    cnf, kind = node['cnf'], node['kind']
    candidate = None
    counts[kind + '_visits'] += 1
    if kind == 'family':
        candidate = family_model(node, counts)
    elif kind == 'unresolved':
        if terminal is not None:
            candidate = terminal(cnf, counts)
    elif kind in UNARY:
        child = selected_model(inventory, node['edge']['key'], terminal, memo, counts)
        if child is not None:
            candidate = inventory.lift(key, child)
    elif kind == 'or':
        split = node['alternatives'][node['selected']]
        for value, edge in zip((False, True), split['edges'], strict=True):
            child = selected_model(inventory, edge['key'], terminal, memo, counts)
            if child is not None:
                candidate = inventory.lift_conditioned(key, node['selected'], value, child)
                break
    elif kind == 'and':
        joined = {}
        for edge in node['edges']:
            child = selected_model(inventory, edge['key'], terminal, memo, counts)
            if child is None:
                break
            joined.update(transport(edge, child))
        else:
            candidate = joined
    else:
        raise ValueError(kind)
    memo[key] = checked_model(cnf, candidate, counts)
    return memo[key]


def audit():
    raw = REPORT.read_bytes()
    report = json.loads(raw)
    cases = [r for r in report['records'] if r['mode'] == 'polarity' and not r['discovery']['summary']['closed']]
    terminals = dict(baseline=None, order2=lambda c, w: overlap_model(c, 2, w),
                     order3=lambda c, w: overlap_model(c, 3, w), truth7=small_model)
    work = {arm: Counter() for arm in terminals}
    plan_work = {arm: Counter() for arm in terminals}
    memos = {arm: {} for arm in terminals}
    witnesses = {arm: {} for arm in terminals}
    unknown, lifted, discovery = {}, [], Counter()
    inventory = PolarityHornInventory(':memory:', **OPTIONS)
    try:
        for row in cases:
            case = row['case']
            source = report['cases'][case]['source']
            inspection = inventory.inspect(source)
            edge = inspection['root']
            discovery.update(inspection['metrics'])
            assert sha256(edge['key'].encode()).hexdigest() == row['discovery']['root_hash']
            for arm, terminal in terminals.items():
                counts = work[arm]
                before = inventory.counts.copy()
                candidate = selected_model(inventory, edge['key'], terminal, memos[arm], counts)
                plan_work[arm].update(inventory.counts - before)
                model = checked_model(source, transport(edge, candidate), counts) if candidate is not None else None
                if model is not None:
                    assert row['answer']
                    witnesses[arm][case] = sorted(v for v in model if model[v])
                elif arm == 'order3':
                    unknown[case] = row['answer']
            if case == 1484:
                leaf_key, leaf = next((k, n) for k, n in selected_nodes(inventory, edge['key'])
                                      if n['kind'] == 'unresolved' and n['profile']['shape']['variables'] == 7)
                assert sha256(leaf_key.encode()).hexdigest() == '08a1ee1effb26bf9b1f8d04cfaa86167d613d60c007174461b8a731cd0789a07'
                counts = Counter()
                for bits in product((False, True), repeat=7):
                    model = dict(enumerate(bits, 1))
                    if not holds(leaf['cnf'], model):
                        continue
                    # Permit this particular leaf model as the sole unresolved-leaf witness.
                    root = selected_model(inventory, edge['key'], None, {leaf_key: model}, counts)
                    original = checked_model(source, transport(edge, root), counts)
                    lifted.append(sorted(v for v in original if original[v]))
                assert len(set(map(tuple, lifted))) == len(lifted) == 16
    finally:
        inventory.close()
    baseline = witnesses['baseline']
    assert len(cases) == 87 and len(baseline) == 56 and 742 in baseline
    assert baseline.keys() == witnesses['order2'].keys()
    assert witnesses['order3'].keys() == witnesses['truth7'].keys() == baseline.keys() | {1484}
    assert len(unknown) == 30 and sum(unknown.values()) == 16
    return dict(report_sha256=sha256(raw).hexdigest(), baseline_true_labels=baseline,
                cap_two=sorted(witnesses['order2']), cap_three_true_labels=witnesses['order3'],
                truth_table_through_seven=sorted(witnesses['truth7']),
                cap_three_unknown_archived_answers=unknown, case_1484_lifted_true_labels=lifted,
                evaluation_work=work, plan_access_and_lifting=plan_work, discovery_work=discovery)


if __name__ == '__main__':
    print(json.dumps(audit(), indent=1, sort_keys=True))
