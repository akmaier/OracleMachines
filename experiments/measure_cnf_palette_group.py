"""Audit hidden group order, labeled order distance, and costs on signed CNFs."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations, permutations, product
from math import factorial
from pathlib import Path
from random import Random

from . import measure_cnf_palette_abelian as previous
from . import cnf_palette_group as ordered

prior = previous.prior
SCHEMES = ('explicit', 'abelian-table', 'group')
LIMIT_REACHED = prior.indexed.frontier.packed.LimitReached
POSITIVE = [(3, 'S3'), (4, 'S3'), (5, 'S3'), (4, 'D4'), (4, 'Klein')]
CONTROLS = ['one missing', 'one changed', 'twisted pair', 'Steiner loop']


def operation(kind):
    if kind == 'Klein':
        return [[a ^ b for b in range(4)] for a in range(4)]
    sides = {'S3': 3, 'D4': 4}[kind]
    # Compose actual permutations of a regular polygon, with identity first.
    actions = [tuple((shift + sign*i) % sides for i in range(sides))
               for sign in (1, -1) for shift in range(sides)]
    return [[actions.index(tuple(left[i] for i in right)) for right in actions]
            for left in actions]


def scope_rows(b, kind, rng):
    if kind == 'Steiner loop':
        return previous.negative_control(kind, rng)
    table = operation('S3' if kind in CONTROLS else kind)
    m = len(table)
    inverse = [row.index(0) for row in table]
    axes = rng.sample(range(b - 1), b - 1)
    rows = []
    for inputs in product(range(m), repeat=b - 1):
        output = 0
        for position, axis in enumerate(axes):
            output = table[output][inputs[axis]]
            if kind == 'twisted pair' and position == 1:
                # Swap a rotation of order 3 and a reflection of order 2.
                if output in (1, 3):
                    output = 4 - output
        if kind == 'one changed' and inputs == (1,) * (b-1):
            output = (output + 1) % m
        values = (*inputs, inverse[output])
        rows.append(tuple(i*m + x for i, x in enumerate(values)))
    rng.shuffle(rows)
    if kind == 'one missing':
        rows.pop()
    return rows


def signed_fixture(b, kind, seed):
    rng = Random(seed)
    rows = scope_rows(b, kind, rng)
    return previous.encode_signed_scopes(1 + max(map(max, rows)), rows, rng)


def order_trials(b, kind, *, samples=None):
    """Shuffle names, including the output shore, and check the recovered circular order."""
    table = operation(kind)
    m = len(table)
    rng = Random(51942 + b*m)
    # Construct one identity-product relation with known circular order for scoring.
    rows = []
    for inputs in product(range(m), repeat=b-1):
        acc = 0
        for x in inputs:
            acc = table[acc][x]
        values = (*inputs, table[acc].index(0))
        rows.append(tuple(i*m + x for i, x in enumerate(values)))
    axis_orders = list(permutations(range(b)))
    if samples is not None:
        axis_orders = rng.sample(axis_orders, samples)
    probes = Counter()
    proposals = set()
    for axis_order in axis_orders:
        # Assign the smallest b names in axis_order; all other names and all
        # baseline elements are independently shuffled. Only scoring sees the inverse.
        rest = iter(rng.sample(range(b, b*m), b*(m-1)))
        mapping = {}
        owner = {}
        for first, axis in enumerate(axis_order):
            names = [first, *(next(rest) for _ in range(m-1))]
            rng.shuffle(names)
            for x, name in enumerate(names):
                mapping[axis*m+x] = name
                owner[name] = axis
        hidden = [tuple(sorted(mapping[v] for v in row)) for row in rows]
        rng.shuffle(hidden)
        meter = prior.meter()
        names, law = ordered.recover(hidden, b, meter)
        # Compare actual regenerated scopes, including each recovered name binding.
        rank = {v: i % m for i, v in enumerate(names)}
        position = {v: i // m for i, v in enumerate(names)}
        for row in hidden:
            acc = 0
            for v in sorted(row, key=position.__getitem__):
                acc = law.add(acc, rank[v])
            if acc:
                raise AssertionError('incorrect recovered product')
        sequence = [owner[names[i*m]] for i in range(b)]
        if any(len({owner[v] for v in names[i*m:(i+1)*m]}) != 1 for i in range(b)):
            raise AssertionError('mixed shores')
        if kind != 'Klein':
            step = (sequence[1]-sequence[0]) % b
            if step not in (1,b-1) or any((y-x) % b != step for x,y in zip(sequence,sequence[1:])):
                raise AssertionError('wrong circular order')
        proposals.add(tuple(sequence))
        probes[meter.counts['compare_input_positions']] += 1
    return dict(arity=b, group=kind, trials=len(axis_orders), checked_rows_per_trial=len(rows),
                different_oriented_presentations=len(proposals), comparison_histogram=dict(sorted(probes.items())))


def order_distances(b, kind):
    """Enumerate every labeled word with fixed group coordinates and fixed output."""
    table = operation(kind)
    m = len(table)
    signatures = []
    if m > 8:
        raise ValueError('bit encoding uses one byte per cell')
    for axes in permutations(range(b-1)):
        mask = bytearray()
        for row in product(range(m), repeat=b-1):
            acc = 0
            for axis in axes:
                acc = table[acc][row[axis]]
            mask.append(1 << acc)
        signatures.append(int.from_bytes(mask, 'little'))
    distances = Counter((x ^ y).bit_count() // 2 for x, y in combinations(signatures, 2))
    commuting_pairs = sum(table[x][y] == table[y][x] for x, y in product(range(m), repeat=2))
    minimum = (m*m - commuting_pairs) * m**(b-3)
    if min(distances) != minimum or (minimum and len(set(signatures)) != factorial(b-1)):
        raise AssertionError('labeled order distance disagrees with bound')
    return dict(arity=b, group=kind, orders=len(signatures), distinct=len(set(signatures)),
                outputs=m**(b-1), commuting_pairs=commuting_pairs, distances=dict(sorted(distances.items())))


def subset_responses(b, kind):
    """Distinguish every possible first-shore product set by suffix color queries."""
    law = ordered.groups.GroupTable(operation(kind))
    m = law.order
    identity_only = [0] + [2] * (m-1)
    answers = set()
    for subset in range(1 << m):
        prefix = [0 if subset & (1 << x) else 1 for x in range(m)]
        observed = 0
        for x in range(m):
            last = [2] * m
            last[law.plus[x].index(0)] = 0
            if not law.point(prefix + identity_only * (b-2) + last, prior.meter()):
                observed |= 1 << x
        if observed != subset:
            raise AssertionError('continuations failed to identify the prefix')
        answers.add(observed)
    return dict(arity=b, group=kind, distinct_prefixes=len(answers), complete_colorings=m*len(answers))


def four_shore_splits(kind, seed):
    """Count distinct completion sets for each two-shore versus two-shore cut."""
    rows = scope_rows(4, kind, Random(seed))
    splits = []
    for pair in ((0,1), (0,2), (0,3)):
        other = [i for i in range(4) if i not in pair]
        fibers = {}
        for row in rows:
            left = tuple(row[i] for i in pair)
            right = tuple(row[i] for i in other)
            fibers.setdefault(left, set()).add(right)
        splits.append(dict(pair=pair, distinct_completions=len({frozenset(s) for s in fibers.values()})))
    return dict(family=kind, seed=seed, splits=splits)


def signed_case(b, kind, seed):
    run = previous.signed_panel(b, kind, seed, fixture=signed_fixture, schemes=SCHEMES)
    rules = run['routes']['group']['rules']
    expected = [] if kind in CONTROLS else ['GroupTable']
    if rules != expected:
        raise AssertionError(('unexpected product recognition', kind, rules))
    for result in run['routes'].values():
        result['outcome'] = 'answered'
    run['family'] = run.pop('factors')
    return run


def compile_limit():
    raw, names = signed_fixture(6, 'S3', 84816)
    routes = {}
    for scheme in SCHEMES:
        meter = prior.meter()
        try:
            profile = previous.signed.compile_signed_nae(raw, meter, scheme=scheme)
        except LIMIT_REACHED as stop:
            routes[scheme] = dict(outcome='unresolved', resource=stop.resource, required=stop.required,
                                  work=meter.work, peak=meter.peak)
        else:
            routes[scheme] = dict(outcome='compiled', profile_words=profile.words,
                                  work=meter.work, peak=meter.peak)
    return dict(arity=6, family='S3', seed=84816, clauses=len(raw), variables=3*len(names), routes=routes)


def measure():
    cases = POSITIVE + [(3 if kind == 'Steiner loop' else 4, kind) for kind in CONTROLS]
    return dict(limits=dict(work=prior.prior.LIMIT.work, storage=prior.prior.LIMIT.storage),
                signed=[signed_case(b, kind, 84700+i) for i,(b,kind) in enumerate(cases)],
                signed_compile_limit=compile_limit(),
                order_trials=[order_trials(4,'S3'), order_trials(5,'S3'), order_trials(6,'S3',samples=5),
                              order_trials(4,'D4'), order_trials(4,'Klein')],
                subset_responses=[subset_responses(b,kind) for b,kind in [(3,'S3'),(8,'S3'),(4,'D4')]],
                four_shore_splits=[four_shore_splits(kind, 84916) for kind in ('S3','Klein','twisted pair')],
                order_distances=[order_distances(b,'S3') for b in (3,4,5,6)] +
                                [order_distances(4,'D4'), order_distances(4,'Klein')])


def timings():
    from platform import machine, python_version, system
    cases = [previous.raw_timings(b, kind, 84700+i, fixture=signed_fixture, schemes=SCHEMES)
             for i, (b, kind) in enumerate(POSITIVE)]
    for case in cases:
        case['family'] = case.pop('factors')
    return dict(system=system(), machine=machine(), python=python_version(), cases=cases)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--timings', action='store_true')
    args = parser.parse_args()
    args.destination.parent.mkdir(parents=True, exist_ok=True)
    previous.write(args.destination, timings() if args.timings else measure())
