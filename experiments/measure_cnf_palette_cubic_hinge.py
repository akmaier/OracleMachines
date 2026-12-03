"""Measure hidden selector recovery and exhaust the cross terms of a heterogeneous pair."""
from argparse import ArgumentParser
from contextlib import closing
from itertools import combinations
import json
from math import comb
from pathlib import Path
from random import Random

from . import cnf_palette_cubic_hinge as hinge
from . import measure_cnf_palette_cubic_sums as sums

previous = sums.previous
core = sums.core
meter = sums.meter
cost = sums.cost


def terms_for(pairs):
    return tuple(1 | (6 << (2*i)) for i in range(pairs))


def mixed_pair():
    """Exhaust joint quadratics for xyz and a five-bit hinge using the exact three-bit sum."""
    k = 5
    terms = terms_for(2)
    polynomial,affine,groups,noise = sums.fixture(k,terms,k,1,91300,'linear')
    partner = sums.physical_truth(k,terms,groups,noise)
    n = 1<<k
    full = (1<<n)-1
    hyperplanes = [(sum(1<<y for y in range(n) if core.parity(y&row)==b),row,b)
                   for row in range(1,n) for b in (0,1)]
    flats = [{full:()}]
    for rank in range(1,4):
        level = {}
        for parent,equations in flats[-1].items():
            for hyperplane,row,b in hyperplanes:
                domain = parent & hyperplane
                if domain.bit_count()==n >> rank and domain not in level:
                    level[domain] = (*equations,(row,b))
        flats.append(level)
    # Every quadratic on the last five bits, with the irrelevant global sign omitted.
    coordinates = previous.axes(k)
    monomials = [1<<i for i in range(k)]
    columns = list(coordinates)
    for i,j in combinations(range(k),2):
        monomials.append((1<<i)|(1<<j))
        columns.append(coordinates[i]&coordinates[j])
    errors = []
    support = partner
    for step in range(1<<len(columns)):
        if step:
            support ^= columns[(step & -step).bit_length()-1]
        errors.append((support,2*(n-2*support.bit_count())))
    results = []
    for rank,level in enumerate(flats):
        domains = dict(level)
        if rank<3:
            # Inconsistent affine system. Set the unused output bit to one.
            domains[0] = (*next(iter(level.values())),(0,1))
        best = -1
        for domain,equations in domains.items():
            start = 8*domain.bit_count()
            for step,(support,twice_sum) in enumerate(errors):
                score = start-16*(support & domain).bit_count()-twice_sum
                if abs(score)>best:
                    best = abs(score)
                    winner = (step,equations,score)
        step,equations,score = winner
        gray = step^(step>>1)
        quadratic = [m for j,m in enumerate(monomials) if gray & (1<<j)]
        # Re-evaluate the maximizing joint polynomial on the original 256 named points.
        checked = 0
        for y in range(n):
            z = sum((core.parity(y&row)^b)<<j for j,(row,b) in enumerate(equations))
            qy = sum((y&m)==m for m in quadratic)%2
            fy = polynomial.value(y,meter()) ^ core.parity(y&affine)
            if fy != ((partner>>y)&1):
                raise AssertionError('partner polynomial disagrees with original fixture')
            for x in range(8):
                phase = (x==7)^fy^qy^core.parity(x&z)^core.parity(z)
                checked += 1-2*phase
        if checked!=score:
            raise AssertionError('physical mixed-pair witness disagrees with exhaustive score')
        results.append(dict(rank=rank,nonempty_flats=len(level),flat_quadratic_comparisons=len(domains)*len(errors),
                            max_absolute_correlation=best,checked_signed_correlation=checked,
                            equations=equations,partner_quadratic=quadratic))
    return dict(block_inputs=[3,5],partner_nonlinear=polynomial.terms,partner_slope=affine,
                nonconstant_quadratic_coefficients=36,physical_checks_per_winner=256,cross_ranks=results)


