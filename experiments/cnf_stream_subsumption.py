"""Extend a checked mixed prefix with streamed, subsumed clause projections."""
from bisect import bisect_left
from collections import Counter
from itertools import chain

from experiments import cnf_storage_separator as base
from experiments import cnf_lazy_separator as lazy

FORMAT = 'cnf-stream-subsumption-v1'
SHORT = 3
MAX_WITNESSES = 32
LOOKUP_LIMIT = 2_000_000


def inputs(index, pivot, buckets, children, messages, available):
    """Partition references to clauses already in the plan or the prefix."""
    groups = [buckets[index]]
    if 1 + len(children[index]) > available:
        return None, 'index-space'
    for child in children[index]:
        msg = messages[child]
        if msg['kind'] != 'clause':
            return None, 'table-interface'
        groups.append(msg['data'])
    entries = sum(map(len, groups))
    # One slot per clause reference, group references, and witness references.
    index_space = entries + len(groups) + MAX_WITNESSES + 3 * (1 + len(messages))
    if index_space > available:
        return None, 'index-space'
    pos, neg, neutral, short = [], [], [], []
    max_width = 0
    for row in chain.from_iterable(groups):
        max_width = max(max_width, len(row))
        if pivot in row:
            pos.append(row)
        elif -pivot in row:
            neg.append(row)
        else:
            neutral.append(row)
            if 0 < len(row) <= SHORT and len(short) < MAX_WITNESSES:
                short.append(row)
    # Two input-widths bound a union. Allow its set, sorted scratch, candidate
    # row and a temporary row during transfer, in literal/reference units.
    auxiliary = index_space + 16 * (1 + max_width)
    if auxiliary > available:
        return None, 'scratch-space'
    pairs = len(pos) * len(neg)
    tail_units = (len(neg)*sum(len(c)-1 for c in pos) +
                  len(pos)*sum(len(c)-1 for c in neg))
    input_units = entries + sum(map(len, chain(pos, neg, neutral)))
    work = input_units + pairs + tail_units + sum(1+len(c) for c in neutral)
    empty = any(not c for c in neutral) or (any(len(c)==1 for c in pos) and any(len(c)==1 for c in neg))
    return (pos, neg, neutral, short, auxiliary, pairs, work, empty), None


def generated(parts, pivot, counts):
    pos, neg, neutral, _, _, _, _, empty = parts
    if empty:
        yield ()
        return
    for row in neutral:
        counts['neutral_visits'] += 1
        yield tuple(row)
    for left in pos:
        for right in neg:
            counts['pair_visits'] += 1
            counts['pair_literals'] += len(left) + len(right)
            literals = set(left).union(right)
            literals.difference_update((pivot, -pivot))
            if any(-v in literals for v in literals):
                counts['tautologies'] += 1
            else:
                yield tuple(sorted(literals))


def build(parts, pivot, available, counts, lookup_limit):
    witnesses, auxiliary = parts[3:5]
    held = 0
    output = set()
    peak = auxiliary
    for row in generated(parts, pivot, counts):
        if row in output:
            continue
        if len(row) > SHORT:
            literals = set(row)
            covered = False
            for witness in witnesses:
                debit = 1 + len(witness)
                if counts['lookup_units'] + debit > lookup_limit:
                    return None, peak, 'lookup-limit'
                counts['lookup_units'] += debit
                if all(v in literals for v in witness):
                    counts['omitted_occurrences'] += 1
                    covered = True
                    break
            if covered:
                continue
        units = 1 + len(row)
        # Reserve one additional slot per distinct clause for sort or verifier
        # marks. Payload storage itself uses one unit plus its literal count.
        charge = auxiliary + held + units + len(output) + 1
        if charge > available:
            return None, peak, 'output-space'
        held += units
        output.add(row)
        peak = max(peak, charge)
    data = []
    while output:
        data.append(list(output.pop()))
    data.sort()
    return data, peak, None


def verify_message(parts, pivot, data, scope, available, counts, lookup_limit):
    """Every submitted row must originate, every absent row must be implied."""
    if type(data) is not list:
        raise ValueError('Invalid suffix relation')
    previous = None
    units = parts[4] + len(data)
    for row in data:
        if type(row) is not list or any(type(v) is not int or abs(v) not in scope for v in row):
            raise ValueError('Invalid separator literals')
        if (len(row) > len(scope) or row != sorted(set(row)) or
                any(-v in row for v in row) or (previous is not None and previous >= row)):
            raise ValueError('Noncanonical suffix row')
        units += 1 + len(row)
        previous = row
    if units > available:
        raise ValueError('Suffix workspace exceeded')
    seen = bytearray(len(data))
    # The checker accepts an omitted candidate only if a retained short clause
    # covers it. Recompute witnesses from upstream clauses and require *each*
    # to occur in the submitted output (except in canonical empty projection).
    witnesses = [] if parts[-1] else parts[3]
    for w in witnesses:
        candidate = list(w)
        j = bisect_left(data, candidate)
        if j == len(data) or data[j] != candidate:
            raise ValueError('Missing subsumption witness')
    for candidate in generated(parts, pivot, counts):
        row = list(candidate)
        j = bisect_left(data, row)
        if j < len(data) and data[j] == row:
            seen[j] = 1
            continue
        if len(row) <= SHORT:
            raise ValueError('Missing short clause')
        values = set(row)
        for witness in witnesses:
            debit = 1 + len(witness)
            if counts['lookup_units'] + debit > lookup_limit:
                raise ValueError('Verification lookup limit')
            counts['lookup_units'] += debit
            if all(v in values for v in witness):
                break
        else:
            raise ValueError('Uncovered generated clause')
    if not all(seen):
        raise ValueError('Unjustified submitted clause')
    return units


