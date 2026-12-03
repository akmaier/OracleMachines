"""Measure hidden cubic coordinates, physical restrictions and nearest quadratic lifts."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations, product
from math import ceil
from pathlib import Path
from random import Random

from . import cnf_palette_cubic_core as core
from . import cnf_palette_cubic_minimizers as minimizers
from . import measure_cnf_palette_cubic as prior

meter = prior.meter
base = prior.base
indexed = core.anf.indexed
LimitReached = prior.prior.prior.prior.previous.single.earlier.groups.LIMIT_REACHED
FAMILIES = {
    'quadratic': (0, (), 0, 1),
    'one triple': (3, (7,), 1, 8),
    'hinge': (5, (19,13), 6, 32),
    'disjoint': (6, (7,56), 14, 64),
    'seven seeds': (6, (35,21,14), 16, 448),
    '56 seeds': (6, (21,37,41,38,26), 18, 3584),
    'three-pair hinge': (7, (7,25,97), 28, 128),
    'rank-seven extension': (7, (21,37,41,38,26,67), 40, 11264),
}
SCHEMES = ('explicit','cubic','cubic-core')
SIGNED = [(4,'quadratic',3112),(5,'one triple',3113),(6,'one triple',3114),(6,'hinge',3115),
          (6,'disjoint',3116),(6,'seven seeds',3117),(6,'56 seeds',3118),
          (6,'quartic',3119),(6,'perturbation',3120),(4,'corrupt row',3121)]


def mixed_forms(k,rank,rng):
    # Independent random rows extend to an invertible linear change of basis.
    rows = []
    basis = {}
    while len(rows)<rank:
        row = rng.randrange(1,1 << k)
        reduced = row
        while reduced:
            key = reduced.bit_length()-1
            if key not in basis:
                basis[key] = reduced
                rows.append(row)
                break
            reduced ^= basis[key]
    return rows


def planted(k,family,seed):
    rank,terms,_,_ = FAMILIES.get(family,FAMILIES['one triple'])
    if family=='quartic':
        rank,terms = 4,(15,)
    rng = Random(seed)
    rows = mixed_forms(k,rank,rng)
    shift = rng.randrange(1 << rank)
    # Independent quadratic noise, including cross terms with inactive coordinates.
    changes = [rng.randrange(1 << i) for i in range(k)]
    affine = rng.randrange(1 << k)
    constant = rng.randrange(2)
    values = bytearray(1 << k)
    projected = [sum(((row >> i) & 1) << j for j,row in enumerate(rows)) for i in range(k)]
    coordinates = shift
    quadratic = constant
    neighbors = list(changes)
    for i,adjacent in enumerate(changes):
        for bit in core.set_bits(adjacent):
            neighbors[bit.bit_length()-1] |= 1 << i
    x = 0
    for t in range(1 << k):
        if t:
            bit = t & -t
            i = bit.bit_length()-1
            coordinates ^= projected[i]
            quadratic ^= core.parity(neighbors[i] & x) ^ bool(affine & bit)
            x ^= bit
        values[x] = quadratic ^ (sum(coordinates & term == term for term in terms)%2)
    if family=='perturbation':
        values[rng.randrange(len(values))] ^= 1
    return values,rows


def fixture(k,family,seed):
    if family=='corrupt row':
        return prior.fixture(k,'one row',seed)
    values,_ = planted(k,family,seed)
    return prior.prior.prior.prior.previous.scopes_from_correction(k,seed,lambda x,_:values[x])


def signed_fixture(b,family,seed):
    return prior.prior.prior.prior.previous.signed_fixture(b,family,seed,make_scopes=fixture)


def signed(k,family,seed):
    result = base.signed_panel(k+1,family,seed,fixture=signed_fixture,schemes=SCHEMES)
    expected = ['CubicCore'] if family in FAMILIES else []
    if result['routes']['cubic-core']['rules']!=expected:
        raise AssertionError(('raw route',family))
    return result


def hidden(k,family,seed):
    rows,_ = fixture(k,family,seed)
    run = meter()
    result = core.recover(rows,k+1,run)
    if (result is None)!=(family not in FAMILIES):
        raise AssertionError('wrong anonymous scope admission')
    record = dict(inputs=k,family=family,seed=seed,listed_rows=len(rows),work=run.work,peak=run.peak)
    if result is None:
        return dict(record,accepted=False)
    binding,law = result
    locations = {v:divmod(i,4) for i,v in enumerate(binding)}
    for row in rows:
        upper = lower = 0
        for v in row:
            i,d = locations[v]
            upper |= (d//2) << i
            lower ^= d%2
        if core.parity(upper) or law.value(upper,meter())!=lower:
            raise AssertionError('a source row was lost')
    if len(law.forms)!=FAMILIES[family][0]:
        raise AssertionError('hidden rank changed under a shore relabeling')
    return dict(record,accepted=True,rank=len(law.forms),words=law.words)


def packed_table(values):
    data = bytearray((len(values)+7)//8)
    for i,v in enumerate(values):
        data[i//8] |= v << (i%8)
    return int.from_bytes(data,'little')


def axes(k):
    # Independent reference, indexed by ordinary binary truth-table order.
    shifts = (0xaa,0xcc,0xf0)
    count = max(1,(1 << k)//8)
    out = [int.from_bytes(bytes([s])*count,'little') & ((1 << (1 << k))-1) for s in shifts[:k]]
    for i in range(3,k):
        width = 1 << (i-3)
        out.append(int.from_bytes((bytes(width)+b'\xff'*width)*(count//(2*width)),'little'))
    return out


def packed_edges(edges,linear,constant,coords,whole):
    value = whole if constant else 0
    for i,axis in enumerate(coords):
        if linear & (1 << i):
            value ^= axis
        for j in range(i):
            if edges[i] & (1 << j):
                value ^= axis & coords[j]
    return value


def reference_nearest(truth,k,coords):
    # Split on the last named physical bit. Each pair of slices shares the
    # lower-variable homogeneous quadratic and may choose affine parts independently.
    half = 1 << (k-1)
    mask = (1 << half)-1
    axes = [row & mask for row in coords[:-1]]
    slopes = [0]
    for axis in axes:
        slopes += [value ^ axis for value in slopes]
    changes = [a & b for a,b in combinations(axes,2)]
    def best_signs(residual):
        best = half+1
        winners = []
        for slope in slopes:
            error = residual ^ slope
            weight = error.bit_count()
            distance = min(weight,half-weight)
            if distance>best:
                continue
            if distance<best:
                winners.clear()
                best = distance
            if weight==best:
                winners.append(error)
            if half-weight==best:
                winners.append(error ^ mask)
        return best,winners
    best = 2*half+1
    nearest = set()
    background = 0
    for t in range(1 << len(changes)):
        if t:
            background ^= changes[(t & -t).bit_length()-1]
        left,low = best_signs((truth & mask) ^ background)
        right,high = best_signs((truth >> half) ^ background)
        if left+right<best:
            nearest.clear()
            best = left+right
        if left+right==best:
            nearest.update(truth ^ (a | (b << half)) for a in low for b in high)
    return nearest


def check_physical_distance(values,quadratic,slope,constant,expected,run):
    """Scan every original entry in Gray order and verify the lifted quadratic's error count."""
    limbs = (quadratic.edges.arity+63)//64
    run.visit('verify_named_quadratic', len(values)*(14+4*limbs))
    value = constant ^ quadratic.constant
    slope ^= quadratic.slope
    errors = int(value!=values[0])
    x = 0
    for i in range(1,len(values)):
        bit = i & -i
        neighbors = quadratic.edges.neighbors[bit.bit_length()-1]
        value ^= core.parity(neighbors & x) ^ bool(slope & bit)
        x ^= bit
        errors += value!=values[x]
    if errors!=expected:
        raise AssertionError('original truth-table distance check failed')