def audit_lift(k,poly,slope,constant,model,index,q,run):
    """Check every coefficient through degree three by evaluating the original named input."""
    limbs = (k+63)//64
    run.reserve(len(poly.terms)*(6+limbs)+20)
    run.visit('index_source_hinge_terms',len(poly.terms)*(6+2*limbs)+6)
    source = set(poly.terms)  # fixture and table compiler both emit canonical supports
    shift = index>>1
    for degree in range(4):
        for chosen in combinations(range(k),degree):
            x = sum(1<<i for i in chosen)
            want = core.parity(x&slope)^constant
            sub = x
            while sub:
                want ^= sub in source
                sub = (sub-1)&x
            error = 0
            for i,(left,right) in enumerate(model.pairs):
                u = core.parity(x&left)^((shift>>(2*i))&1)
                v = core.parity(x&right)^((shift>>(2*i+1))&1)
                error ^= u&v
            run.visit('audit_named_hinge_error',12+(1<<degree)*(4+limbs)+len(model.pairs)*(12+5*limbs))
            if want != (q.value(x,run)^((core.parity(x&model.selector)^(index&1))&error)):
                raise AssertionError('incorrect physical error polynomial')


def check_expansion(poly,slope,constant,model,index,q,run):
    """Independently multiply the translated pair factors and check the whole physical ANF."""
    k = poly.arity-1
    limbs = (k+64)//64
    run.reserve((k+10)*(5+limbs))
    basis = {}
    core.insert_row(basis,model.selector,run,limbs)
    for left,right in model.pairs:
        core.insert_row(basis,left,run,limbs)
        core.insert_row(basis,right,run,limbs)
    if len(basis)!=2*len(model.pairs)+1 or any(v>>k for v in basis.values()):
        raise ValueError('invalid physical hinge coordinates')
    def toggle(terms,term):
        run.visit('xor_hinge_anf_support',7+2*limbs)
        if term in terms:
            terms.remove(term)
            run.release(7+limbs)
        else:
            run.reserve(7+limbs)
            terms.add(term)
    delta = set()
    for term in poly.terms:
        toggle(delta,term)
    for bit in core.set_bits(slope^q.slope):
        toggle(delta,bit)
    if constant^q.constant:
        toggle(delta,0)
    for i,adjacent in enumerate(q.edges.neighbors):
        run.visit('read_named_hinge_edges',5+limbs)
        bit = 1<<i
        for other in core.set_bits(adjacent & (bit-1)):
            toggle(delta,bit|other)
    inner = set()
    shift = index>>1
    for left,right in model.pairs:
        for a in core.set_bits(left):
            for b in core.set_bits(right):
                toggle(inner,a|b)
        if shift&1:
            for b in core.set_bits(right):
                toggle(inner,b)
        if shift&2:
            for a in core.set_bits(left):
                toggle(inner,a)
        if (shift&3)==3:
            toggle(inner,0)
        shift >>= 2
    for term in inner:
        if index&1:
            toggle(delta,term)
        for b in core.set_bits(model.selector):
            toggle(delta,b|term)
    if delta:
        raise ValueError('source differs from the proposed quadratic and translated error')


