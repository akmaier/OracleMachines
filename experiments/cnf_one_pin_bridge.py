"""Find a single variable whose unit-closed slices the exact bridge solver can decide."""
from collections import Counter

from experiments.cnf_block_forest_join import bridge_message_join, bridge_portfolio
from experiments.cnf_multiblock_equivalence import check_blocks, discover_all
from experiments.cnf_ordered_propagation import propagate_ordered
from experiments.cnf_residual_dag import normalize, propagate, restrict
from experiments.verify_partial_plan_models import checked_model


def unit_closure(cnf, pins, work):
    residual = restrict(cnf, pins, work) if pins else cnf
    units, _, conflict = propagate_ordered(residual, work)
    if units or conflict is not None:
        replay, _, replay_conflict = propagate(residual, work)
        if (replay, replay_conflict) != (units, conflict):
            raise ValueError('Unit closure disagrees with independent replay')
    if conflict is not None:
        return None, ()
    return pins | units, restrict(residual, units, work) if units else residual


def branch(cnf, pivot, value, work):
    work['branch_calls'] += 1
    fixed, residual = unit_closure(cnf, {pivot: value}, work)
    if fixed is None:
        work['branch_unit_conflicts'] += 1
        return False, None
    work['peak_branch_units'] = max(work['peak_branch_units'], len(fixed))
    work['branch_input_literals'] += sum(map(len, residual))
    answer, model = bridge_message_join(residual, work)
    if answer:
        return True, checked_model(cnf, model | fixed, work)
    return answer, None


def one_pin_bridge(raw, work, *, split=True, quotient=True):
    """Preserve direct decisions, then try both signs of each variable at most once."""
    raw = tuple(map(tuple, raw))
    answer, model = bridge_portfolio(raw, work)
    if answer is not None:
        work['direct_decisions'] += 1
        return answer, model

    cnf, labels = normalize(raw, work)
    fixed, residual = unit_closure(cnf, {}, work)
    if fixed is None:
        work['root_unit_decisions'] += 1
        return False, None

    def lift(model):
        compact = model | fixed
        return checked_model(raw, {v: compact.get(i, False) for i, v in enumerate(labels, 1)}, work)

    if fixed:
        answer, model = bridge_message_join(residual, work)
        if answer is not None:
            work['root_unit_decisions'] += 1
            return answer, lift(model) if answer else None
    if quotient:
        evidence = discover_all(residual, work)
        if evidence:
            target, aliases = check_blocks(residual, evidence, work)
            work['root_quotient_blocks'] += len(evidence)
            answer, model = bridge_portfolio(target, work)
            if answer is not None:
                work['root_quotient_decisions'] += 1
                if not answer:
                    return False, None
                restored = {v: model.get(abs(rep), False) != (rep < 0)
                            for v, rep in aliases.items()}
                return True, lift(model | restored)
    if not split:
        return None, None

    # Binary clauses can propagate a pin across multiple copies. The score only
    # changes search order. Private variables with zero binary occurrences are eligible.
    frequency = Counter()
    for clause in residual:
        work['ranking_literal_visits'] += len(clause)
        for literal in clause:
            frequency[abs(literal)] += int(len(clause) == 2)
    order = sorted(frequency, key=lambda v: (-frequency[v], v))
    work['eligible_pivots'] += len(order)
    for pivot in order:
        work['tested_pivots'] += 1
        left, left_model = branch(residual, pivot, False, work)
        right, right_model = branch(residual, pivot, True, work)
        if left is not None and right is not None:
            work['both_branches_decided'] += 1
        if left or right:
            work['sat_split_decisions'] += 1
            return True, lift(left_model if left else right_model)
        if left is False and right is False:
            work['unsat_split_decisions'] += 1
            return False, None
    return None, None