def check(source, proof, counts=None, *, message_limit=lazy.MESSAGE_LIMIT, lookup_limit=LOOKUP_LIMIT,
          pair_limit=lazy.PAIR_LIMIT, work_limit=lazy.WORK_LIMIT):
    if any(type(v) is not int or v < 0 for v in (message_limit, lookup_limit, pair_limit, work_limit)):
        raise ValueError('Invalid checker limit')
    if counts is None:
        counts = Counter()
    if type(proof) is not dict or set(proof) != {'format','prefix','suffix'} or proof['format'] != FORMAT:
        raise ValueError('Invalid stream proof')
    prefix, suffix = proof['prefix'], proof['suffix']
    if type(suffix) is not list:
        raise ValueError('Invalid suffix')
    result = base.mixed.check(source, prefix, counts)
    if not suffix:
        return result
    if result['answer'] is not None:
        raise ValueError('Extension after verdict')
    order = prefix['order']
    messages = list(prefix['messages'])
    if len(messages) + len(suffix) > len(order):
        raise ValueError('Suffix beyond plan')
    clauses, graph = base.boolean.layout(source, counts)
    seps, children, buckets = base.boolean.prepare(clauses, graph, order, counts)
    stored = sum(1 + len(c) for m in messages if m['kind']=='clause' for c in m['data'])
    suffix_work = 0
    for step, data in enumerate(suffix):
        i = len(messages)
        parts, error = inputs(i, order[i], buckets, children, messages, message_limit-stored)
        if error:
            raise ValueError(error)
        suffix_work += parts[6]
        if parts[5] > pair_limit or suffix_work > work_limit:
            raise ValueError('Suffix pair/work limit')
        used = verify_message(parts, order[i], data, seps[i], message_limit-stored, counts, lookup_limit)
        del parts
        counts['verify_peak_logical_units'] = max(counts['verify_peak_logical_units'], stored + used)
        stored += sum(1 + len(c) for c in data)
        messages.append(dict(kind='clause', data=data))
        if [] in data:
            if step + 1 != len(suffix):
                raise ValueError('Extension after contradiction')
            return dict(answer=False, model=None)
    if len(messages) < len(order):
        return dict(answer=None, model=None)
    relations = [set(map(tuple, m['data'])) if m['kind']=='table' else None for m in messages]
    assignment = {}
    for i in reversed(range(len(order))):
        for value in (False, True):
            if base.mixed.holds(i, value, assignment, order, buckets, children, seps, messages, relations, counts):
                break
        else:
            raise ValueError('No model extension')
    names = sorted({abs(v) for c in source for v in c})
    witness = base.boolean.witness
    return witness.check(source, dict(format=witness.FORMAT, names=names,
                         values=[assignment.get(v, False) for v in names]), counts)


def discover(source, *, lookup_limit=LOOKUP_LIMIT, **caps):
    if type(lookup_limit) is not int or lookup_limit < 0:
        raise ValueError('Invalid lookup limit')
    prefix, prior = base.discover(source, **caps)
    if prefix is None:
        return None, dict(reason=prior['reason'], attempts=[])
    proof = dict(format=FORMAT, prefix=prefix, suffix=[])
    if prior['reason'] != 'actual-storage-limit':
        return proof, dict(reason=prior['reason'], attempts=[])
    counts = Counter()
    planning = Counter()
    order = prefix['order']
    messages = list(prefix['messages'])
    clauses, graph = base.boolean.layout(source, planning)
    seps, children, buckets = base.boolean.prepare(clauses, graph, order, planning)
    stored = prior['spent']['storage']
    work = prior['spent']['work']
    capacity = caps.get('message_limit', lazy.MESSAGE_LIMIT)
    attempts = []
    reason = 'complete'
    for i in range(len(messages), len(order)):
        parts, reason = inputs(i, order[i], buckets, children, messages, capacity-stored)
        if reason:
            attempts.append(dict(index=i, reason=reason))
            break
        pairs, debit = parts[5:7]
        record = dict(index=i, pairs=pairs, work_bound=debit, work_spent_before=work,
                      stored_before=stored, auxiliary=parts[4], short_witnesses=len(parts[3]))
        attempts.append(record)
        if pairs > caps.get('pair_limit', lazy.PAIR_LIMIT) or work + debit > caps.get('work_limit', lazy.WORK_LIMIT):
            reason = 'pair-or-work-limit'
            record['reason'] = reason
            break
        work += debit
        data, peak, error = build(parts, order[i], capacity-stored, counts, lookup_limit)
        del parts
        record.update(peak_units=stored+peak, reason=error or 'accepted')
        if error:
            reason = error
            break
        stored += sum(1 + len(row) for row in data)
        record['stored_after'] = stored
        proof['suffix'].append(data)
        messages.append(dict(kind='clause', data=data))
        if [] in data:
            reason = 'empty-message'
            break
    return proof, dict(reason=reason or 'complete', attempts=attempts, work_spent=work,
                       planning=dict(planning), counts=dict(counts))