def compare(k,pairs,seed,mixing,*,table=False):
    width = 2*pairs+1
    terms = terms_for(pairs)
    poly,slope,groups,noise = sums.fixture(k,terms,width,1,seed,mixing)
    constant = seed%2
    truth = None
    if k<=16:
        truth = sums.physical_truth(k,terms,groups,noise)
        if constant:
            truth ^= (1<<(1<<k))-1
    data = dict(inputs=k,pairs=pairs,seed=seed,mixing=mixing,input_format='truth table' if table else 'polynomial')
    source_words = poly.words+3
    if table:
        values = bytearray((truth>>x)&1 for x in range(1<<k))
        source_words = len(values)+4
        extraction = meter(source_words)
        with closing(core.anf.descriptions(values,k,extraction)) as descriptions:
            _,_,poly,slope,constant = next(descriptions)
        data['table_to_anf'] = cost(extraction)
        source_words += poly.words+3
    run = meter(source_words)
    found = hinge.recover(poly,run,slope=slope,constant=constant)
    if found is None or len(found.pairs)!=pairs or found.count!=(1<<width):
        raise AssertionError('incorrect hidden hinge')
    if pairs>1 and found.selector!=groups[0][0]:
        raise AssertionError('unique selector differs from planted parity')
    data.update(nonlinear_terms=len(poly.terms),source_words=source_words,recognition=cost(run),
                descriptor_words=found.words,count=found.count,distance=found.distance)
    baseline = meter(source_words)
    try:
        law = core.factor(poly,baseline)
        baseline.reserve(law.words)
        nearest = sums.minima.nearest(law,baseline)
    except previous.LimitReached as exc:
        data['generic_search'] = dict(status='unresolved',resource=exc.resource,required=exc.required,**cost(baseline))
    else:
        if found.distance!=nearest.distance or found.count!=nearest.count:
            raise AssertionError('generic nearest search disagrees')
        data['generic_search'] = dict(status='complete',**cost(baseline))
    rng = Random(seed+8)
    indices = range(found.count) if width<=7 else sorted({0,found.count-1,*(rng.randrange(found.count) for _ in range(8))})
    outputs = set()
    largest = 0
    for index in indices:
        lift = meter(source_words+found.words)
        q = found.lift(index,lift)
        largest = max(largest,lift.work)
        key = (q.edges.neighbors,q.slope,q.constant)
        if key in outputs:
            raise AssertionError('repeated indexed explanation')
        outputs.add(key)
        if truth is not None:
            packed = previous.packed_edges(*key,previous.axes(k),(1<<(1<<k))-1)
            if (packed^truth).bit_count()!=found.distance:
                raise AssertionError('wrong physical Hamming distance')
    checking = meter(source_words+found.words+q.edges.words+5)
    try:
        audit_lift(k,poly,slope,constant,found,index,q,checking)
    except previous.LimitReached as exc:
        audited = dict(status='unresolved',resource=exc.resource,required=exc.required,**cost(checking))
    else:
        audited = dict(status='complete',evaluations=sum(comb(k,i) for i in range(4)),**cost(checking))
    expansion = meter(source_words+found.words+q.edges.words+5)
    check_expansion(poly,slope,constant,found,index,q,expansion)
    return dict(data,coefficient_expansion=cost(expansion),indexed_lifts=len(outputs),largest_lift_work=largest,one_lift_audit=audited,
                complete_cube_per_lift=(1<<k) if truth is not None else 0)