def direct_distance(values,run):
    """Minimum distance using the physical two-slice algorithm, with no minimizer storage."""
    k = (len(values)-1).bit_length()
    h = k-1
    half = 1 << h
    words = (half+63)//64
    with indexed.workspace(run):
        run.reserve((half+half//2+h*h+8)*(words+2))
        run.visit('pack_named_truth', 8*len(values)+4*words)
        truth = packed_table(values)
        coords = minimizers.truth_axes(h,run)
        mask = (1 << half)-1
        left,right = truth & mask,truth >> half
        slopes = [0]
        for axis in coords:
            run.visit('expand_named_slopes', len(slopes)*(4+words))
            slopes.extend([a ^ axis for a in slopes])
        changes = [a & b for a,b in combinations(coords,2)]
        run.visit('build_named_pair_masks',len(changes)*(4+words))
        best = len(values)
        for t in range(1<<len(changes)):
            run.visit('change_named_quadratic', 8+2*words)
            if t:
                delta = changes[(t & -t).bit_length()-1]
                left ^= delta
                right ^= delta
            total = 0
            for residual in (left,right):
                minimum = half
                for slope in slopes:
                    run.visit('check_named_affine', 5+2*words)
                    weight = (residual ^ slope).bit_count()
                    minimum = min(minimum,weight,half-weight)
                    if minimum==0:
                        break
                total += minimum
                if total>=best:
                    break
            best = min(total,best)
            if best==0:
                break
        return best


def supplied(k,family,seed,*,exhaustive=False):
    values,planted_rows = planted(k,family,seed)
    run = meter(len(values)+4)
    found = next(core.descriptions(values,k,run),None)
    base_run = meter(len(values)+4)
    direct = next(core.anf.descriptions(values,k,base_run),None)
    record = dict(inputs=k,family=family,seed=seed,entries=len(values),acquisition=run.work,peak=run.peak,
                  direct_acquisition=base_run.work,direct_peak=base_run.peak)
    if (found is None)!=(family not in FAMILIES) or (direct is None)!=(found is None):
        raise AssertionError('incorrect supplied admission')
    if found is None:
        return dict(record,accepted=False)
    _,_,law,affine,constant = found
    rank,_,distance,count = FAMILIES[family]
    if len(law.forms)!=rank:
        raise AssertionError('wrong cubic dimension')
    # Both row spaces annihilate exactly the same radical. Inclusion + equal rank suffices.
    pivot_basis = {}
    for row in law.forms:
        core.insert_row(pivot_basis,row,meter(),(k+63)//64)
    for row in planted_rows:
        core.insert_row(pivot_basis,row,meter(),(k+63)//64)
    if len(pivot_basis)!=rank:
        raise AssertionError('wrong essential linear subspace')
    coords = axes(k)
    truth = packed_table(values)
    whole = (1 << (1 << k))-1
    rows = law.background.neighbors if law.background else (0,)*law.arity
    qvalue = packed_edges(rows,law.linear ^ affine,constant,coords,whole)
    parities = []
    for form in law.forms:
        v = 0
        for bit in core.set_bits(form):
            v ^= coords[bit.bit_length()-1]
        parities.append(v)
    predicted = qvalue
    for term in law.triples:
        bits = [parities[b.bit_length()-1] for b in core.set_bits(term)]
        predicted ^= bits[0] & bits[1] & bits[2]
    if predicted!=truth:
        raise AssertionError('recovered physical polynomial differs on the full table')
    search = meter(law.words)
    nearest = minimizers.nearest(law,search)
    if nearest.distance!=distance << (k-rank) or nearest.count!=count:
        raise AssertionError('wrong lifted distance or number of minimizers')
    if exhaustive:
        choices = list(product(range(len(nearest.seeds)),range(1 << rank)))
    else:
        rng = Random(seed+3)
        choices = list(dict.fromkeys((rng.randrange(len(nearest.seeds)),rng.randrange(1<<rank)) for _ in range(12)))
    lifted = set()
    lift_work = lift_peak = verification = verification_peak = 0
    for index,shift in choices:
        step = meter(nearest.words)
        q = nearest.lift(index,shift,step)
        lift_work = max(lift_work,step.work)
        lift_peak = max(lift_peak,step.peak)
        table = packed_edges(q.edges.neighbors,q.slope ^ affine,q.constant ^ constant,coords,whole)
        if table in lifted or (table ^ truth).bit_count()!=nearest.distance:
            raise AssertionError('incorrect or repeated lifted minimizer')
        lifted.add(table)
        audit = meter(len(values)+4+nearest.words+q.edges.words+5+(law.arity+63)//64)
        check_physical_distance(values,q,affine,constant,nearest.distance,audit)
        verification = max(verification,audit.work)
        verification_peak = max(verification_peak,audit.peak)
    if exhaustive and reference_nearest(truth,k,coords)!=lifted:
        raise AssertionError('incomplete nearest list in physical coordinates')
    reference = meter(len(values)+4)
    try:
        baseline_distance = direct_distance(values,reference)
    except LimitReached as exc:
        record['named_distance_only'] = dict(status='unresolved',resource=exc.resource,required=exc.required,
                                             work=reference.work,peak=reference.peak)
    else:
        if baseline_distance!=nearest.distance:
            raise AssertionError('named distance baseline disagrees')
        record['named_distance_only'] = dict(status='complete',distance=baseline_distance,
                                             work=reference.work,peak=reference.peak)
    return dict(record,accepted=True,rank=rank,core_terms=len(law.triples),direct_terms=len(direct[2].terms),
                words=law.words,direct_words=direct[2].words,distance=nearest.distance,nearest=nearest.count,
                gray_steps=nearest.gray_steps,seeds=len(nearest.seeds),search_work=search.work,
                search_peak=search.peak,certificate_words=nearest.words,lifts_checked=len(lifted),
                worst_lift_work=lift_work,lift_peak=lift_peak,original_distance_check=verification,
                distance_check_peak=verification_peak,all_named_quadratics_checked=exhaustive)


def four_groups(m,seed=None):
    # The omitted shore belongs to the fourth equal group. All physical
    # choices of omitted shore have the same number of cubic coefficients.
    n = 4*m
    roles = list(range(n))
    if seed is not None:
        rng = Random(seed)
        rng.shuffle(roles)
    groups = [roles[i:i+m] for i in range(0,n,m)]
    omitted = next(i for i,group in enumerate(groups) if n-1 in group)
    groups[omitted],groups[-1] = groups[-1],groups[omitted]
    terms = [(1<<a) | (1<<b) | (1<<c) for a,b,c in product(*groups[:3])]
    if seed is not None:
        rng.shuffle(terms)
    law = core.anf.Polynomial(n,tuple(terms))
    record = dict(shores=n,group_size=m,seed=seed,listed_terms=len(terms),direct_words=law.words)
    try:
        setup = meter(law.words)
    except LimitReached as exc:
        return dict(record,status='unresolved during source retention',resource=exc.resource,required=exc.required)
    try:
        compact = core.factor(law,setup)
    except LimitReached as exc:
        return dict(record,status='unresolved during acquisition',resource=exc.resource,required=exc.required,
                    acquisition=setup.work,peak=setup.peak)
    columns = [compact.project(1 << i,meter()) for i in range(n)]
    recovered = {frozenset(i for i,col in enumerate(columns) if col==v) for v in set(columns)}
    if recovered!={frozenset(group) for group in groups} or len(compact.forms)!=3:
        raise AssertionError('hidden group multiplicities changed')
    queries = []
    for output_mask,expected in [(2,False),(8,True)]:
        masks = [5]*n
        for i in groups[-1]:
            masks[i] = 1
        masks[-1] = output_mask
        query = dict(output_mask=output_mask,expected=expected)
        for name,description in [('direct',law),('core',compact)]:
            run = meter(description.words)
            try:
                accepted = description.has_scope(masks,run)
            except LimitReached as exc:
                query[name] = dict(status='unresolved',resource=exc.resource,required=exc.required,
                                   work=run.work,peak=run.peak)
            else:
                if accepted!=expected:
                    raise AssertionError('physical four-group restriction changed')
                query[name] = dict(status='complete',work=run.work,peak=run.peak)
        if all(query[name]['status']=='complete' for name in ('direct','core')):
            saving = query['direct']['work']-query['core']['work']
            if saving > 0:
                query['queries_to_repay_factorization'] = ceil(setup.work/saving)
        queries.append(query)
    return dict(record,status='complete',rank=len(compact.forms),core_words=compact.words,
                acquisition=setup.work,peak=setup.peak,queries=queries)


def cut_widths(m):
    k = 4*m-1
    grouped = [i//m for i in range(k)]
    mixed = sorted(range(k),key=lambda i:(i%m,i//m))
    def cut(prefix):
        size = len(prefix)
        counts = Counter(prefix)
        free_left = [g for g in range(4) if counts[g]]
        free_right = [g for g in range(4) if counts[g] < m-int(g==3)]
        def patterns(groups):
            return [sum((1 << g) for i,g in enumerate(groups) if z & (1 << i)) for z in range(1<<len(groups))]
        suffix = patterns(free_right)
        def output(x):
            return 2*core.parity(x) + int(x & 7 == 7)
        return len({tuple(output(x ^ y) ^ low for y in suffix)
                    for x in patterns(free_left) for low in range(1+bool(size))})
    def widths(order):
        def balanced(seq):
            if len(seq)==1:
                return cut(seq)
            mid = len(seq)//2
            return max(cut(seq),balanced(seq[:mid]),balanced(seq[mid:]))
        mid = k//2
        return dict(chain=max(cut(order[:i]) for i in range(1,k)),
                    balanced=max(balanced(order[:mid]),balanced(order[mid:])))
    return dict(shores=k+1,chain_depth=k-1,balanced_depth=(k-1).bit_length(),
                grouped=widths(grouped),interleaved=widths([grouped[i] for i in mixed]))


def domain_audit():
    k = 4
    values,_ = planted(k,'one triple',541803)
    _,_,compact,slope,constant = next(core.descriptions(values,k,meter()))
    coordinates = [[0]*4 for _ in range(k+1)]
    for i,digits in enumerate(product(range(4),repeat=k)):
        upper = sum((digit//2) << j for j,digit in enumerate(digits))
        # Affine terms have been moved to the symbol binding in the stored law.
        low = sum(digits)%2 ^ values[upper] ^ core.parity(upper & slope) ^ constant
        output = 2*core.parity(upper)+low
        for shore,digit in enumerate((*digits,output)):
            coordinates[shore][digit] |= 1 << i
    allowed = [[sum(col[d] for d in range(4) if mask & (1<<d)) for mask in range(16)] for col in coordinates]
    total = feasible = 0
    for masks in product(range(16),repeat=k+1):
        possible = (1 << (4**k))-1
        for i,mask in enumerate(masks):
            possible &= allowed[i][mask]
        if compact.has_scope(masks,meter()) != bool(possible):
            raise AssertionError('incorrect physical domain restriction')
        total += 1
        feasible += bool(possible)
    return dict(inputs=k,restrictions=total,feasible=feasible)


def four_group_outputs(m,seed):
    n = 4*m
    k = n-1
    rng = Random(seed)
    roles = list(range(n))
    rng.shuffle(roles)
    groups = [sum(1<<i for i in roles[j*m:(j+1)*m]) for j in range(4)]
    translations = [x | (core.parity(x)<<k) for x in range(1<<k)]
    if m>2:
        translations = rng.sample(translations,5)
    checked = 0
    for omitted in range(n):
        low = (1 << omitted)-1
        plane = [(x & low) | ((x & ~low)<<1) | (core.parity(x)<<omitted) for x in range(1<<k)]
        for shift in translations:
            values = [int(all(core.parity((x ^ shift) & g) for g in groups[:3])) for x in plane]
            _,_,law,_,_ = next(core.anf.descriptions(values,k,meter()))
            if sum(t.bit_count()==3 for t in law.terms)!=m**3:
                raise AssertionError('term lower bound failed for an output orientation')
            compact = core.factor(law,meter(law.words))
            columns = [compact.project(1<<i,meter()) for i in range(k)]
            columns.insert(omitted,0)
            blocks = {sum(1<<i for i,column in enumerate(columns) if column==v) for v in set(columns)}
            if blocks!=set(groups):
                raise AssertionError('recovered the wrong groups under a hidden output')
            checked += 1
    return dict(shores=n,outputs=n,translations_per_output=len(translations),checked=checked,
                cubic_terms_in_every_basis=m**3)


def limits():
    rows = []
    for k in (7,8,12,24):
        terms = (7,25,97) if k==7 else (7,56,193)
        if k>=12:
            terms = tuple(7 << i for i in range(0,k-2,3))
        p = core.anf.Polynomial(k+1,terms)
        law = core.factor(p,meter(p.words))
        run = meter(law.words)
        try:
            cert = minimizers.nearest(law,run)
        except LimitReached as exc:
            result = dict(status='unresolved',resource=exc.resource,required=exc.required)
        else:
            result = dict(status='complete',distance=cert.distance,count=cert.count)
        rows.append(dict(inputs=k,rank=len(law.forms),work=run.work,peak=run.peak,**result))
    raw,_ = signed_fixture(8,'one triple',31231)
    routes = {}
    for scheme in SCHEMES:
        run = meter()
        try:
            base.signed.compile_signed_nae(raw,run,scheme=scheme)
        except LimitReached as exc:
            routes[scheme] = dict(resource=exc.resource,required=exc.required,work=run.work,peak=run.peak)
        else:
            raise AssertionError('raw retention limit changed')
    return dict(nearest_search=rows,seven_input_raw=dict(clauses=len(raw),routes=routes))


def measure():
    from . import cnf_palette_cubic_core_types as types
    counts = types.rank_three_counts(64)
    direct = [types.direct_physical(k) for k in range(3,9)]
    if any(row['types']!=counts[row['inputs']+1] for row in direct):
        raise AssertionError('physical and signature type counts disagree')
    return dict(signed=[signed(*case) for case in SIGNED],
                hidden=[hidden(k,f,s) for k,f,_ in SIGNED for s in (55801,55802,55803)],
                supplied=[supplied(k,f,619233,exhaustive=k<=7) for k,f in
                          [(4,'quadratic'),(5,'one triple'),(5,'hinge'),(6,'disjoint'),(6,'seven seeds'),
                           (6,'56 seeds'),(7,'three-pair hinge'),(7,'rank-seven extension'),(8,'one triple'),(8,'hinge'),(10,'56 seeds'),(12,'disjoint'),
                           (16,'one triple'),(18,'56 seeds'),(14,'rank-seven extension'),(12,'quartic'),(12,'perturbation')]],
                four_groups=[four_groups(m) for m in (1,2,4,8,12,16,24,32,40,48,49)],
                shuffled_four_groups=[four_groups(m,68129) for m in (8,24,48)],
                domain_audit=domain_audit(),output_audits=[four_group_outputs(m,21461) for m in (1,2,3)],
                widths=[cut_widths(m) for m in (1,2,4,8,16,32)],limits=limits(),
                rank_three_types_by_shores=counts,direct_rank_three_orbits=direct,
                per_request_limits=dict(work=meter().limits.work,storage=meter().limits.storage))


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--timings',action='store_true')
    args = parser.parse_args()
    args.destination.parent.mkdir(parents=True,exist_ok=True)
    if args.timings:
        data = [base.raw_timings(k+1,f,s,fixture=signed_fixture,schemes=SCHEMES)
                for k,f,s in SIGNED if k==6 and f in ('one triple','56 seeds','quartic')]
    else:
        data = measure()
    base.write(args.destination,data)
