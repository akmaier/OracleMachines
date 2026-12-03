"""Verify quadratic recognition, constrained color queries, types and read-once costs."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations, permutations, product
from pathlib import Path
from random import Random

from . import cnf_palette_quadratic as quadratic
from . import measure_cnf_palette_block_counts as prior

base = prior.base
SCHEMES = ('explicit','block-counts','quadratic')
SIGNED = [(4,'cycle',512644),(5,'cycle',512645),(6,'cycle',118623),
          (5,'dense',819531),(6,'dense',819532),(5,'affine',819533),
          (5,'cubic',819534),(5,'one flip',819535),(4,'one row',712501),
          (5,'asymmetric edit',712500),(6,'grid',118623)]


def graph(k, family):
    if family == 'matching':
        return [(i,i+k//2) for i in range(k//2)]
    if family == 'cycle':
        return [(i,(i+1)%(k+1)) for i in range(k+1)]
    rng = Random(1977+k)
    return [edge for edge in combinations(range(k),2) if rng.random() < 0.5]


def truth_table(k,family):
    if family in ('asymmetric edit','grid'):
        return prior.truth_table(k,family)
    if family in ('cycle','cubic','one flip'):
        values = prior.truth_table(k,'cycle')
        if family == 'cubic':
            return [value ^ ((x & 7) == 7) for x,value in enumerate(values)]
        if family == 'one flip':
            values[1] ^= 1
        return values
    linear = ((1 << k)-1)//3
    edges = [] if family == 'affine' else graph(k,family)
    return [1 ^ ((x & linear).bit_count()%2) ^ (sum((x >> i) & (x >> j) & 1 for i,j in edges)%2)
            for x in range(1 << k)]


def fixture(k,family,seed):
    if family == 'one row':
        return prior.fixture(k,family,seed)
    truth = truth_table(k,family)
    return prior.previous.scopes_from_correction(k,seed,lambda x,_: truth[x])


def signed_fixture(b,family,seed):
    return prior.previous.signed_fixture(b,family,seed,make_scopes=fixture)


def hidden(k,family,seed):
    scopes,planted = fixture(k,family,seed)
    run = prior.meter()
    found = quadratic.recover(scopes,k+1,run)
    positive = family in ('affine','cycle','dense')
    if (found is not None) != positive:
        raise AssertionError(('shuffled scope classification',k,family,seed))
    result = dict(inputs=k,family=family,seed=seed,rows=len(scopes),accepted=positive,
                  work=run.work,peak=run.peak)
    if found is None:
        return result
    names,law = found
    positions = {v:divmod(i,4) for i,v in enumerate(names)}
    for row in scopes:
        upper = lower = 0
        for name in row:
            i,d = positions[name]
            upper |= (d//2) << i
            lower ^= d%2
        induced = sum((law.neighbors[i] & upper).bit_count() for i in range(k+1) if upper & (1 << i))
        if upper.bit_count()%2 or induced//2%2 != lower:
            raise AssertionError('recovered polynomial changed the source relation')
    return dict(result,edges=sum(r.bit_count() for r in law.neighbors)//2,words=law.words,
                output=planted.index(names[-1])//4)


def exhaustive_admission(k):
    # An independent basis enumeration, including all affine terms.
    n = 1 << k
    terms = [0] + [1 << i for i in range(k)] + [(1 << i)|(1 << j) for i,j in combinations(range(k),2)]
    span = {0}
    for term in terms:
        indicator = sum(((x & term) == term) << x for x in range(n))
        span.update({t ^ indicator for t in span})
    for t in range(1 << n):
        table = [(t >> x) & 1 for x in range(n)]
        found = next(quadratic.descriptions(table,k,prior.meter()),None)
        if (found is not None) != (t in span):
            raise AssertionError(('disagreement with quadratic span',k,t))
    return dict(inputs=k,tested=1 << n,accepted=len(span))


def exhaustive_masks(k):
    pairs = list(combinations(range(k),2))
    total = feasible = 0
    for coefficients in range(1 << len(pairs)):
        edges = [e for i,e in enumerate(pairs) if coefficients & (1 << i)]
        rows = [0]*(k+1)
        for i,j in edges:
            rows[i] |= 1 << j
            rows[j] |= 1 << i
        law = quadratic.Quadratic(tuple(rows))
        # Directly enumerate the relation. Each bit denotes one valid row.
        digits = [[0]*4 for _ in rows]
        for index,data in enumerate(product(range(4),repeat=k)):
            high = sum(d//2 for d in data)%2
            low = (sum(data) + sum((data[i]//2)*(data[j]//2) for i,j in edges))%2
            for i,d in enumerate((*data,2*high+low)):
                digits[i][d] |= 1 << index
        allowed = [[sum(col[d] for d in range(4) if mask & (1 << d)) for mask in range(16)] for col in digits]
        for masks in product(range(16),repeat=k+1):
            match = (1 << (4**k))-1
            for i,mask in enumerate(masks):
                match &= allowed[i][mask]
            answer = law.has_scope(masks,prior.meter())
            if bool(match) != answer:
                raise AssertionError(('incorrect color restriction',k,coefficients,masks))
            feasible += answer
            total += 1
    return dict(inputs=k,restrictions=total,feasible=feasible)


def type_census(k):
    """Permute an unrooted triple system and read its coefficients in the isolated-output basis."""
    pairs = list(combinations(range(k),2))
    bits = {edge:1 << i for i,edge in enumerate(pairs)}
    monomials = [sum((((x >> i) & (x >> j)) & 1) << x for x in range(1 << k)) for i,j in pairs]
    swaps = []
    for i in range(k):
        perm = list(range(k+1))
        perm[i],perm[i+1] = perm[i+1],perm[i]
        changes = []
        for u,v in pairs:
            triangle = (perm[u],perm[v],perm[k])
            changes.append(sum(bits.get(tuple(sorted(e)),0) for e in combinations(triangle,2)))
        swaps.append(changes)
    remaining = set(range(1 << len(pairs)))
    sizes = Counter()
    while remaining:
        todo = [remaining.pop()]
        size = 0
        while todo:
            mask = todo.pop()
            size += 1
            truth = 0
            for i,term in enumerate(monomials):
                if mask & (1 << i):
                    truth ^= term
            table = [(truth >> x) & 1 for x in range(1 << k)]
            _,_,law,slope,constant = next(quadratic.descriptions(table,k,prior.meter()))
            recovered = sum(((law.neighbors[i] >> j) & 1) << a for a,(i,j) in enumerate(pairs))
            if slope or constant or mask != recovered:
                raise AssertionError('interpolation lost the named quadratic part')
            for changes in swaps:
                other = sum(((mask & triple).bit_count()%2) << j for j,triple in enumerate(changes))
                if other in remaining:
                    remaining.remove(other)
                    todo.append(other)
        sizes[size] += 1
    count = sum(sizes.values())
    if count != {2:2,3:3,4:7,5:16,6:54}[k]:
        raise AssertionError('two-graph census disagrees with known count')
    return dict(inputs=k,types=count,named_parts_checked=sum(n*c for n,c in sizes.items()),orbit_sizes=dict(sizes))


def decoder_census():
    def compare(raw, expected):
        decoded = base.signed._decode(raw,prior.meter())
        streamed = base.signed._decode(raw,prior.meter(),streamed=True)
        if (decoded is not None) != expected or decoded != streamed:
            raise AssertionError('streamed decoder changed a local matching or frame')
    raw,choices = base.encode_signed_scopes(3,[],Random(21322))
    samples = accepted = 0
    for selected in combinations(product(range(3),repeat=3),3):
        rows = [tuple(-choices[v][c] for v,c in enumerate(row)) for row in selected]
        valid = all(len(set(column)) == 3 for column in zip(*selected))
        compare(raw + tuple(rows),valid)
        samples += 1
        accepted += valid
    raw,choices = base.encode_signed_scopes(6,[],Random(21323))
    cycles = consistent = 0
    for ab,bc,ac in product(permutations(range(3)),repeat=3):
        rows = [(-choices[u][i],-choices[v][p[i]],-choices[w][i])
                for u,v,w,p in [(0,1,3,ab),(1,2,4,bc),(0,2,5,ac)] for i in range(3)]
        valid = all(ac[i] == bc[ab[i]] for i in range(3))
        compare(raw + tuple(rows) + (rows[0],),valid)
        cycles += 1
        consistent += valid
    return dict(local_row_sets=samples,matchings=accepted,frame_cycles=cycles,consistent=consistent)


def message_bits(rows, side):
    """Log2 of the exact proper-cut alphabet for one specified output."""
    k = len(rows)
    outside = ((1 << k)-1) ^ side
    pivots = {}
    for i,row in enumerate(rows):
        if not (side & (1 << i)):
            continue
        signature = (row & outside) | (1 << k)
        while signature:
            j = signature.bit_length()-1
            if j not in pivots:
                pivots[j] = signature
                break
            signature ^= pivots[j]
    return 1+len(pivots)


def tree_widths(k,family):
    rows = [0]*k
    for i,j in graph(k,family):
        rows[i] |= 1 << j
        rows[j] |= 1 << i
    full = (1 << k)-1
    def width(side):
        return message_bits(rows,side) if side != full else 0
    def balanced(order):
        if len(order) == 1:
            return 2
        half = len(order)//2
        return max(width(sum(1 << i for i in order)),balanced(order[:half]),balanced(order[half:]))
    order = list(range(k))
    record = dict(inputs=k,family=family,chain_bits=max(width((1 << s)-1) for s in range(1,k)),
                  balanced_bits=balanced(order),chain_depth=k-1,balanced_depth=(k-1).bit_length())
    if family == 'matching':
        paired = [i for pair in graph(k,family) for i in pair]
        record['paired_balanced_bits'] = balanced(paired)
    if k <= 12:
        best = [0]*(full+1)
        for side in range(1,full+1):
            needed = width(side)
            if side.bit_count() == 1:
                best[side] = needed
                continue
            smallest = k+2
            part = (side-1) & side
            while part:
                smallest = min(smallest,max(best[part],best[side ^ part]))
                part = (part-1) & side
            best[side] = max(needed,smallest)
        record['optimal_bits'] = best[full]
    return record


def cut_census(k):
    pairs = list(combinations(range(k),2))
    full = (1 << k)-1
    checked = 0
    for mask in range(1 << len(pairs)):
        rows = [0]*k
        values = [0]*(1 << k)
        for i,(u,v) in enumerate(pairs):
            if mask & (1 << i):
                rows[u] |= 1 << v
                rows[v] |= 1 << u
                for x in range(1 << k):
                    values[x] ^= (x >> u) & (x >> v) & 1
        for side in range(1,full):
            prefixes = [x for x in range(1 << k) if x & side == x]
            suffixes = [x for x in range(1 << k) if not (x & side)]
            signatures = {tuple(2*((x|y).bit_count()%2) + (low ^ values[x|y]) for y in suffixes)
                          for x in prefixes for low in (0,1)}
            if len(signatures) != 1 << message_bits(rows, side):
                raise AssertionError('continuations disagree with cross-cut rank')
            checked += 1
    return dict(inputs=k,graphs=1 << len(pairs),proper_cuts_checked=checked)


def large_restriction(k):
    # On the even plane with the last upper bit fixed to zero, the star centered
    # at bit 0 is just x_0. Choose the low parity to be its complement everywhere.
    rows = [((1 << k)-1) ^ 1] + [1]*(k-1) + [0]
    law = quadratic.Quadratic(tuple(rows))
    masks = [9] + [5]*(k-1) + [2]
    run = prior.meter(law.words)
    if law.has_scope(masks,run):
        raise AssertionError('missed cancellation on restricted star')
    return dict(inputs=k,free_high_bits=k-1,descriptor_words=law.words,
                work=run.work,peak=run.peak,restricted_work=run.counts['restrict_quadratic_row'])


def raw_ceiling():
    raw,_ = signed_fixture(8,'cycle',118623)
    results = {}
    for scheme in SCHEMES:
        run = prior.meter()
        try:
            profile = base.signed.compile_signed_nae(raw,run,scheme=scheme)
        except prior.previous.single.earlier.groups.LIMIT_REACHED as stop:
            results[scheme] = dict(outcome='unresolved',resource=stop.resource,required=stop.required,
                                   peak=run.peak,work=run.work)
        else:
            results[scheme] = dict(outcome='compiled',words=profile.words)
    return dict(inputs=7,clauses=len(raw),routes=results)


def measure():
    signed = []
    for k,family,seed in SIGNED:
        case = base.signed_panel(k+1,family,seed,fixture=signed_fixture,schemes=SCHEMES)
        expected = ['Quadratic'] if family in ('dense','affine','cycle') else []
        if case['routes']['quadratic']['rules'] != expected:
            raise AssertionError(('bad signed route',k,family))
        signed.append(case)
    quotients = []
    for k in (8,12,16):
        for family in ('dense','one flip','cubic'):
            run = prior.meter()
            desc = next(quadratic.descriptions(truth_table(k,family),k,run),None)
            if (desc is not None) != (family == 'dense'):
                raise AssertionError('incorrect supplied quotient classification')
            quotients.append(dict(inputs=k,family=family,entries=1 << k,work=run.work,peak=run.peak))
    return dict(signed=signed,raw_ceiling=raw_ceiling(),quotients=quotients,decoders=decoder_census(),
                hidden=[hidden(k,f,seed) for k in (3,4,5,6)
                        for f in ('cycle','dense','affine','cubic','one flip','one row')
                        for seed in range(9145,9149)],
                types=[type_census(k) for k in range(2,7)],
                admission=[exhaustive_admission(k) for k in (2,3,4)],
                coverage=[exhaustive_masks(k) for k in (2,3)],
                cut_census=[cut_census(k) for k in (3,4)],supplied_coefficients=[
                    large_restriction(k) for k in (8,32,128,512,1024)],
                widths=[tree_widths(k,f) for k in (6,8,12,32,128) for f in ('matching','dense')],
                limits=dict(work=prior.meter().limits.work,storage=prior.meter().limits.storage))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--timings',action='store_true')
    args = parser.parse_args()
    args.destination.parent.mkdir(parents=True,exist_ok=True)
    if args.timings:
        data = [base.raw_timings(k+1,f,seed,fixture=signed_fixture,schemes=SCHEMES)
                for k,f,seed in SIGNED if (k,f) in ((6,'cycle'),(5,'dense'),(5,'cubic'))]
    else:
        data = measure()
    base.write(args.destination,data)