def structural_checks():
    result = []
    for h in (1,2,3,4,8):
        width = 2*h+1
        poly = core.anf.Polynomial(width+1,terms_for(h))
        law = core.factor(poly,meter())
        run = meter(law.words)
        # The center routine streams equations into at most width squared packed pivots.
        square = width*width
        run.reserve((square+6)*(10+3*((square+63)//64))+(width+8)**2*(6+(width+63)//64))
        rows = sums.sums.transport.contraction_rows(law,run)
        center = sums.sums.center(rows,run)
        identity = sum(1<<(i*(width+1)) for i in range(width))
        if center!=[identity]:
            raise AssertionError('unexpected center of selected sum of pairs')
        # Put t and all left endpoints in the prefix and all right endpoints in the suffix.
        residuals = {sum((t & core.parity(u&v))<<v for v in range(1<<h))
                     for t in (0,1) for u in range(1<<h)}
        if len(residuals)!=1<<h:
            raise AssertionError('residual count disagrees with bilinear pairing')
        result.append(dict(pairs=h,essential_rank=len(law.forms),center_dimension=len(center),
                           center_check=cost(run),prefix_residuals=len(residuals),
                           grouped_balanced_depth=2+(h-1).bit_length(),grouped_edge_bits=1))
    return result


def two_selector_bound(terms):
    """Exhaust all polar twists on four non-selector bits and check radicals at equality."""
    bits = [1<<i for i in range(4)]
    pairs = [a|b for a,b in combinations(bits,2)]
    slices = []
    for t in range(4):
        active = [term>>2 for term in terms if (term&3)&t]
        if any((term&3).bit_count()!=1 or (term>>2).bit_count()!=2 for term in terms):
            raise AssertionError('unexpected selector support')
        slices.append(sum(1<<j for j,p in enumerate(pairs) if active.count(p)%2))
    kernels = []
    for code in range(64):
        edges = [p for j,p in enumerate(pairs) if code&(1<<j)]
        def value(z):
            return sum((z&p)==p for p in edges)%2
        kernels.append({z for z in range(16) if all(value(z^e)^value(z)^value(e)==0 for e in bits)})
    caps = []
    for twist in range(64):
        radicals = [kernels[twist^s] for s in slices]
        half_ranks = [(4-(len(radical).bit_length()-1))//2 for radical in radicals]
        bound = sum(16>>a for a in half_ranks)
        caps.append(bound)
        if bound==28:
            span = {0}
            for radical in radicals:
                span = {x^y for x in span for y in radical}
            if len(span)!=16:
                raise AssertionError('tight slices leave a possible partner cross term')
    local = sum((-1)**(sum((x&t)==t for t in terms)%2) for x in range(64))
    if max(caps)!=local or local!=28:
        raise AssertionError('unattained two-selector bound')
    return dict(local_correlation=local,selector_slices=slices,twist_bounds={str(b):caps.count(b) for b in sorted(set(caps))},
                tight_radicals_span=4)


def six_bit_coverage():
    from . import audit_cnf_cubic_sum_certificate as independent
    from . import cnf_palette_cubic_phase_certificate as phase
    from . import cnf_palette_cubic_types as types
    source = (Path(__file__).parent/'results/cnf-palette-cubic-hinge/six-bit-walsh.json').read_bytes()
    run = meter(2*len(source)+40)
    run.visit('decode_phase_certificate',8*len(source))
    proof = json.loads(source)
    routes = []
    for row in types.tensor_census(6)['classes']:
        terms = tuple(row['triples'])
        poly = core.anf.Polynomial(7,terms)
        if not terms:
            method = 'quadratic'
        elif hinge.recover(poly,meter()) is not None:
            method = 'one selector'
        elif len(terms)==2 and not terms[0]&terms[1]:
            method = 'two independent triples'
        elif set(terms)==set(proof['triples']):
            law = core.factor(poly,meter())
            run.reserve(law.words)
            nearest,checked = phase.compile_donor(law,proof,run)
            audit = independent.audit(proof)
            if nearest.count!=row['nearest'] or nearest.distance!=row['distance']:
                raise AssertionError('Walsh proof disagrees with six-bit exhaustion')
            if audit['quotient_sizes']!={r:c['classes'] for r,c in checked['representatives'].items()}:
                raise AssertionError('the two quotient covers disagree')
            method = 'integer Walsh proof'
        else:
            slices = two_selector_bound(terms)
            if 64-2*row['distance']!=slices['local_correlation']:
                raise AssertionError('two-selector result disagrees with six-bit exhaustion')
            method = 'two selectors'
        routes.append(dict(terms=terms,method=method,essential_rank=row['contraction_rank'],
                           named_parts=row['named_parts'],local_six_bit_bias=64-2*row['distance']))
    if len(routes)!=6 or sum(r['named_parts'] for r in routes)!=1<<20:
        raise AssertionError('incomplete six-bit classification')
    return dict(classes=routes,withheld_routing=route_mixed_tables(routes),two_selector=slices,walsh_proof_bytes=len(source),
                walsh_verification=cost(run),walsh_integer_checks=audit)


def route_mixed_tables(classes):
    """Use only the supplied truth table to assign a proved class and check its distance."""
    from . import cnf_palette_cubic_transport as transport
    donors = []
    build = meter()
    for row in classes:
        poly = core.anf.Polynomial(7,tuple(row['terms']))
        build.reserve(poly.words)
        donor = core.factor(poly,build)
        build.reserve(donor.words+6)
        build.release(poly.words)
        donors.append(donor)
    catalog_words = sum(d.words+6 for d in donors)
    cases = []
    for index,row in enumerate(classes):
        k = 8
        seed = 92191+index
        terms = row['terms']
        _,_,groups,noise = sums.fixture(k,terms,6,1,seed,'linear')
        truth = sums.physical_truth(k,terms,groups,noise)
        table = bytearray((truth>>x)&1 for x in range(1<<k))
        source = len(table)+4
        read = meter(source)
        with closing(core.descriptions(table,k,read)) as descriptions:
            _,_,law,_,_ = next(descriptions)
        run = meter(source+law.words+catalog_words)
        for attempted,donor in enumerate(donors,1):
            run.visit('inspect_proved_cubic',4)
            matrix = transport.tensor_map(donor,law,run)
            if matrix is None:
                continue
            rank = len(law.forms)
            run.reserve((rank+12)*(1<<rank)+10*rank*rank+12)
            axes = sums.minima.truth_axes(rank,run)
            images = transport.symmetry.point_images(matrix,rank,run)
            transport.symmetry.quadratic_delta(donor,images,axes,run,other=law)
            break
        else:
            raise AssertionError('missing six-bit class')
        fresh = meter(source+law.words)
        nearest = sums.minima.nearest(law,fresh)
        if attempted!=index+1 or (1<<k)-2*nearest.distance!=row['local_six_bit_bias']<<(k-6):
            raise AssertionError('held-out routing or physical distance disagreement')
        cases.append(dict(seed=seed,inputs=k,method=row['method'],donors_tried=attempted,
                          read=cost(read),route_and_check=cost(run),fresh_search=cost(fresh)))
    return dict(catalog_words=catalog_words,build_from_six_representatives=cost(build),cases=cases)


def signed():
    result = previous.base.signed_panel(6,'hinge',3114,fixture=previous.signed_fixture,schemes=('explicit','cubic'))
    raw,_ = previous.signed_fixture(6,'hinge',3114)
    profile = previous.base.signed.compile_signed_nae(raw,meter(),scheme='cubic')
    poly = profile.table.factors[0][2]
    run = meter(profile.words)
    model = hinge.recover(poly,run)
    if model is None or model.distance!=6 or model.count!=32:
        raise AssertionError('failed to recognize correction from signed source')
    data = dict(recognize=cost(run),distance=model.distance,count=model.count)
    lift = meter(profile.words+model.words)
    q = model.lift(model.count-1,lift)
    check = meter(profile.words+model.words+q.edges.words+5)
    audit_lift(5,poly,0,0,model,model.count-1,q,check)
    data.update(lift=cost(lift),verify=cost(check))
    result['quadratic_explanation_of_compiled_factor'] = data
    return result


def measure():
    cases = [(3,1,'linear',True),(6,2,'linear',True),(7,3,'linear',True),
             (12,4,'linear',True),(16,7,'linear',False),(25,12,'linear',False),
             (41,20,'linear',False),(65,32,'permutation',False),(65,32,'linear',False)]
    controls = []
    for name in ('disjoint','seven seeds','56 seeds','rank-seven extension'):
        k,terms,_,_ = previous.FAMILIES[name]
        poly,_,_,_ = sums.fixture(k,terms,k,1,91401,'linear')
        run = meter(poly.words)
        if hinge.recover(poly,run) is not None:
            raise AssertionError('spurious hinge selector')
        controls.append(dict(family=name,status='declined',recognition=cost(run)))
    return dict(cases=[compare(k,h,91301+i,mixing,table=table) for i,(k,h,mixing,table) in enumerate(cases)],
                nonhinge_controls=controls,structural_checks=structural_checks(),six_bit_coverage=six_bit_coverage(),
                mixed_pair=mixed_pair(),signed=signed(),
                limits=dict(work=meter().limits.work,storage=meter().limits.storage))


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    args = parser.parse_args()
    args.destination.write_text(json.dumps(measure(),sort_keys=True,indent=2)+'\n')
