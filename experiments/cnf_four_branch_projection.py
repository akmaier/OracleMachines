"""Two fixed selectors, with exact branch membership and reusable resolution prefixes."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import product

from experiments import cnf_conditioned_projection as prior

FORMAT = 'cnf-four-branch-projection-v1'
WORLDS = tuple(product((False, True), repeat=2))
ALL = 15
ROW_OVERHEAD = 3  # header and two 2-bit mask units, relative to the one-selector ledger
HEADER = 7        # mode, two selector variables and four branch descriptors


@dataclass
class State:
    bank: dict
    work: int
    stored: int
    live: int


@dataclass(frozen=True)
class Limits:
    pairs: int = prior.base.lazy.PAIR_LIMIT
    work: int = prior.base.lazy.WORK_LIMIT
    storage: int = prior.base.lazy.MESSAGE_LIMIT

    def __post_init__(self):
        if any(type(x) is not int or x < 0 for x in (self.pairs, self.work, self.storage)):
            raise ValueError('Invalid projection limit')


def specialize(rows, selectors):
    a, b = selectors
    false_in = {a: 0b0011, -a: 0b1100, b: 0b0101, -b: 0b1010}
    bank = {}
    for row in rows:
        mask = ALL
        tail = []
        for v in row:
            if v in false_in:
                mask &= false_in[v]
            else:
                tail.append(v)
        if mask:
            clause = tuple(tail)
            bank[clause] = bank.get(clause, 0) | mask
    return bank


def payload(bank):
    return sum(ROW_OVERHEAD + len(row) for row in bank)


def root(source, prefix, selectors, limits):
    cut = prior.checked_cut(source, prefix)
    prior.validate_plan(prefix, cut, selectors)
    if len(selectors) != 2:
        raise ValueError('Expected two selectors')
    counts = Counter()
    factors, work, stored, inherited_pairs = prior.local.initial_frontier(
        source, prefix['order'], prefix['messages'], counts)
    incoming = {tuple(c) for f in factors for c in f.rows}
    bank = specialize(incoming, selectors)
    live = payload(bank)
    scan = sum(f.units for f in factors) + sum(1 + len(c) for c in incoming)
    diag = dict(prefix_work=work, prefix_units=stored, setup_scan=scan, setup_units=live+HEADER,
                root_rows=len(bank), all_branch_rows=sum(m == ALL for m in bank.values()))
    state = State(bank, work+scan, stored+live+HEADER, live)
    if state.work > limits.work or state.stored > limits.storage or inherited_pairs > limits.pairs:
        return None, diag
    return state, diag


def advance(state, pivot, limits):
    """Return a new certified-step candidate. Sibling attempts can reuse the incoming state."""
    if state.work + state.live > limits.work:
        return None, None, dict(pivot=pivot, spent=0, stop='scan-budget')
    neutral = {}
    positive, negative = defaultdict(list), defaultdict(list)
    removed_units = 0
    for row, mask in state.bank.items():
        if pivot in row:
            positive[mask].append(tuple(v for v in row if v != pivot))
        elif -pivot in row:
            negative[mask].append(tuple(v for v in row if v != -pivot))
        else:
            neutral[row] = mask
            continue
        removed_units += ROW_OVERHEAD + len(row)

    planning = state.live + len(positive)*len(negative)
    if state.work + planning > limits.work:
        return None, None, dict(pivot=pivot, spent=state.live, planning=planning, stop='group-budget')
    lengths_pos = {m:sum(map(len, rows)) for m,rows in positive.items()}
    lengths_neg = {m:sum(map(len, rows)) for m,rows in negative.items()}
    compatible = []
    pairs = branch_pairs = 0
    bound = planning
    for a, left in positive.items():
        for b, right in negative.items():
            mask = a & b
            if mask:
                n = len(left)*len(right)
                pairs += n
                branch_pairs += n * mask.bit_count()
                bound += ROW_OVERHEAD*n + len(right)*lengths_pos[a] + len(left)*lengths_neg[b]
                compatible.append((mask, left, right))
    report = dict(pivot=pivot, pairs=pairs, branch_pairs=branch_pairs, work_bound=bound,
                  planning=planning, spent=planning, visited=0)
    if pairs > limits.pairs or state.work + bound > limits.work:
        return None, None, dict(report, stop='pair-or-work')
    report['spent'] = bound
    units = 1
    if state.stored + units > limits.storage:
        return None, None, dict(report, stop='storage', first_overflow=units)
    adds = {}
    fresh_units = 0
    for mask, left, right in compatible:
        for a, b in product(left, right):
            report['visited'] += 1
            clause = set(a).union(b)
            if any(-v in clause for v in clause):
                continue
            row = tuple(sorted(clause))
            missing = mask & ~neutral.get(row, 0)
            if missing:
                if row not in adds:
                    size = ROW_OVERHEAD + len(row)
                    units += size
                    if state.stored + units > limits.storage:
                        return None, None, dict(report, stop='storage', first_overflow=units)
                    if row not in neutral:
                        fresh_units += size
                adds[row] = adds.get(row, 0) | missing
    for row, mask in adds.items():
        neutral[row] = neutral.get(row, 0) | mask
    delta = dict(pivot=pivot, adds=[[adds[c], *c] for c in sorted(adds)])
    new = State(neutral, state.work+bound, state.stored+units, state.live-removed_units+fresh_units)
    return new, delta, dict(report, additional_units=units)


def build(source, prefix, plan, limits=Limits()):
    prior.validate_plan(prefix, len(prefix['messages']), plan)
    selectors = plan[:2]
    state, diag = root(source, prefix, selectors, limits)
    if state is None:
        return None, dict(diag, stop='setup', completed=0)
    proof = dict(format=FORMAT, selectors=selectors, steps=[])
    trace = []
    stop = 'plan-complete'
    spent = state.work
    for pivot in plan[2:]:
        child, step, attempt = advance(state, pivot, limits)
        trace.append(attempt)
        spent += attempt['spent']
        if child is None:
            stop = attempt['stop']
            break
        state = child
        proof['steps'].append(step)
    return proof, dict(diag, completed=2+len(proof['steps']), trace=trace, work=spent,
                       stored=state.stored, live=state.live, stop=stop)


def check(source, prefix, proof):
    """Rebuild each cofactor and check every claimed delta against ordinary resolution."""
    cut = prior.checked_cut(source, prefix)
    if (type(proof) is not dict or set(proof) != {'format','selectors','steps'}
            or proof['format'] != FORMAT or type(proof['selectors']) is not list
            or len(proof['selectors']) != 2 or type(proof['steps']) is not list):
        raise ValueError('Invalid four-branch proof')
    selectors = proof['selectors']
    plan = list(selectors)
    for step in proof['steps']:
        if type(step) is not dict or set(step) != {'pivot','adds'} or type(step['adds']) is not list:
            raise ValueError('Invalid delta schema')
        plan.append(step['pivot'])
    prior.validate_plan(prefix, cut, plan)
    rows, layout = prior.owned_residual(source, prefix, cut)
    branches = []
    for x,y in WORLDS:
        left = prior.branch_residual(rows, selectors[0], x)
        branches.append(prior.branch_residual(left, selectors[1], y))
    histories = [[] for _ in WORLDS]
    for step in proof['steps']:
        adds = [set() for _ in WORLDS]
        previous = None
        for entry in step['adds']:
            if (type(entry) is not list or not entry or type(entry[0]) is not int
                    or not 1 <= entry[0] <= ALL or any(type(v) is not int or not v for v in entry[1:])):
                raise ValueError('Invalid four-branch clause')
            row = tuple(entry[1:])
            if previous is not None and row <= previous:
                raise ValueError('Noncanonical clause order')
            previous = row
            for i, changes in enumerate(adds):
                if entry[0] & (1 << i):
                    changes.add(row)
        for i, active in enumerate(branches):
            histories[i].append((step['pivot'], active))
            branches[i] = prior.verify_branch(active, step['pivot'], adds[i])
    for i, residual in enumerate(branches):
        if not residual:
            # Reverse lifting restores the cofactor choices after its resolution pivots.
            fixed = [(v, [(v if bit else -v,)]) for v, bit in zip(selectors, WORLDS[i], strict=True)]
            result = prior.lift(source, prefix, layout, None, None, fixed + histories[i])
            return result, branches
    return dict(answer=False if all(() in r for r in branches) else None, model=None), branches
