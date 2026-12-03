"""Census of exchangeable shore partitions and signed SAT costs for two counters."""
from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path
from random import Random

from . import cnf_palette_block_counts as blocks
from . import measure_cnf_palette_weight_set as previous

base = previous.base
meter = previous.single.meter
SCHEMES = ('explicit', 'weight-set', 'block-counts')
SIGNED = [(5,'one count',712495), (5,'asymmetric edit',712500), (4,'one row',712501),
          (4,'grid',512640), (5,'grid',512641), (4,'two edits',512642),
          (5,'two edits',512643), (4,'cycle',512644), (5,'cycle',512645)]


def truth_table(k, family):
    n = 1 << k
    if family == 'grid':
        size = k//2
        mask = (1 << size)-1
        rng = Random(51323)
        grid = [rng.randrange(2) for _ in range((size+1)*(k-size+1))]
        return [grid[(x & mask).bit_count() + (size+1)*(x & ~mask).bit_count()] for x in range(n)]
    if family == 'cycle':
        truth = []
        for x in range(n):
            plane = x | ((x.bit_count()%2) << k)
            rotated = (plane >> 1) | ((plane & 1) << k)
            truth.append((plane & rotated).bit_count()%2)
        return truth
    edits = {'one count':(), 'asymmetric edit':(1,), 'two edits':(1,3)}[family]
    return [((9 >> x.bit_count()) & 1) ^ (x in edits) for x in range(n)]


def fixture(k, family, seed):
    if family == 'one row':
        return previous.fixture(k, family, seed)
    truth = truth_table(k, family)
    return previous.scopes_from_correction(k, seed, lambda x,_: truth[x])


def signed_fixture(arity, family, seed):
    return previous.signed_fixture(arity, family, seed, make_scopes=fixture)


def partitions(positions):
    """Unordered set partitions, with blocks encoded by bit masks."""
    if not positions:
        yield ()
        return
    bit = 1 << positions[0]
    for parts in partitions(positions[1:]):
        yield (bit, *parts)
        for i in range(len(parts)):
            yield (*parts[:i], parts[i] | bit, *parts[i+1:])


def reference_partitions(k):
    """Generate every corrected table from independent weight-cell indicator functions."""
    n = 1 << k
    plane = [x | ((x.bit_count()%2) << k) for x in range(n)]
    forms = [sum(((x&s).bit_count()%2) << x for x in range(n)) for s in range(n)]
    groupings = []
    possible = {}
    for omitted in range(k+1):
        for parts in partitions([i for i in range(k+1) if i != omitted]):
            flag = 1 << len(groupings)
            groupings.append((omitted, parts))
            for center in plane:
                indicators = {}
                for x,p in enumerate(plane):
                    weights = tuple(((p ^ center) & g).bit_count() for g in parts)
                    indicators[weights] = indicators.get(weights,0) | (1 << x)
                # Arbitrary cell values form a linear span. Taking the quotient
                # by affine functions avoids enumerating the same table repeatedly.
                span = {0}
                for indicator in indicators.values():
                    generator = previous.affine_normalize(indicator, k, forms)
                    span.update({t ^ generator for t in span})
                for t in span:
                    possible[t] = possible.get(t,0) | flag
    return forms, groupings, possible


def minimum(groups):
    return len(groups) - any(g.bit_count() == 1 for g in groups)


def check_description(table, k, dimension):
    desc = next(blocks.descriptions(table, k, meter()), None)
    if (desc is None) != (dimension > 2):
        raise AssertionError('wrong production admission')
    if desc is None:
        return
    omitted, center, law, slope, offset = desc
    for x,value in enumerate(table):
        plane = x | ((x.bit_count()%2) << k)
        shifted = plane ^ center
        free = (shifted & ((1 << omitted)-1)) | ((shifted >> (omitted+1)) << omitted)
        index = free.bit_count()
        if isinstance(law, blocks.TwoCounts):
            index = (free & law.first).bit_count() + law.stride*(free & ~law.first).bit_count()
        if ((law.weights >> index) & 1) ^ ((plane & slope).bit_count()%2) ^ offset != value:
            raise AssertionError('recovered grid gives a wrong quotient entry')


def types_by_minimum(k, forms, dimensions):
    """Orbits under even translations, all shore permutations and affine low terms."""
    n = 1 << k
    permutations = [[x ^ (1 << i) for x in range(n)] for i in range(k)]
    for i in range(k):
        transposition = []
        for x in range(n):
            p = x | ((x.bit_count()%2) << k)
            if ((p >> i) ^ (p >> (i+1))) & 1:
                p ^= 3 << i
            transposition.append(p & (n-1))
        permutations.append(transposition)
    remaining = set(dimensions)
    types = Counter()
    while remaining:
        start = remaining.pop()
        dimension = dimensions[start]
        types[dimension] += 1
        todo = [start]
        while todo:
            t = todo.pop()
            for perm in permutations:
                moved = sum(((t >> y) & 1) << x for x,y in enumerate(perm))
                norm = previous.affine_normalize(moved,k,forms)
                if dimensions[norm] != dimension:
                    raise AssertionError('equivalent relations have different minimum counts')
                if norm in remaining:
                    remaining.remove(norm)
                    todo.append(norm)
    return dict(types)


