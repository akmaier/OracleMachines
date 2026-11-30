"""Source-checked elimination with one shared pair of restricted CNFs."""
from collections import Counter
from itertools import product

from experiments import cnf_local_order as local

base = local.base
FORMAT = 'cnf-conditioned-projection-v1'
FALSE_BRANCH, TRUE_BRANCH, BOTH = 1, 2, 3


def checked_cut(source, prefix):
    if base.mixed.check(source, prefix)['answer'] is not None:
        raise ValueError('Expected a nondeciding prefix')
    if any(m['kind'] != 'clause' for m in prefix['messages']):
        raise ValueError('Expected a clause prefix')
    return len(prefix['messages'])


def validate_plan(prefix, cut, pivots):
    if (type(pivots) is not list or any(type(v) is not int for v in pivots)
            or len(set(pivots)) != len(pivots)
            or not set(pivots) <= set(prefix['order'][cut:])):
        raise ValueError('Invalid remaining pivots')


def specialize(rows, selector):
    bank = {}
    for row in rows:
        if selector is None:
            tail, mask = row, BOTH
        elif selector in row:
            tail, mask = tuple(v for v in row if v != selector), FALSE_BRANCH
        elif -selector in row:
            tail, mask = tuple(v for v in row if v != -selector), TRUE_BRANCH
        else:
            tail, mask = row, BOTH
        bank[tail] = bank.get(tail, 0) | mask
    return bank


def groups(bank, pivot):
    positive = {m: [] for m in (1, 2, 3)}
    negative = {m: [] for m in (1, 2, 3)}
    neutral = {}
    for row, mask in bank.items():
        if pivot in row:
            positive[mask].append(tuple(v for v in row if v != pivot))
        elif -pivot in row:
            negative[mask].append(tuple(v for v in row if v != -pivot))
        else:
            neutral[row] = mask
    return neutral, [(a & b, left, right) for a, left in positive.items()
                     for b, right in negative.items() if a & b and left and right]


def payload(bank, split):
    return sum(1 + int(split) + len(row) for row in bank)


def step(bank, pivot, available, pair_limit, work_left, scan, split):
    neutral, compatible = groups(bank, pivot)
    pairs = work = shared_pairs = 0
    for mask, left, right in compatible:
        n = len(left) * len(right)
        pairs += n
        if split and mask == BOTH:
            shared_pairs += n
        work += (1 + int(split))*n + len(right)*sum(map(len, left)) + len(left)*sum(map(len, right))
    diag = dict(pivot=pivot, pairs=pairs, shared_pairs=shared_pairs, scan=scan,
                work_bound=scan + work, spent=scan, visited=0, additional_units=0)
    if pairs > pair_limit or scan + work > work_left:
        return None, None, dict(diag, stop='pair-or-work')
    diag['spent'] += work
    added = {}
    units = 1  # pivot identifying this update
    if units > available:
        return None, None, dict(diag, stop='storage')
    for mask, left, right in compatible:
        for a, b in product(left, right):
            diag['visited'] += 1
            combined = set(a).union(b)
            if any(-v in combined for v in combined):
                continue
            row = tuple(sorted(combined))
            missing = mask & ~neutral.get(row, 0)
            if missing:
                if row not in added:
                    units += 1 + int(split) + len(row)
                    if units > available:
                        return None, None, dict(diag, stop='storage', first_overflow=units)
                added[row] = added.get(row, 0) | missing
    for row, bits in added.items():
        neutral[row] = neutral.get(row, 0) | bits
    delta = [[added[row], *row] for row in sorted(added)]
    return neutral, delta, dict(diag, additional_units=units)


def build(source, prefix, pivots, *, split=True, pair_limit=base.lazy.PAIR_LIMIT,
          work_limit=base.lazy.WORK_LIMIT, storage_limit=base.lazy.MESSAGE_LIMIT):
    """Acquire a prefix of a proposed plan. Source and Python workspace are outside payload units."""
    if type(split) is not bool or any(type(v) is not int or v < 0 for v in
                                      (pair_limit, work_limit, storage_limit)):
        raise ValueError('Invalid acquisition limits')
    cut = checked_cut(source, prefix)
    validate_plan(prefix, cut, pivots)
    if split and not pivots:
        raise ValueError('Missing conditioning variable')
    counts = Counter()
    roots, work, stored, inherited_pairs = local.initial_frontier(
        source, prefix['order'], prefix['messages'], counts)
    selector = pivots[0] if split else None
    incoming = {tuple(row) for factor in roots for row in factor.rows}
    scan = sum(f.units for f in roots) + sum(1 + len(row) for row in incoming)
    bank = specialize(incoming, selector)
    owned = payload(bank, split) + 1 + int(split)  # mode and optional selector
    diag = dict(prefix_work=work, prefix_units=stored, setup_scan=scan, setup_units=owned,
                setup_common=sum(m == BOTH for m in bank.values()), trace=[], counts=dict(counts))
    work += scan
    stored += owned
    if stored > storage_limit or work > work_limit or inherited_pairs > pair_limit:
        return None, dict(diag, stop='setup', completed=0, work=work, stored=stored)
    proof = dict(format=FORMAT, selector=selector, steps=[])
    stop = 'plan-complete'
    for pivot in pivots[int(split):]:
        scan = payload(bank, split)
        if scan > work_limit - work:
            stop = 'scan-budget'
            break
        projected, delta, report = step(bank, pivot, storage_limit-stored, pair_limit,
                                        work_limit-work, scan, split)
        work += report['spent']
        diag['trace'].append(report)
        if projected is None:
            stop = report['stop']
            break
        bank = projected
        stored += report['additional_units']
        proof['steps'].append(dict(pivot=pivot, adds=delta))
    return proof, dict(diag, stop=stop, completed=int(split)+len(proof['steps']),
                       work=work, stored=stored, residual_units=payload(bank, split),
                       common_rows=sum(mask == BOTH for mask in bank.values()),
                       residual_rows=len(bank))


