"""Audit greedy Latin decomposition, hidden interfaces and growing completion widths."""
from argparse import ArgumentParser
from collections import Counter
from functools import cache
from itertools import combinations, permutations, product
from pathlib import Path
from random import Random

from . import cnf_palette_latin_tree as trees
from . import measure_cnf_palette_group as groups

previous = groups.previous
prior = groups.prior
SCHEMES = ('explicit', 'group', 'latin-tree')
SIGNED = [(4,'twisted pair'), (4,'D4 tree'), (5,'S3 balanced'), (5,'S3 chain'),
          (5,'mixed balanced'), (5,'mixed chain'), (4,'Steiner tree'), (4,'S3'),
          (4,'one changed'), (4,'one missing'), (5,'middle weight')]
CONTROLS = {'one changed', 'one missing', 'middle weight'}


def middle_value(values):
    weight = sum(v // 2 for v in values)
    low = sum(v % 2 for v in values) % 2
    return 2*(weight % 2) + (low ^ (weight == len(values)//2))


def fixture_rows(b, kind, seed):
    rng = Random(seed)
    k = b-1
    if kind in ('twisted pair','S3','one changed','one missing'):
        return 6, groups.scope_rows(b, kind, rng), None
    if kind == 'middle weight':
        m = 4
        rows = [tuple(i*m+v for i,v in enumerate((*inputs,middle_value(inputs))))
                for inputs in product(range(m), repeat=k)]
        rng.shuffle(rows)
        return m, rows, None
    if kind.startswith('mixed'):
        m = 4
        operations = [groups.operation('Klein'), [[(i+j)%m for j in range(m)] for i in range(m)]]
    elif kind == 'Steiner tree':
        m = 10
        table = [[0]*m for _ in range(m)]
        for a,bname,c in previous.negative_control('Steiner loop', rng):
            table[a][bname-m] = c-2*m
        operations = [table]
    else:
        operations = [groups.operation(kind.split()[0])]
        m = len(operations[0])
    nodes = rng.sample(range(k), k)
    heights = [0]*k
    gates = []
    while len(nodes) > 1:
        left, right = nodes[:2]
        gate = len(gates)
        gates.append((left, right, operations[gate % len(operations)], rng.sample(range(m), m)))
        heights.append(1+max(heights[left], heights[right]))
        nodes = nodes[2:]
        if kind.endswith('chain'):
            nodes.insert(0,k+gate)
        else:
            nodes.append(k+gate)
    rows = []
    for inputs in product(range(m), repeat=k):
        values = list(inputs)
        for left,right,table,rename in gates:
            values.append(rename[table[values[left]][values[right]]])
        rows.append(tuple(i*m+v for i,v in enumerate((*inputs,values[-1]))))
    rng.shuffle(rows)
    return m, rows, heights[-1]


def signed_fixture(b, kind, seed):
    m, rows, _ = fixture_rows(b, kind, seed)
    return previous.encode_signed_scopes(b*m, rows, Random(seed+195))


def decode_check(rows, b, m, seed, *, fixed_output=False):
    rng = Random(seed)
    # Choose the discovery order by the smallest name on each shore.
    order = rng.sample(range(b), b) if not fixed_output else [*rng.sample(range(b-1), b-1), b-1]
    pool = iter(rng.sample(range(b,b*m), b*(m-1)))
    labels = [None]*(b*m)
    for first, axis in enumerate(order):
        names = [first, *(next(pool) for _ in range(m-1))]
        rng.shuffle(names)
        labels[axis*m:(axis+1)*m] = names
    hidden = [tuple(sorted(labels[v] for v in row)) for row in rows]
    rng.shuffle(hidden)
    meter = prior.meter()
    candidate = trees.recover(hidden, b, meter)
    record = dict(work=meter.work, peak=meter.peak, trials=meter.counts['try_latin_pair'])
    if candidate is None:
        return hidden, dict(outcome='declined', **record)
    names, tree = candidate
    positions = {v:divmod(i,m) for i,v in enumerate(names)}
    for row in hidden:
        values = [None]*b
        for v in row:
            axis, x = positions[v]
            values[axis] = x
        out = values.pop()
        for left,right,operation in tree.gates:
            values.append(tree.tables[operation][values[left]*m+values[right]])
        if out != values[-1]:
            raise AssertionError('recovered tree does not regenerate the input')
    heights = [0]*(b-1)
    for left,right,_ in tree.gates:
        heights.append(1+max(heights[left], heights[right]))
    return hidden, dict(outcome='recognized', tables=len(tree.tables), gates=len(tree.gates),
                        depth=heights[-1], words=tree.words+len(names)+16, **record)


def topology_count(rows, b, m):
    """Count compatible leaf-labeled tree shapes from actual continuation functions."""
    k = b-1
    valid = set()
    for size in range(1,k+1):
        for axes in combinations(range(k),size):
            mask = sum(1 << i for i in axes)
            if size in (1,k):
                valid.add(mask)
                continue
            rest = [i for i in range(k) if i not in axes]
            fibers = {}
            for row in rows:
                fixed = tuple(row[i] for i in axes)
                fibers.setdefault(fixed,set()).add(tuple(row[i] for i in rest)+(row[-1],))
            if len({frozenset(s) for s in fibers.values()}) == m:
                valid.add(mask)

    @cache
    def count(mask):
        if mask not in valid:
            return 0
        if mask.bit_count() == 1:
            return 1
        return sum(count(left)*count(mask ^ left) for left in valid
                   if left < mask and left & mask == left and left & (mask & -mask))
    return count((1<<k)-1)


def twist_census():
    m = 6
    table = groups.operation('S3')
    inverse = [row.index(0) for row in table]
    types = Counter()
    for trial, middle in enumerate(permutations(range(m))):
        rows = [(a,m+b,2*m+c,3*m+inverse[table[middle[table[a][b]]][c]])
                for a,b,c in product(range(m), repeat=3)]
        hidden, result = decode_check(rows, 4, m, 408240+trial)
        if result['outcome'] != 'recognized':
            raise AssertionError('missed a hidden bijection')
        normalized = [table[inverse[middle[0]]][v] for v in middle]
        forward = all(normalized[table[x][y]] == table[normalized[x]][normalized[y]]
                      for x,y in product(range(m), repeat=2))
        reverse = all(normalized[table[x][y]] == table[normalized[y]][normalized[x]]
                      for x,y in product(range(m), repeat=2))
        flat = groups.ordered.recover(hidden, 4, prior.meter()) is not None
        if flat != (forward or reverse):
            raise AssertionError('affine criterion disagrees with flat recognition')
        kind = 'affine' if forward else ('anti-affine' if reverse else 'requires composition')
        types[kind,result['tables'],topology_count(rows,4,m)] += 1
    return [dict(kind=kind, interned_tables=tables, compatible_shapes=shapes, cases=count)
            for (kind,tables,shapes),count in sorted(types.items())]


def continuation_widths(k):
    """Enumerate both output bits for each prefix and each suffix on representative cuts."""
    widths = []
    for s in range(1,k):
        prefixes = product(product((0,1), repeat=s), (0,1))
        suffixes = list(product((0,1), repeat=k-s))
        signatures = set()
        for bits, low in prefixes:
            fixed = [2*x for x in bits]
            fixed[0] += low
            signatures.add(tuple(middle_value(fixed+[2*x for x in rest]) for rest in suffixes))
        widths.append(len(signatures))
    # Equal continuation signatures form a congruence for disjoint blocks.
    # The function is symmetric, so optimizing over tree shapes only needs sizes.
    best = [0, widths[0]]
    for size in range(2,k+1):
        interface = widths[size-1] if size < k else 0
        best.append(min(max(interface,best[i],best[size-i]) for i in range(1,size)))
    return dict(inputs=k, widths_by_prefix_size=widths, best_tree_peak_symbols=best[k])


def gate_query(colors, k):
    """Supplied threshold law; retain each attainable (weight, low parity) pair."""
    for color in range(3):
        states = {(0,0)}
        for i in range(k):
            allowed = [x for x in range(4) if colors[4*i+x] == color]
            states = {(w + x//2, low ^ (x%2)) for w,low in states for x in allowed}
        if any(colors[4*k + 2*(w%2) + (low ^ (w==k//2))] == color for w,low in states):
            return False
    return True


def obstruction_panel():
    results = []
    for k in (3,4,6):
        b = k+1
        m, rows, _ = fixture_rows(b, 'middle weight', 32876+k)
        _, tree = decode_check(rows,b,m,80014+k)
        if tree['outcome'] != 'declined':
            raise AssertionError('unexpected binary Latin representation')
        answers = []
        for colors in prior.make_queries(b,m,Random(17076+k)):
            ok = gate_query(colors,k)
            if ok != prior.permits(colors,rows):
                raise AssertionError('wrong weight and parity response')
            answers.append(ok)
        results.append(dict(inputs=k, supplied_queries=len(answers), sat=sum(answers), recovery=tree))
    return results


def binary_trade_census(t):
    """Verify all independent block switches in an order-2t Latin table."""
    m = 2*t
    recovered = 0
    for switches in range(1 << (t*t)):
        rows = []
        observed = 0
        for x,y in product(range(m), repeat=2):
            a,u = divmod(x,2)
            b,v = divmod(y,2)
            bit = (switches >> (a*t+b)) & 1
            z = 2*((a+b)%t) + (u ^ v ^ bit)
            rows.append((x,m+y,2*m+z))
        # Membership with both input low bits zero reads the entire switch mask.
        membership = set(rows)
        for a,b in product(range(t), repeat=2):
            probe = (2*a,m+2*b,2*m+2*((a+b)%t)+1)
            if probe in membership:
                observed |= 1 << (a*t+b)
        if observed != switches or decode_check(rows,3,m,9041+switches)[1]['outcome'] != 'recognized':
            raise AssertionError('failed independent Latin table switch')
        recovered += 1
    return dict(order=m, independent_bits=t*t, recovered=recovered)


def shape_panel():
    results = []
    for b, kind in [(5,'mixed balanced'),(5,'mixed chain'),(6,'mixed balanced'),(6,'mixed chain'),
                    (7,'mixed balanced'),(7,'mixed chain'),(5,'S3 balanced'),(5,'S3 chain'),
                    (4,'Steiner tree'),(4,'D4 tree')]:
        m, rows, planted = fixture_rows(b,kind,32479+b)
        for fixed in (True,False):
            tests = [decode_check(rows,b,m,15290+i,fixed_output=fixed)[1] for i in range(6)]
            if any(row['outcome'] != 'recognized' for row in tests):
                raise AssertionError(('lost binary composition',kind,b))
            results.append(dict(shores=b, family=kind, order=m, planted_depth=planted, fixed_output=fixed,
                                fixture_seed=32479+b, rename_seeds=list(range(15290,15296)), runs=tests))
    return results


def raw_limit():
    b, kind, seed = 6, 'S3 balanced', 314870
    raw, names = signed_fixture(b,kind,seed)
    m,rows,_ = fixture_rows(b,kind,seed)
    _, direct = decode_check(rows,b,m,seed+1)
    routes = {}
    for scheme in SCHEMES:
        meter = prior.meter()
        try:
            profile = previous.signed.compile_signed_nae(raw,meter,scheme=scheme)
        except groups.LIMIT_REACHED as stop:
            routes[scheme] = dict(outcome='unresolved', resource=stop.resource, required=stop.required,
                                  work=meter.work, peak=meter.peak)
        else:
            routes[scheme] = dict(outcome='compiled', profile_words=profile.words,
                                  work=meter.work, peak=meter.peak)
    return dict(arity=b, family=kind, seed=seed, clauses=len(raw), variables=3*len(names),
                routes=routes, direct_scope_check=direct)


def measure():
    signed = []
    for i,(b,kind) in enumerate(SIGNED):
        run = previous.signed_panel(b,kind,52189+i,fixture=signed_fixture,schemes=SCHEMES)
        run['family'] = run.pop('factors')
        rules = run['routes']['latin-tree']['rules']
        if rules != ([] if kind in CONTROLS else ['LatinTree']):
            raise AssertionError(('incorrect signed recognition', kind, rules))
        signed.append(run)
    return dict(limits=dict(work=prior.prior.LIMIT.work, storage=prior.prior.LIMIT.storage),
                signed=signed, raw_limit=raw_limit(), shapes=shape_panel(), twist_census=twist_census(),
                middle_widths=[continuation_widths(k) for k in (4,6,8,12)],
                middle_queries=obstruction_panel(),
                binary_tables=[binary_trade_census(t) for t in (2,3)],
                flat_topologies=[dict(arity=b,group=kind,shapes=topology_count(
                    groups.scope_rows(b,kind,Random(4185)),b,len(groups.operation(kind))))
                    for kind in ('S3','Klein') for b in (4,5,6)])


def timings():
    from platform import system,machine,python_version
    records = []
    for i in [0,2,4,6]:
        b,kind = SIGNED[i]
        run = previous.raw_timings(b,kind,52189+i,fixture=signed_fixture,schemes=SCHEMES)
        run['family'] = run.pop('factors')
        records.append(run)
    return dict(system=system(), machine=machine(), python=python_version(), cases=records)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--timings',action='store_true')
    args = parser.parse_args()
    args.destination.parent.mkdir(parents=True,exist_ok=True)
    previous.write(args.destination,timings() if args.timings else measure())
