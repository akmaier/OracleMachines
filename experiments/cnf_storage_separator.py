"""Try exact bounded resolution at a mixed separator's storage-only stop."""
from collections import Counter
from itertools import product

from experiments import cnf_boolean_separator as boolean
from experiments import cnf_choice_separator as ordering
from experiments import cnf_clause_separator as clause
from experiments import cnf_lazy_separator as lazy
from experiments import cnf_mixed_separator as mixed


def bounded_project(parts, available, counts):
    """Return canonical rows and accounting, or None on proven overflow.

    A neutral empty clause or two empty tails give the checker's canonical
    singleton refutation. Otherwise distinct non-tautological clauses only
    accumulate. The first oversized insertion already proves final overflow.
    """
    positive, negative, neutral = parts
    report = dict(available=available, held_units=0, overflow_units=0,
                  pairs_visited=0, tautologies=0, duplicates=0)
    counts['storage_empty_scan_bound'] += len(positive) + len(negative) + len(neutral)
    if () in neutral or (() in positive and () in negative):
        if available < 1:
            report['overflow_units'] = 1
            return None, report
        report['held_units'] = 1
        return [()], report

    output = set()

    def insert(row):
        counts['storage_membership_literal_units'] += 1 + len(row)
        if row in output:
            report['duplicates'] += 1
            return True
        required = report['held_units'] + 1 + len(row)
        if required > available:
            report['overflow_units'] = required
            return False
        output.add(row)
        report['held_units'] = required
        return True

    for row in neutral:
        if not insert(row):
            return None, report
    for left, right in product(positive, negative):
        report['pairs_visited'] += 1
        counts['storage_pair_literal_units'] += len(left) + len(right)
        literals = set(left).union(right)
        if any(-v in literals for v in literals):
            report['tautologies'] += 1
            continue
        if not insert(tuple(sorted(literals))):
            return None, report
    return sorted(output), report


def discover(source, counts=None, *, state_limit=lazy.STATE_LIMIT, bag_limit=lazy.BAG_LIMIT,
             work_limit=lazy.WORK_LIMIT, pair_limit=lazy.PAIR_LIMIT,
             message_limit=lazy.MESSAGE_LIMIT, order_limit=lazy.ORDER_LIMIT,
             conversion_limit=lazy.CONVERSION_LIMIT):
    """Use the lazy policy until both representations fail its admission test."""
    limits = dict(state_limit=state_limit, bag_limit=bag_limit, work_limit=work_limit,
                  pair_limit=pair_limit, message_limit=message_limit)
    if any(type(value) is not int or value < 0
           for value in (*limits.values(), order_limit, conversion_limit)):
        raise ValueError('Invalid limit')
    if counts is None:
        counts = Counter()
    clauses, graph = boolean.layout(source, counts)
    proof = dict(format=mixed.FORMAT, empty=() in clauses, order=[], messages=[])
    attempts = []
    diag = dict(attempts=attempts)
    if proof['empty']:
        return proof, dict(diag, reason='empty-clause', answer=False)
    order = ordering.min_fill(graph, counts, order_limit)
    if order is None:
        return None, dict(diag, reason='order-limit', answer=None)
    proof['order'] = order
    seps, children, buckets = boolean.prepare(clauses, graph, order, counts)
    messages = proof['messages']
    relations = []
    spent = dict(work=0, states=0, storage=0)
    conversion_spent = 0
    stop = None
    reason = 'complete'

    for i, pivot in enumerate(order):
        stats, debit = lazy.summary(i, pivot, buckets, children, seps, messages,
                                    counts, conversion_limit - conversion_spent)
        if stats is not None:
            conversion_spent += debit
        states = 1 << (1 + len(seps[i]))
        kind = lazy.choose(stats, states, spent, limits)
        probe = kind is None
        if probe:
            if stats is None or stats[0] > pair_limit or spent['work'] + stats[2] > work_limit:
                reason = 'representation-limit'
                stop = dict(index=i, states=states, required_conversion=debit, stats=stats)
                break
            # No table fits, and only the conservative storage test failed.
            kind = 'clause'

        if kind == 'clause':
            active, actual_debit = mixed.cnf_inputs(i, buckets, children, seps, messages, counts)
            parts, pairs, bound, work = mixed.estimates(active, pivot, counts)
            if (pairs, bound, work) != stats or actual_debit != debit:
                raise AssertionError('Inconsistent proposal summary')
            spent['work'] += work  # Includes aborted projections.
            if probe:
                rows, report = bounded_project(parts, message_limit - spent['storage'], counts)
                attempts.append(dict(report, index=i, pairs=pairs, bound=bound, work=work,
                                     accepted=rows is not None))
                if rows is None:
                    reason = 'actual-storage-limit'
                    stop = dict(index=i, states=states, stats=stats)
                    break
            else:
                rows = clause.project(parts, counts)
            spent['storage'] += sum(1 + len(row) for row in rows)
            data = [list(row) for row in rows]
            relation = None
            refutes = [] in data
        else:
            spent['states'] += states
            data = mixed.make_table(i, order, seps, buckets, children, messages, relations, counts)
            relation = set(map(tuple, data))
            refutes = not data

        messages.append(dict(kind=kind, data=data))
        relations.append(relation)
        if refutes:
            reason = 'empty-message'
            break

    result = mixed.check(source, proof, counts)
    diag.update(reason=reason, answer=result['answer'], stop=stop, spent=spent,
                virtual_conversion_units=conversion_spent, completed=len(messages))
    return proof, diag