def owned_residual(source, prefix, cut):
    """Take unread source buckets and messages with a first parent beyond the cut."""
    counts = Counter()
    clauses, graph = base.boolean.layout(source, counts)
    seps, children, buckets = base.boolean.prepare(clauses, graph, prefix['order'], counts)
    residual = {c for bucket in buckets[cut:] for c in bucket}
    for group in children[cut:]:
        for child in group:
            if child < cut:
                residual.update(map(tuple, prefix['messages'][child]['data']))
    return residual, (seps, children, buckets)


def branch_residual(rows, selector, value):
    if selector is None:
        return set(rows)
    literal = selector if value else -selector
    return {tuple(v for v in row if v != -literal) for row in rows if literal not in row}


def verify_branch(active, pivot, adds):
    positive = [set(c) - {pivot} for c in active if pivot in c]
    negative = [set(c) - {-pivot} for c in active if -pivot in c]
    neutral = {c for c in active if pivot not in c and -pivot not in c}
    expected = set()
    for a, b in product(positive, negative):
        resolvent = a | b
        if all(-v not in resolvent for v in resolvent):
            expected.add(tuple(sorted(resolvent)))
    if expected - neutral != adds:
        raise ValueError('Inexact branch delta')
    return neutral | adds


def lift(source, prefix, layout, selector, value, history):
    assignment = {abs(v): False for clause in source for v in clause}
    if selector is not None:
        assignment[selector] = value
    for pivot, active in reversed(history):
        for bit in (False, True):
            assignment[pivot] = bit
            if all(any(assignment[abs(v)] == (v > 0) for v in c) for c in active):
                break
        else:
            raise ValueError('No branch lift')
    seps, children, buckets = layout
    counts = Counter()
    for i in reversed(range(len(prefix['messages']))):
        if not any(base.mixed.holds(i, bit, assignment, prefix['order'], buckets, children,
                                    seps, prefix['messages'], (), counts) for bit in (False, True)):
            raise ValueError('No prefix lift')
    witness = base.boolean.witness
    names = sorted(assignment)
    return witness.check(source, dict(format=witness.FORMAT, names=names,
                                      values=[assignment[v] for v in names]), counts)


def check(source, prefix, proof):
    """Return the checked verdict and the two exact residual CNFs in False/True order."""
    cut = checked_cut(source, prefix)
    if (type(proof) is not dict or set(proof) != {'format', 'selector', 'steps'}
            or proof['format'] != FORMAT or type(proof['steps']) is not list):
        raise ValueError('Invalid conditioned projection')
    selector = proof['selector']
    pivots = [] if selector is None else [selector]
    for item in proof['steps']:
        if type(item) is not dict or set(item) != {'pivot', 'adds'} or type(item['adds']) is not list:
            raise ValueError('Invalid projection step')
        pivots.append(item['pivot'])
    validate_plan(prefix, cut, pivots)
    rows, layout = owned_residual(source, prefix, cut)
    values = (False, True) if selector is not None else (False,)
    branches = [branch_residual(rows, selector, bit) for bit in values]
    histories = [[], []]
    for item in proof['steps']:
        adds = [set() for _ in values]
        previous = None
        for entry in item['adds']:
            if (type(entry) is not list or not entry or type(entry[0]) is not int
                    or entry[0] not in (1, 2, 3) or any(type(v) is not int or not v for v in entry[1:])):
                raise ValueError('Invalid branch clause')
            row = tuple(entry[1:])
            if previous is not None and row <= previous:
                raise ValueError('Noncanonical delta order')
            previous = row
            if selector is None and entry[0] != BOTH:
                raise ValueError('Branch tag in unsplit projection')
            for i in range(len(values)):
                if entry[0] & (1 << i):
                    adds[i].add(row)
        for i, active in enumerate(branches):
            histories[i].append((item['pivot'], active))
            branches[i] = verify_branch(active, item['pivot'], adds[i])
    if selector is None:
        branches.append(branches[0])
    for i, branch in enumerate(branches):
        if not branch:
            return lift(source, prefix, layout, selector, bool(i), histories[i]), branches
    return dict(answer=False if all(() in branch for branch in branches) else None, model=None), branches
