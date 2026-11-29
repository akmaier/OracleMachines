"""Exact CNF separator messages by bounded existential resolution.

This is standard Boolean variable elimination with source-checked ownership,
not a new tractable class. Clause growth replaces truth-table growth; neither
representation dominates. Incomplete positive prefixes remain unknown.
"""
from collections import Counter
from itertools import product
from experiments import cnf_boolean_separator as prior

FORMAT = 'cnf-clause-separator-v1'
WORK_LIMIT = 2000000
PAIR_LIMIT = 65536
MESSAGE_LIMIT = 200000
ORDER_LIMIT = prior.ORDER_LIMIT


def inputs(i, buckets, children, messages, counts):
    clauses = set(buckets[i])
    counts['clause_message_input_literals'] += sum(map(len, buckets[i]))
    for child in children[i]:
        clauses.update(messages[child])
        counts['clause_message_input_literals'] += sum(map(len, messages[child]))
    return sorted(clauses)


def partition(clauses, pivot, counts):
    positive = []; negative = []; neutral = []
    for c in clauses:
        counts['clause_partition_literal_charge'] += len(c)
        if pivot in c: positive.append(tuple(v for v in c if v != pivot))
        elif -pivot in c: negative.append(tuple(v for v in c if v != -pivot))
        else: neutral.append(c)
    return positive, negative, neutral


def project(parts, counts):
    positive, negative, neutral = parts; result = set(neutral)
    for a, b in product(positive, negative):
        counts['clause_resolution_pairs'] += 1
        counts['clause_resolution_literal_charge'] += len(a)+len(b)
        clause = set(a) | set(b)
        if not any(-v in clause for v in clause): result.add(tuple(sorted(clause)))
    return [()] if () in result else sorted(result)


def check(source, proof, counts=None):
    counts = Counter() if counts is None else counts
    clauses, graph = prior.layout(source, counts)
    if (type(proof) is not dict or set(proof) != {'format','empty','order','messages'}
            or proof['format'] != FORMAT or type(proof['empty']) is not bool):
        raise ValueError('Invalid clause separator certificate')
    if proof['empty']:
        if () not in clauses or proof['order'] != [] or proof['messages'] != []:
            raise ValueError('Missing source empty clause')
        return dict(answer=False, model=None)
    order = proof['order']; separators, children, buckets = prior.prepare(clauses, graph, order, counts)
    supplied = proof['messages']
    if type(supplied) is not list or len(supplied) > len(order): raise ValueError('Invalid message prefix')
    messages = []; empty = False
    for i, rows in enumerate(supplied):
        if (type(rows) is not list or any(type(c) is not list or any(type(v) is not int or not v for v in c) for c in rows)):
            raise ValueError('Invalid message clause syntax')
        if any(abs(v) not in separators[i] for c in rows for v in c): raise ValueError('Foreign separator variable')
        active = inputs(i, buckets, children, messages, counts); v = order[i]
        # Independently scan all pivot-containing parents. Every cross-pair is
        # checked, so a missing resolvent cannot authorize an overbroad relation.
        expected = {c for c in active if v not in c and -v not in c}
        for left in active:
            counts['clause_verify_left_literal_charge'] += len(left)
            if v not in left: continue
            for right in active:
                counts['clause_verify_right_literal_charge'] += len(right)
                if -v not in right: continue
                counts['clause_checked_resolution_pairs'] += 1
                c = (set(left)-{v}) | (set(right)-{-v})
                counts['clause_verify_resolvent_literal_charge'] += len(left)+len(right)
                if not any(-l in c for l in c): expected.add(tuple(sorted(c)))
        expected = [()] if () in expected else sorted(expected)
        if rows != [list(c) for c in expected]: raise ValueError('Inexact or noncanonical clause message')
        messages.append(expected); empty |= () in expected
    if empty: return dict(answer=False, model=None)
    if len(messages) != len(order): return dict(answer=None, model=None)
    selected = {}
    for i in reversed(range(len(order))):
        active = inputs(i, buckets, children, messages, counts)
        for value in (False, True):
            selected[order[i]] = value
            counts['clause_reconstruction_literal_charge'] += sum(map(len, active))
            if all(any(selected[abs(l)] == (l > 0) for l in c) for c in active): break
        else: raise ValueError('Nonextendible separator assignment')
    names = sorted({abs(v) for c in source for v in c})
    model = dict(format=prior.witness.FORMAT,names=names,values=[selected.get(v,False) for v in names])
    return prior.witness.check(source, model, counts)


def discover(source, counts=None, *, work_limit=WORK_LIMIT, pair_limit=PAIR_LIMIT,
             message_limit=MESSAGE_LIMIT, order_limit=ORDER_LIMIT):
    counts = Counter() if counts is None else counts
    for value in (work_limit,pair_limit,message_limit,order_limit):
        if type(value) is not int or value < 0: raise ValueError('Invalid limit')
    clauses, graph = prior.layout(source, counts)
    diag = dict(syntax_covered=True,normalized_clauses=len(clauses),active_variables=len(graph),edges=sum(map(len,graph.values()))//2)
    if () in clauses:
        diag['reason'] = 'empty-clause'
        return dict(format=FORMAT,empty=True,order=[],messages=[]), diag
    order = prior.prior.min_fill(graph, counts, order_limit)
    if order is None:
        diag.update(reason='order-limit',answer=None); return None, diag
    separators, children, buckets = prior.prepare(clauses, graph, order, counts)
    proof = dict(format=FORMAT,empty=False,order=order,messages=[])
    messages = []; work = 0; storage = 0; reason = 'complete'
    for i,v in enumerate(order):
        active = inputs(i, buckets, children, messages, counts)
        parts = partition(active, v, counts); positive,negative,neutral = parts
        pairs = len(positive)*len(negative)
        output_bound = sum(1+len(c) for c in neutral) + pairs + len(negative)*sum(map(len,positive)) + len(positive)*sum(map(len,negative))
        charge = sum(1+len(c) for c in active) + output_bound
        if pairs > pair_limit: reason = 'pair-limit'; break
        if work+charge > work_limit: reason = 'work-limit'; break
        if storage+output_bound > message_limit: reason = 'message-limit'; break
        work += charge; counts['clause_reserved_work'] += charge
        rows = project(parts, counts); messages.append(rows); proof['messages'].append([list(c) for c in rows])
        storage += sum(1+len(c) for c in rows)
        if () in rows: reason = 'empty-message'; break
    result = check(source,proof,counts)
    diag.update(reason=reason,answer=result['answer'],maximum_separator_size=max(map(len,separators),default=0),
        reserved_work=work,retained_clause_units=storage,completed_messages=len(messages),
        retained_clauses=sum(map(len,messages)),retained_literals=sum(len(c) for m in messages for c in m),
        completed_owned_clauses=sum(map(len,buckets[:len(messages)])))
    return proof,diag