def census(k):
    forms, groupings, reference = reference_partitions(k)
    n = 1 << k
    signatures = {}
    dimensions = {}
    histogram = Counter()
    for t in range(1 << n):
        table = [(t >> i) & 1 for i in range(n)]
        groups,_,_ = blocks.exchangeable_groups(table,k,meter())
        if groups not in signatures:
            flags = 0
            for i,(_,parts) in enumerate(groupings):
                if all(any(g & p == p for g in groups) for p in parts):
                    flags |= 1 << i
            signatures[groups] = flags
        norm = previous.affine_normalize(t, k, forms)
        if reference[norm] != signatures[groups]:
            raise AssertionError(('incorrect set of roles or partitions',k,t,groups))
        histogram[minimum(groups)] += 1
        dimensions[norm] = minimum(groups)
        if t == norm:
            check_description(table, k, dimensions[norm])
    return dict(inputs=k, tables=1 << n, role_partitions=len(groupings),
                distinct_shore_partitions=len(signatures), minimum_counts=dict(histogram),
                types_by_minimum=types_by_minimum(k,forms,dimensions))


def hidden(k, family, seed):
    scopes, source_names = fixture(k, family, seed)
    run = meter()
    found = blocks.recover(scopes, k+1, run)
    minimum_counts = None
    if family != 'one row':
        groups,_,_ = blocks.exchangeable_groups(truth_table(k,family), k, meter())
        minimum_counts = minimum(groups)
    if (found is not None) != (minimum_counts is not None and minimum_counts <= 2):
        raise AssertionError(('bad raw scope recognition', k, family, seed))
    result = dict(inputs=k, family=family, seed=seed, rows=len(scopes), minimum=minimum_counts,
                  work=run.work, peak=run.peak)
    if found is None:
        return dict(result, rule=None)
    names,law = found
    if isinstance(law, blocks.TwoCounts) != (minimum_counts == 2):
        raise AssertionError('failed to select the minimum number of counters')
    source_shore = {v:i//4 for i,v in enumerate(source_names)}
    ordered = [source_shore[v] for v in names[::4]]
    if any(source_shore[v] != ordered[i//4] for i,v in enumerate(names)):
        raise AssertionError('mixed distinct shores in the recovered binding')
    omitted = ordered[-1]
    keep = ((2 << k)-1) ^ (1 << omitted)
    recovered_groups = [keep]
    if isinstance(law, blocks.TwoCounts):
        first = sum(1 << v for i,v in enumerate(ordered[:-1]) if law.first & (1 << i))
        recovered_groups = [first, keep ^ first]
    if set(recovered_groups) != {g & keep for g in groups if g & keep}:
        raise AssertionError('wrong anonymous grouping for the returned output')
    digits = {v:divmod(i,4) for i,v in enumerate(names)}
    for row in scopes:
        values = [None]*(k+1)
        for v in row:
            i,d = digits[v]
            values[i] = d
        upper = sum((v//2) << i for i,v in enumerate(values[:-1]))
        index = upper.bit_count()
        if isinstance(law, blocks.TwoCounts):
            index = (upper & law.first).bit_count() + law.stride*(upper & ~law.first).bit_count()
        expected = 2*(upper.bit_count()%2) + (sum(v%2 for v in values[:-1])%2 ^ ((law.weights >> index) & 1))
        if expected != values[-1]:
            raise AssertionError('descriptor changed a source tuple')
    return dict(result, rule=type(law).__name__, words=law.words, output=omitted,
                groups=recovered_groups, weights=law.weights)


def supplied(k, family):
    table = truth_table(k,family)
    run = meter()
    groups,_,_ = blocks.exchangeable_groups(table,k,run)
    if family == 'cycle' and k >= 6 and minimum(groups) != k:
        raise AssertionError('cycle has an unexpected exchangeable pair')
    return dict(inputs=k,family=family,entries=len(table),group_sizes=[g.bit_count() for g in groups],
                minimum=minimum(groups),partition_work=run.work)


def quadratic_census(k):
    """Compare the graph criterion and the Boolean swap test on all quadratic parts."""
    n = 1 << k
    shores = (2 << k)-1
    edges = [(i,j) for i in range(k) for j in range(i+1,k)]
    monomials = [sum((((x >> i) & (x >> j)) & 1) << x for x in range(n)) for i,j in edges]
    neighbors = [0]*(k+1)  # The omitted shore is isolated in this quadratic basis.
    truth = 0
    histogram = Counter()
    for step in range(1 << len(edges)):
        if step:
            changed = (step & -step).bit_length()-1
            i,j = edges[changed]
            truth ^= monomials[changed]
            neighbors[i] ^= 1 << j
            neighbors[j] ^= 1 << i
        table = [(truth >> x) & 1 for x in range(n)]
        groups,_,_ = blocks.exchangeable_groups(table,k,meter())
        for i in range(k):
            for j in range(i+1,k+1):
                outside = shores ^ (1 << i) ^ (1 << j)
                diff = (neighbors[i] ^ neighbors[j]) & outside
                together = any((g >> i) & (g >> j) & 1 for g in groups)
                if together != (diff in (0,outside)):
                    raise AssertionError('graph neighborhoods disagree with quotient test')
        histogram[minimum(groups)] += 1
    return dict(inputs=k,quadratic_parts=1 << len(edges),minimum_counts=dict(histogram),
                named_tables_per_part=2*n)


def cycle_sweep(masks, balanced):
    """One color on a cycle with supplied order. Each mask allows a subset of four symbols."""
    def leaf(mask):
        return {(a,a,a,u) for a,u in product((0,1), repeat=2) if mask & (1 << (2*a+u))}

    largest = max(mask.bit_count() for mask in masks)
    combinations = depth = 0

    def merge(left,right):
        nonlocal combinations, largest
        merged = {(a,d,h ^ j,v ^ w ^ (b & c)) for a,b,h,v in left for c,d,j,w in right}
        combinations += len(left)*len(right)
        largest = max(largest,len(merged))
        return merged

    if balanced:
        levels = [leaf(mask) for mask in masks]
        while len(levels) > 1:
            merged = [merge(levels[i],levels[i+1]) for i in range(0,len(levels)-1,2)]
            if len(levels)%2:
                merged.append(levels[-1])
            levels = merged
            depth += 1
        result = levels[0]
    else:
        result = leaf(masks[0])
        for mask in masks[1:]:
            result = merge(result,leaf(mask))
        depth = len(masks)-1
    ok = any(h == 0 and v == (a & b) for a,b,h,v in result)
    return ok,largest,combinations,depth


def cycle_panel(k):
    rng = Random(3445+k)
    results = {shape:dict(peak=0,pairs=0) for shape in ('chain','balanced')}
    accepted = 0
    for sample in range(48):
        masks = [rng.randrange(1,16) for _ in range(k+1)]
        if sample%4 == 0:
            masks = [1 << rng.randrange(4) for _ in masks]
        if sample == 1:
            masks = [15]*(k+1)
        if sample == 2:
            masks[k//2] = 0
        answers = []
        for shape,r in results.items():
            ok,peak,pairs,depth = cycle_sweep(masks,shape == 'balanced')
            answers.append(ok)
            r.update(peak=max(r['peak'],peak),pairs=r['pairs']+pairs,depth=depth)
        if k <= 6:
            allowed = [[d for d in range(4) if mask & (1 << d)] for mask in masks]
            answers.append(any(sum(d//2 for d in digits)%2 == 0 and
                               sum(d%2 for d in digits)%2 ==
                               sum((d//2)*(digits[i-1]//2) for i,d in enumerate(digits))%2
                               for digits in product(*allowed)))
        if len(set(answers)) != 1:
            raise AssertionError('ordered cycle composition disagrees')
        accepted += answers[0]
    return dict(inputs=k,colors_tested=48,feasible=accepted,direct_check=k<=6,shapes=results)


def measure():
    cases = []
    for k,family,seed in SIGNED:
        case = base.signed_panel(k+1,family,seed,fixture=signed_fixture,schemes=SCHEMES)
        expected = None if family == 'one row' else minimum(
            blocks.exchangeable_groups(truth_table(k,family),k,meter())[0])
        rules = ['WeightSet'] if expected == 1 else ['TwoCounts'] if expected == 2 else []
        if case['routes']['block-counts']['rules'] != rules:
            raise AssertionError(('unexpected signed route',k,family))
        cases.append(case)
    scope_cases = [hidden(k,family,seed) for k in (3,4,5,6)
                   for family in ('one count','asymmetric edit','two edits','grid','cycle','one row')
                   for seed in range(24198,24202)]
    return dict(census=[census(k) for k in (2,3,4)], signed=cases, hidden=scope_cases,
                quadratics=[quadratic_census(k) for k in range(2,7)],
                supplied_cycle_order=[cycle_panel(k) for k in (4,5,6,16,64,256)],
                supplied=[supplied(k,f) for k in (6,8,10,12,14) for f in ('grid','two edits','cycle')],
                raw_limit=previous.single.raw_limit(signed_fixture,'grid',SCHEMES),
                limits=dict(work=previous.single.earlier.prior.prior.LIMIT.work,
                            storage=previous.single.earlier.prior.prior.LIMIT.storage))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--timings', action='store_true')
    args = parser.parse_args()
    args.destination.parent.mkdir(parents=True,exist_ok=True)
    if args.timings:
        data = [base.raw_timings(k+1,family,seed,fixture=signed_fixture,schemes=SCHEMES)
                for k,family,seed in SIGNED if k == 5 and family in ('asymmetric edit','two edits','grid')]
    else:
        data = measure()
    base.write(args.destination,data)
