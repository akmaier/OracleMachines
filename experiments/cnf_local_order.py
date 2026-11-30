"""Reorder a bounded window after a checked clause prefix, reusing factor statistics."""
from collections import Counter
from dataclasses import dataclass
from math import factorial

from experiments import cnf_storage_separator as base
from experiments import cnf_stream_subsumption as stream

WINDOW = 8
REWIND = 2
SELECTION_LIMIT = 2_000_000


@dataclass
class Factor:
    scope: frozenset
    rows: list
    units: int
    # Signed pivot -> (occurrences, sum of tail lengths).
    profile: dict


def factor(scope, rows, counts):
    profile = {}
    units = 0
    for row in rows:
        units += 1 + len(row)
        for lit in row:
            n, tails = profile.get(lit, (0, 0))
            profile[lit] = n + 1, tails + len(row) - 1
    counts['indexed_clause_units'] += units
    counts['profile_entries_built'] += len(profile)
    return Factor(frozenset(scope), rows, units, profile)


def score(factors, v):
    units = pos = neg = pt = nt = 0
    for f in factors:
        if v in f.scope:
            units += f.units
            p, t = f.profile.get(v, (0, 0))
            n, u = f.profile.get(-v, (0, 0))
            pos += p
            neg += n
            pt += t
            nt += u
    neutral = units - (pt + nt + 2 * (pos + neg))
    pairs = pos * neg
    output = neutral + pairs + neg * pt + pos * nt
    return pairs, units + output


def bucket(factors, pivot, counts):
    selected = [f for f in factors if pivot in f.scope]
    untouched = [f for f in factors if pivot not in f.scope]
    scope = frozenset().union(*(f.scope for f in selected)) - {pivot}
    counts['materialized_input_units'] += sum(f.units for f in selected)
    active = sorted({tuple(c) for f in selected for c in f.rows})
    parts, pairs, bound, work = base.mixed.estimates(active, pivot, counts)
    return untouched, scope, parts, pairs, bound, work


def initial_frontier(source, original, messages, counts):
    """Rebuild scopes, factor profiles, and the cost of the shared prefix."""
    clauses, graph = base.boolean.layout(source, counts)
    original_scopes, _, _ = base.boolean.prepare(clauses, graph, original, counts)
    factors = [factor(map(abs, c), [c], counts) for c in clauses]
    spent = stored = max_pairs = 0
    for i, pivot in enumerate(original[:len(messages)]):
        factors, scope, _, pairs, _, debit = bucket(factors, pivot, counts)
        if scope != set(original_scopes[i]):
            raise AssertionError('Frontier and source separator disagree')
        rows = messages[i]['data']
        f = factor(scope, rows, counts)
        if scope:
            factors.append(f)
        spent += debit
        stored += f.units
        max_pairs = max(max_pairs, pairs)
    return factors, spent, stored, max_pairs


def retry(source, seed, *, window=WINDOW, rewind=REWIND, selection_limit=SELECTION_LIMIT,
          pair_limit=base.lazy.PAIR_LIMIT, work_limit=base.lazy.WORK_LIMIT,
          message_limit=base.lazy.MESSAGE_LIMIT):
    """Return an additional native mixed certificate and a charged attempt record.

    The seed is a stream certificate (or None for an order stop). A retry has
    a fresh budget including the projected work and retained storage of its
    shared prefix. Acquiring and checking the seed costs extra.
    """
    if (type(window) is not int or window < 1 or any(type(v) is not int or v < 0 for v in
            (rewind, selection_limit, pair_limit, work_limit, message_limit))):
        raise ValueError('Invalid order retry limit')
    if seed is None:
        return None, dict(reason='no-order')
    verdict = stream.check(source, seed)
    if verdict['answer'] is not None:
        return None, dict(reason='seed-decided')
    prefix = seed['prefix']
    cut = max(0, len(prefix['messages']) - rewind)
    messages = list(prefix['messages'][:cut])
    if any(m['kind'] != 'clause' for m in messages):
        return None, dict(reason='retained-table', cut=cut)
    counts = Counter()
    original = prefix['order']
    factors, spent, stored, max_pairs = initial_frontier(source, original, messages, counts)
    if spent > work_limit or stored > message_limit or max_pairs > pair_limit:
        return None, dict(reason='prefix-budget', cut=cut, work=spent, stored=stored,
                          max_pairs=max_pairs)

    shared = dict(length=cut, work=spent, stored=stored)
    order = list(original[:cut])
    remaining = list(original[cut:])
    steps = []
    reason = 'complete'
    while remaining:
        candidates = remaining[:window]
        scans = len(candidates) * len(factors)
        if counts['candidate_scope_tests'] + scans > selection_limit:
            reason = 'selection-limit'
            break
        counts['candidate_scope_tests'] += scans
        scores = [score(factors, v) for v in candidates]

        def key(j):
            pairs, work = scores[j]
            return (pairs > pair_limit or spent + work > work_limit, work, j)

        j = min(range(len(candidates)), key=key)
        pivot = candidates[j]
        untouched, scope, parts, pairs, bound, debit = bucket(factors, pivot, counts)
        estimated_pairs, estimated_work = scores[j]
        if pairs > estimated_pairs or debit > estimated_work:
            raise AssertionError('Duplicate-inclusive score underestimated exact bound')
        step = dict(pivot=pivot, skipped=j, separator=len(scope), pairs=pairs, work=debit,
                    estimated_pairs=estimated_pairs, estimated_work=estimated_work,
                    output_bound=bound, stored_before=stored, work_before=spent)
        steps.append(step)
        if pairs > pair_limit or spent + debit > work_limit:
            reason = 'pair-or-work-limit'
            break
        spent += debit
        rows, projection = base.bounded_project(parts, message_limit - stored, counts)
        step['projection'] = projection
        if rows is None:
            reason = 'actual-storage-limit'
            break
        data = [list(row) for row in rows]
        f = factor(scope, data, counts)
        factors = untouched
        if scope:
            factors.append(f)
        stored += f.units
        messages.append(dict(kind='clause', data=data))
        order.append(pivot)
        remaining.pop(j)
        if [] in data:
            reason = 'empty-message'
            break

    proof = dict(format=base.mixed.FORMAT, empty=False, order=order + remaining, messages=messages)
    result = base.mixed.check(source, proof)
    reference = {v: i for i, v in enumerate(original)}
    done = set(order)
    first_missing = next((i for i, v in enumerate(original) if v not in done), len(original))
    diag = dict(reason=reason, answer=result['answer'], shared=shared, completed=len(order),
                original_prefix_completed=first_missing, work_spent=spent, stored=stored,
                steps=steps, counts=dict(counts), remaining_variables=len(remaining),
                remaining_factor_units=sum(f.units for f in factors), remaining_factors=len(factors),
                newly_eliminated_ranks=[reference[v] for v in order[cut:]])
    return proof, diag


