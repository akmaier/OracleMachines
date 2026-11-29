"""Source-bound Boolean elimination for arbitrary valid CNFs.

Every normalized clause is assigned to a checked bag. Width, ordering limits
and table limits remain explicit; complete syntax coverage is not cheap SAT.
"""
from collections import Counter
from itertools import combinations, product
from experiments import cnf_choice_separator as prior
from experiments import cnf_choice_witness as witness

FORMAT = 'cnf-boolean-separator-v1'
STATE_LIMIT = prior.STATE_LIMIT
BAG_LIMIT = prior.BAG_LIMIT
ORDER_LIMIT = prior.ORDER_LIMIT


def layout(source, counts):
    clauses = witness.capacity.canonical(source, counts)
    if () in clauses: return clauses, {}
    graph = {v:set() for v in sorted({abs(v) for c in clauses for v in c})}
    for clause in clauses:
        for a,b in combinations(sorted(abs(v) for v in clause),2):
            counts['boolean_graph_pair_visits'] += 1
            graph[a].add(b); graph[b].add(a)
    return clauses, graph


def prepare(clauses, graph, order, counts):
    separators, children = prior.plan(graph, order, counts)
    rank = {v:i for i,v in enumerate(order)}; buckets = [[] for _ in order]
    for clause in clauses:
        if not clause: raise ValueError('Empty source clause requires the empty-clause certificate')
        i = min(rank[abs(v)] for v in clause)
        if not {abs(v) for v in clause} <= {order[i], *separators[i]}:
            raise ValueError('Source clause escapes its elimination bag')
        counts['boolean_bucket_clause_visits'] += 1
        buckets[i].append(clause)
    return separators, children, buckets


def local_ok(i, value, assignment, order, buckets, children, separators, relations, counts):
    counts['boolean_candidate_assignments'] += 1
    assignment[order[i]] = value
    for clause in buckets[i]:
        counts['boolean_clause_checks'] += 1
        satisfied = False
        for literal in clause:
            counts['boolean_literal_visits'] += 1
            if assignment[abs(literal)] == (literal > 0): satisfied = True; break
        if not satisfied: return False
    for child in children[i]:
        counts['boolean_message_lookups'] += 1
        if tuple(assignment[v] for v in separators[child]) not in relations[child]: return False
    return True


def make_table(i, order, separators, children, buckets, relations, counts):
    rows = []; sep = separators[i]
    for values in product((False,True), repeat=len(sep)):
        assignment = dict(zip(sep,values))
        if any(local_ok(i,value,assignment,order,buckets,children,separators,relations,counts) for value in (False,True)):
            rows.append(list(values))
    return rows


def check(source, proof, counts=None):
    counts = Counter() if counts is None else counts
    clauses, graph = layout(source, counts)
    if (type(proof) is not dict or set(proof) != {'format','empty','order','tables'}
            or proof['format'] != FORMAT or type(proof['empty']) is not bool):
        raise ValueError('Invalid Boolean separator certificate')
    if proof['empty']:
        if () not in clauses or proof['order'] != [] or proof['tables'] != []:
            raise ValueError('Missing source empty clause')
        return dict(answer=False,model=None)
    order = proof['order']; separators, children, buckets = prepare(clauses,graph,order,counts)
    tables = proof['tables']
    if type(tables) is not list or len(tables) > len(order): raise ValueError('Invalid message prefix')
    relations = []; empty = False
    for i,rows in enumerate(tables):
        if type(rows) is not list or any(type(row) is not list or any(type(v) is not bool for v in row) for row in rows):
            raise ValueError('Invalid Boolean relation rows')
        relation = {tuple(row) for row in rows}; expected = []; sep = separators[i]
        for values in product((False,True), repeat=len(sep)):
            assignment = dict(zip(sep,values))
            feasible = any(local_ok(i,value,assignment,order,buckets,children,separators,relations,counts) for value in (False,True))
            if feasible != (values in relation): raise ValueError('Inexact Boolean separator relation')
            if feasible: expected.append(list(values))
        if rows != expected: raise ValueError('Noncanonical or foreign Boolean relation rows')
        relations.append(relation); empty |= not rows
    if empty: return dict(answer=False,model=None)
    if len(tables) != len(order): return dict(answer=None,model=None)
    selected = {}
    for i in reversed(range(len(order))):
        selected[order[i]] = next(value for value in (False,True)
            if local_ok(i,value,selected,order,buckets,children,separators,relations,counts))
    names = sorted({abs(v) for c in source for v in c})
    proof_model = dict(format=witness.FORMAT,names=names,values=[selected.get(v,False) for v in names])
    return witness.check(source,proof_model,counts)


def discover(source, counts=None, *, state_limit=STATE_LIMIT, bag_limit=BAG_LIMIT, order_limit=ORDER_LIMIT):
    counts = Counter() if counts is None else counts
    for value in (state_limit,bag_limit,order_limit):
        if type(value) is not int or value < 0: raise ValueError('Invalid limit')
    clauses,graph = layout(source,counts)
    diag = dict(syntax_covered=True,normalized_clauses=len(clauses),active_variables=len(graph),edges=sum(map(len,graph.values()))//2)
    if () in clauses:
        diag['reason'] = 'empty-clause'
        return dict(format=FORMAT,empty=True,order=[],tables=[]),diag
    order = prior.min_fill(graph,counts,order_limit)
    if order is None:
        diag.update(reason='order-limit',answer=None); return None,diag
    separators,children,buckets = prepare(clauses,graph,order,counts)
    states = [1 << (1+len(sep)) for sep in separators]
    proof = dict(format=FORMAT,empty=False,order=order,tables=[])
    relations = []; reserved = 0; reason = 'complete'
    for i,charge in enumerate(states):
        if charge > bag_limit or reserved+charge > state_limit:
            reason = 'bag-limit' if charge > bag_limit else 'state-limit'; break
        reserved += charge; counts['boolean_reserved_states'] += charge
        rows = make_table(i,order,separators,children,buckets,relations,counts)
        proof['tables'].append(rows); relations.append({tuple(row) for row in rows})
        if not rows: reason = 'empty-message'; break
    result = check(source,proof,counts)
    diag.update(reason=reason,answer=result['answer'],maximum_separator_size=max(map(len,separators),default=0),
        maximum_bag_states=max(states,default=0),full_plan_states=sum(states),reserved_states=reserved,
        completed_messages=len(proof['tables']),retained_rows=sum(map(len,proof['tables'])),
        completed_owned_clauses=sum(len(bucket) for bucket in buckets[:len(proof['tables'])]))
    return proof,diag
