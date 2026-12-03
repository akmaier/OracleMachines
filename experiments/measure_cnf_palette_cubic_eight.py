"""Audit the eight-bit cubic partition, mixed block bounds and original-coordinate optima."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
from fractions import Fraction
from functools import lru_cache
from itertools import combinations, combinations_with_replacement, product
from math import prod
import json
from pathlib import Path

from . import cnf_cubic_orbit_count as census
from . import cnf_palette_cubic_paired_slices as paired
from . import cnf_quadratic_cut_width as cuts
from . import measure_cnf_palette_cubic_slice_covers as prior

transport = prior.study.sums.transport
meter = prior.meter
audit = prior.audit
# Essential eight-dimensional representatives, O'Brien and Vojtěchovský, Table 2.
MONOMIALS = (
    '123 345 678', '123 145 178 246', '123 145 268 347', '123 345 567 178',
    '123 145 168 246 257', '123 145 168 347 256', '123 145 168 347 267',
    '123 145 278 356 467', '123 145 178 246 258 347', '123 145 168 347 258 267',
    '123 145 257 278 368 467', '123 145 168 246 257 356 456',
    '123 145 257 258 268 348 467', '123 145 167 178 258 267 347 356',
    '123 145 178 246 258 347 356 456', '123 145 258 356 478 567',
    '123 145 167 246 257 267 368', '123 145 246 468 578',
    '123 145 258 347 368 567', '123 145 457 678',
)
FAMILIES = {i:tuple(sum(1<<(int(c)-1) for c in m) for m in row.split())
            for i,row in enumerate(MONOMIALS,12)}


def audit_local(law, nearest, selector):
    """Slice on another physical hyperplane and scan both affine spectra independently."""
    truth = [sum((x&t)==t for t in law.triples)%2 for x in range(256)]
    # Pick a coordinate different from the chosen normal, preferring full slice rank.
    pairs = list(combinations(audit.coordinates(7),2))
    options = []
    for bit in audit.coordinates(8):
        if bit==selector:
            continue
        coords = [x for x in range(256) if not x&bit]
        low = [truth[x] for x in coords]
        free = audit.derivative_twists(low,7,pairs,essential=False)
        options.append((len(free),bit,coords,free))
    _,bit,points,free = min(options)
    low = audit.table_of(truth[x] for x in points)
    high = audit.table_of(truth[x^bit] for x in points)
    twists = audit.span([audit.table_of((x&p)==p for x in range(128)) for p in free])
    chars = audit.characters(7)
    best = count = 0
    for twist in twists:
        first = [abs(128-2*(low^twist^a).bit_count()) for a in chars]
        second = [abs(128-2*(high^twist^a).bit_count()) for a in chars]
        a,b = max(first),max(second)
        if a+b >= best:
            if a+b>best:
                best,count = a+b,0
            count += first.count(a)*second.count(b)
    count <<= 21-len(free)
    if (best,count)!=(256-2*nearest.distance,nearest.count):
        raise AssertionError('other physical slice disagrees on optimum or number of minimizers')

    # Check every reported seed pointwise and independently gauge each translation orbit.
    whole = audit.table_of(truth)
    canonical = set()
    for err in nearest.seeds:
        coeff = [(whole^err)>>x & 1 for x in range(256)]
        for direction in audit.coordinates(8):
            for x in range(256):
                if x&direction:
                    coeff[x] ^= coeff[x^direction]
        if any(c and x.bit_count()>2 for x,c in enumerate(coeff)) or err.bit_count()!=nearest.distance:
            raise AssertionError('seed fails the original cubic truth table')
        orbit = [err]
        for axis in audit.coordinates(8):
            mask = audit.characters(8)[axis]
            orbit.extend([((v & mask)>>axis) | ((v<<axis)&mask) for v in orbit])
        if len(set(orbit))!=256:
            raise AssertionError('translation orbit is shorter than its essential rank permits')
        canonical.add(min(orbit))
    if len(canonical)!=len(nearest.seeds):
        raise AssertionError('repeated translation orbit')

    derivative_caps = []
    chars = audit.characters(8)
    for direction in range(256):
        d = audit.table_of(v^truth[x^direction] for x,v in enumerate(truth))
        derivative_caps.append(max(abs(256-2*(d^c).bit_count()) for c in chars))
    derivative_caps.sort(reverse=True)
    return dict(selector=bit,quadratic_classes=len(twists),affine_scores=256*len(twists),
                optimum=best,named_count=count,all_seeds_checked=len(canonical),
                energies=[(1<<h)*sum(derivative_caps[:256>>h]) for h in range(9)])


def envelope(weights):
    """Max-product convolution over the codimension assigned to each factor."""
    if weights[0]==1 and all(v*v < 1<<h for h,v in enumerate(weights) if h):
        return dict(all_sizes=True)
    if weights[0]<=1:
        raise ValueError('a marginal envelope needs a separate closure proof')
    prior_weights = weights
    copies = 2
    while True:
        ranks = [h for h in range(4,len(weights)) if weights[h]*prior_weights[h] >= 1<<h]
        if ranks:
            return dict(certified_through=copies-1,first_inconclusive_ranks=ranks)
        prior_weights = [max(weights[j]*prior_weights[h-j] for j in range(h+1))
                         for h in range(len(weights))]
        copies += 1


def interface_checks():
    # An odd sign on three bits is one value flip from an even (quadratic) sign.
    odd = [a for a in range(256) if a.bit_count()%2]
    chars = audit.characters(3)
    walsh = [[8-2*(a^c).bit_count() for c in chars] for a in odd]
    worst = max(abs(sum(-v if b&(1<<i) else v for i,v in enumerate(row)))
                for row in walsh for b in odd)
    if worst!=20:
        raise AssertionError('rank-three signed fiber inequality failed')
    examples = []
    for copies in (2,8,32):
        size = 8*copies
        blocks = [255<<(8*i) for i in range(copies)]
        chain = 0
        level = list(range(copies))
        for i in level[1:]:
            chain = (chain,i)
        while len(level)>1:
            level = list(zip(level[::2],level[1::2]))
        for ports in (3,4):
            neighbors = [0]*size
            for block in range(copies):
                for a in range(ports):
                    neighbors[8*block+a] = sum(1<<(8*b+a) for b in range(copies) if b!=block)
            for shape,tree in (('balanced',level[0]),('chain',chain)):
                run = meter(len(neighbors)*(3+(size+63)//64)+len(blocks)*5)
                result = cuts.inspect_tree(neighbors,blocks,tree,run)
                if result['width']!=ports or result['certified']!=(ports==3):
                    raise AssertionError('wrong physical coupling width')
                examples.append(dict(copies=copies,ports=ports,shape=shape,route=prior.cost(run),**result))
    return dict(odd_signs=len(odd),atom_pair_checks=len(odd)**2,odd_odd_numerator=worst,
                odd_odd_denominator=36,trees=examples)


def block_frontiers(rows):
    @lru_cache(maxsize=None)
    def energies(types):
        if len(types)==1:
            return rows[types[0]]['audit']['energies']
        left,right = energies(types[:-1]),energies(types[-1:])
        return [max(left[h-j]*right[j] for j in range(max(0,h-len(left)+1),min(h,8)+1))
                for h in range(min(17,len(left)+8))]

    examined = 0
    unresolved = []
    for types in combinations_with_replacement(rows,4):
        threshold = prod(rows[i]['audit']['optimum'] for i in types)**2
        examined += 1
        for j,i in enumerate(types):
            left,right = energies((i,)),energies(types[:j]+types[j+1:])
            ranks = [h for h in range(4,9) if left[h]*right[h] >= threshold<<h]
            if not ranks:
                break
        else:
            unresolved.append(types)
    if unresolved!=[(24,24,24,24)]:
        raise AssertionError('unexpected four-block frontier')
    # For type 24 the remaining single-block rank-four energy bound is attained.
    points = audit.span([1,4,16,32])
    origins = audit.span([2,8,64,128])
    terms = FAMILIES[24]
    energy = 16*sum(sum((-1)**sum((x&t)==t for t in terms)
                        for x in (v^p for p in points))**2 for v in origins)
    if energy!=energies((24,))[4]:
        raise AssertionError('flat does not attain the derivative bound')
    local = energies((24,))
    threshold = rows[24]['audit']['optimum']**8
    failing_allocations = [parts for parts in combinations_with_replacement(range(5),3)
                           if sum(parts)==4 and local[4]*prod(local[j] for j in parts)>=threshold<<4]
    pair = [max(local[j]*local[h-j] for j in range(max(0,h-8),min(h,8)+1)) for h in range(17)]
    balanced_ranks = [h for h in range(4,17) if pair[h]**2>=threshold<<h]
    if failing_allocations!=[(0,2,2)] or balanced_ranks!=[4]:
        raise AssertionError('unexpected allocations for the exceptional tuple')
    # An unexcluded singleton cut forces each nonzero pair map to have rank two.
    # Two distinct incident image planes must be complementary. Enumerate equality
    # patterns of those planes (labels are local to a vertex).
    vertices = set(range(4))
    edges = list(combinations(range(4),2))
    patterns = Counter()
    for mask in range(1<<len(edges)):
        adj = [[] for _ in vertices]
        for i,(a,b) in enumerate(edges):
            if mask>>i & 1:
                adj[a].append(b)
                adj[b].append(a)
        if min(map(len,adj))<2:
            continue
        choices = [[(0,1)] if len(a)==2 else [(0,0,1),(0,1,0),(0,1,1),(0,1,2)] for a in adj]
        for labels in product(*choices):
            colors = [dict(zip(neighbors,values)) for neighbors,values in zip(adj,labels)]
            def independent(side,opposite):
                return any(len({colors[v][w] for w in opposite if w in colors[v]})==2 for v in side)
            for other in (1,2,3):
                left = {0,other}
                right = vertices-left
                if independent(left,right) and independent(right,left):
                    break
            else:
                raise AssertionError('plane arrangement survives all balanced cuts')
            patterns[mask.bit_count()] += 1
    four = dict(multisets=examined,single_cut_certified=examined-len(unresolved),
                single_cut_unresolved=unresolved,single_cut_remaining_ranks=[h for h in range(4,9) if
                energies((24,))[h]*energies((24,24,24))[h] >= rows[24]['audit']['optimum']**8<<h],
                local_rank_four_energy=energy,data_directions=[1,4,16,32],
                single_cut_allocations=failing_allocations,balanced_candidate_ranks=balanced_ranks,
                plane_patterns_excluded=dict(patterns),certified_after_all_cuts=examined)
    examined = 0
    remaining = []
    for types in combinations_with_replacement(rows,5):
        examined += 1
        # Type 12 is an independent five-bit hinge and three-bit monomial.
        # Both separate strictly from any partner, leaving a certified quartet.
        if 12 in types:
            continue
        threshold = prod(rows[i]['audit']['optimum'] for i in types)**2
        for indices in (*combinations(range(5),1),*combinations(range(5),2)):
            left = energies(tuple(types[j] for j in indices))
            right = energies(tuple(v for j,v in enumerate(types) if j not in indices))
            if all(left[h]*right[h]<threshold<<h for h in range(4,len(left))):
                break
        else:
            remaining.append(types)
    return four,dict(multisets=examined,certified=examined-len(remaining),unresolved=remaining)


def withheld_table():
    terms = FAMILIES[25]
    _,_,groups,noise = prior.study.fixture(8,terms,8,1,93409,'linear')
    packed = prior.study.physical_truth(8,terms,groups,noise)
    values = bytearray((packed>>x)&1 for x in range(256))
    run = meter(len(values)+4)
    with closing(prior.core.descriptions(values,8,run)) as options:
        _,_,law,slope,const = next(options)
    run.reserve(law.words)
    acquire = run.work
    nearest,report = paired.nearest(law,run)
    run.reserve(nearest.words)
    solved = run.work
    for i in range(6):
        q = nearest.lift(i*(len(nearest.seeds)-1)//5,37*i,run)
        distance = sum(b ^ q.value(x,run) ^ prior.core.parity(x&slope) ^ const
                       for x,b in enumerate(values))
        if distance!=nearest.distance:
            raise AssertionError('withheld truth table fails physical lift')
    if (nearest.distance,nearest.count)!=(88,28672):
        raise AssertionError('cold recovery from withheld table disagrees with orbit')
    values[57] ^= 1
    control = meter(len(values)+4)
    with closing(prior.core.descriptions(values,8,control)) as options:
        if next(options,None) is not None:
            raise AssertionError('accepted noncubic one-entry perturbation')
    return dict(acquisition_work=acquire,solve_work=solved-acquire,six_lifts_and_checks=run.work-solved,
                combined=prior.cost(run),distance=distance,count=nearest.count,slice=report,
                single_entry_control=dict(status='declined',**prior.cost(control)))


def measure():
    catalog,rows,keys,weights = {},{},{},{}
    for name,terms in FAMILIES.items():
        law = prior.find.law_for(terms)
        if len(law.forms)!=8:
            raise AssertionError('eight-bit representative has an inessential direction')
        run = meter(law.words)
        nearest,report = paired.nearest(law,run)
        catalog[name] = nearest
        scan = meter(law.words)
        try:
            paired.minima.nearest(law,scan)
        except prior.study.previous.LimitReached as exc:
            fresh = dict(resource=exc.resource,required=exc.required,**prior.cost(scan))
        else:
            raise AssertionError('expected flat enumeration above the budget')
        bound_run = meter(nearest.words)
        cert = prior.study.sums.coupling_certificate(nearest,2,bound_run)
        verification = audit_local(law,nearest,report['normal'])
        energies = cert['flat_energy_bounds']
        if verification['energies']!=energies:
            raise AssertionError('direct derivative characters disagree with rank caps')
        weights[name] = [Fraction(e,verification['optimum']**2) for e in energies]
        index_run = meter(law.words)
        index_run.reserve(256*256*3+256*220)
        table,radicals = transport.contraction_table(law,index_run)
        key = tuple(sorted(Counter(transport.incidence_signatures(table,radicals,index_run)).items()))
        if key in keys:
            raise AssertionError('eight-bit representatives have overlapping invariants')
        keys[key] = name
        rows[name] = dict(terms=terms,slice=report,fit=prior.cost(run),cold_flat_scan=fresh,
                          derivative_check=prior.cost(bound_run),incidence_index=prior.cost(index_run),
                          audit=verification,closure=envelope(weights[name]))
    orbits = {n:census.count_orbits(n) for n in (6,7,8,9)}
    if len(keys)+orbits[7]['orbits']!=orbits[8]['orbits']:
        raise AssertionError('representatives do not exhaust the eight-bit orbit count')
    worst = [max(v) for v in zip(*weights.values())]
    pair_margins = {}
    for h in range(3,9):
        ratio,source = max((w[h]**2/(1<<h),i) for i,w in weights.items())
        if ratio>=1:
            raise AssertionError('eight-bit pair with unresolved cross rank')
        pair_margins[h] = dict(type=source,squared_ratio=str(ratio))

    projections = {}
    previous_results = json.loads((prior.DIRECTORY/'build.json').read_bytes())
    for name,row in previous_results['eight_bit_extension_minima'].items():
        target = prior.find.law_for(row['attaining_extension'])
        run = meter(target.words)
        run.reserve(256*256*3+256*220)
        tab,colors = transport.contraction_table(target,run)
        key = tuple(sorted(Counter(transport.incidence_signatures(tab,colors,run)).items()))
        source = keys[key]
        if rows[source]['audit']['optimum']!=row['alternate_slice_check']:
            raise AssertionError('extension disagrees with identified orbit')
        match = meter(target.words+catalog[source].words)
        donor = catalog[source].law
        matrix = transport.tensor_map(donor,target,match)
        if matrix is None:
            raise AssertionError('incidence class lacks an explicit linear equivalence')
        images = paired.symmetry.point_images(matrix,8,match)
        delta = paired.symmetry.quadratic_delta(donor,images,paired.minima.truth_axes(8,match),
                                                match,other=target)
        projections[name] = dict(type=source,index=prior.cost(run),matrix=matrix,
                                 quadratic_difference=delta,checked_equivalence=prior.cost(match))
    cases = []
    for names,k,mode,seed,table in (([25,28],16,'linear',93100,True),
                                   ([15,23,31],24,'linear',93101,False),
                                   ([15,23,31,15],32,'permutation',93102,False),
                                   ([15,23,31,15],32,'linear',93103,False)):
        cases.append(prior.mixed_product(names,k,mode,seed,catalog,table=table,families=FAMILIES))
    four,five = block_frontiers(rows)
    return dict(donors=rows,orbit_counts=orbits,mixed_envelope=envelope(worst),
                all_size_donors=[i for i in rows if rows[i]['closure'].get('all_sizes')],
                pair_margins=pair_margins,extension_types=projections,hidden=cases,
                four_blocks=four,five_blocks=five,rank_three_interface=interface_checks(),
                withheld_table=withheld_table())


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    args = parser.parse_args()
    args.destination.parent.mkdir(parents=True,exist_ok=True)
    args.destination.write_text(json.dumps(measure(),indent=2,sort_keys=True)+'\n')