def block_audit(source, seed, *, width=4, rewind=REWIND,
                pair_limit=base.lazy.PAIR_LIMIT, work_limit=base.lazy.WORK_LIMIT,
                message_limit=base.lazy.MESSAGE_LIMIT):
    """Enumerate orders of the same small pivot set, sharing each successful path."""
    if type(width) is not int or not 1 <= width <= 4 or type(rewind) is not int or rewind < 0:
        raise ValueError('Invalid audit block')
    if any(type(x) is not int or x < 0 for x in (pair_limit, work_limit, message_limit)):
        raise ValueError('Invalid audit budget')
    if seed is None or stream.check(source, seed)['answer'] is not None:
        return None
    prefix = seed['prefix']
    cut = max(0, len(prefix['messages']) - rewind)
    shared = prefix['messages'][:cut]
    if any(m['kind'] != 'clause' for m in shared):
        return None
    original = prefix['order']
    block = original[cut:cut + width]
    counts = Counter()
    factors, work, stored, max_pairs = initial_frontier(source, original, shared, counts)
    if work > work_limit or stored > message_limit or max_pairs > pair_limit:
        raise ValueError('Prefix exceeds audit budget')
    nodes = []
    totals = Counter()
    certificates = []

    def visit(factors, work, stored, path, extra):
        for pivot in block:
            if pivot in path:
                continue
            new_path = path + [pivot]
            untouched, scope, parts, pairs, _, debit = bucket(factors, pivot, counts)
            node = dict(path=new_path, pairs=pairs, work_bound=debit, work_before=work, stored_before=stored)
            nodes.append(node)
            multiplicity = factorial(len(block) - len(new_path))
            rows = None
            if pairs > pair_limit or work + debit > work_limit:
                node['stop'] = 'pair-or-work-limit'
            else:
                totals['total_attempt_work_debits'] += debit
                rows, info = base.bounded_project(parts, message_limit - stored, counts)
                totals['total_pairs_visited'] += info['pairs_visited']
                node['projection'] = info
                if rows is None:
                    node['stop'] = 'actual-storage-limit'
            if rows is None:
                totals[node['stop']] += multiplicity
                continue
            data = [list(c) for c in rows]
            f = factor(scope, data, counts)
            if scope:
                untouched.append(f)
            new_extra = extra + [dict(kind='clause', data=data)]
            remainder = [v for v in original[cut:] if v not in new_path]
            proof = dict(format=base.mixed.FORMAT, empty=False, order=original[:cut] + new_path + remainder,
                         messages=shared + new_extra)
            answer = base.mixed.check(source, proof)['answer']
            node.update(stored_after=stored + f.units, answer=answer)
            if answer is not None or len(new_path) == len(block):
                totals['covered_orders'] += multiplicity
                certificates.append((new_path, proof))
            else:
                visit(untouched, work + debit, stored + f.units, new_path, new_extra)

    visit(factors, work, stored, [], [])
    orders = factorial(len(block))
    assert sum(totals[k] for k in ('covered_orders','pair-or-work-limit','actual-storage-limit')) == orders
    return dict(cut=cut,block=block,orders=orders,totals=dict(totals),nodes=nodes,counts=dict(counts)), certificates
