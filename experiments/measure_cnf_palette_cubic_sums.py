"""Measure certification, hidden block recovery and lifting for sums of cubic corrections."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations, product
import json
from math import comb, prod
from pathlib import Path
from random import Random

from . import cnf_palette_cubic_sums as sums
from . import cnf_palette_cubic_phase_certificate as phase
from . import measure_cnf_palette_cubic_core as previous

core = sums.core
meter = previous.meter
minima = sums.minima


def cost(run):
    return dict(work=run.work,peak_words=run.peak)


PROOF = Path(__file__).parent/'results/cnf-palette-cubic-sums/walsh-certificate.json'


def load_proved_donor(law):
    source = PROOF.read_bytes()
    run = meter(law.words+len(source)+8)
    # Charge one word per serialized byte plus space for decoded atom records.
    # Each record takes far fewer words than its decimal JSON representation.
    run.reserve(len(source)+8)
    run.visit('decode_phase_certificate',8*len(source))
    nearest,proof = phase.compile_donor(law,json.loads(source),run)
    return nearest,dict(verify_and_extract=cost(run),proof_bytes=len(source),**proof)


def donor(family):
    width,terms,_,_ = previous.FAMILIES[family]
    polynomial = core.anf.Polynomial(width+1,terms)
    factoring = meter(polynomial.words)
    law = core.factor(polynomial,factoring)
    search = meter(law.words)
    nearest = minima.nearest(law,search)
    audit = meter(nearest.words)
    proof = sums.coupling_certificate(nearest,5,audit)
    if proof['certified_through']<2:
        raise AssertionError('insufficient two-copy certificate')
    return nearest,dict(family=family,factor=cost(factoring),search=cost(search),
                        certificate=cost(audit),words=nearest.words,**proof)


def fixture(k,terms,width,copies,seed,mixing,perturb=False):
    rng = Random(seed)
    roles = list(range(k))
    rng.shuffle(roles)
    forms = previous.mixed_forms(k,width*copies,rng) if mixing=='linear' else [1<<i for i in roles]
    groups = [forms[i*width:(i+1)*width] for i in range(copies)]
    # Add an arbitrary physical quadratic, including edges between different blocks.
    noise = [(1<<i)|(1<<j) for i,j in combinations(range(k),2) if rng.getrandbits(1)]
    supports = set(noise)
    for group in groups:
        for term in terms:
            factors = [group[b.bit_length()-1] for b in core.set_bits(term)]
            for a,b,c in product(*(core.set_bits(f) for f in factors)):
                supports.symmetric_difference_update((a|b|c,))
    affine = sum(t for t in supports if t.bit_count()==1)
    if perturb:
        supports.symmetric_difference_update((7,))
    poly = core.anf.Polynomial(k+1,tuple(sorted(t for t in supports if t.bit_count()>=2)))
    return poly,affine,groups,noise


def physical_truth(k,terms,groups,noise):
    axes = previous.axes(k)
    truth = 0
    for term in noise:
        i,j = (b.bit_length()-1 for b in core.set_bits(term))
        truth ^= axes[i] & axes[j]
    for group in groups:
        parities = []
        for f in group:
            column = 0
            for b in core.set_bits(f):
                column ^= axes[b.bit_length()-1]
            parities.append(column)
        for t in terms:
            a,b,c = (parities[v.bit_length()-1] for v in core.set_bits(t))
            truth ^= a & b & c
    return truth


def masked_point(x,terms,groups,noise):
    v = sum((x&t)==t for t in noise)%2
    for group in groups:
        z = sum(core.parity(x&f)<<i for i,f in enumerate(group))
        v ^= sum((z&t)==t for t in terms)%2
    return v


def verify_coefficients(blocks,choices,q,slope,constant,source,source_affine,run,*,table):
    """Audit the original cubic and a proposed error generator through degree three."""
    k = blocks.law.arity-1
    r = len(blocks.donor.law.forms)
    if not table:
        run.reserve(len(source)*(5+(k+63)//64))
        run.visit('index_source_coefficients',len(source)*(4+(k+63)//64))
        source = set(source)
    for degree in range(4):
        for indices in combinations(range(k),degree):
            x = sum(1<<i for i in indices)
            if table:
                target = source[x]
            else:
                target = core.parity(x&source_affine)
                sub = x
                while sub:
                    target ^= sub in source
                    sub = (sub-1)&x
            run.visit('check_source_coefficient',10+(1<<degree)*4)
            found = q.value(x,run)^core.parity(x&slope)^constant
            for donor,fs,(i,shift) in zip(blocks.donors,blocks.forms,choices):
                run.visit('check_lifted_error_polynomial',8+r*(5+(k+63)//64))
                z = sum(core.parity(x&f)<<j for j,f in enumerate(fs))
                found ^= (donor.seeds[i]>>(z^shift))&1
            if found!=target:
                raise AssertionError('failed original-coordinate cubic identity')


def test_instance(family,copies,k,mixing,seed,nearest,certified_through,*,table=False,perturb=False):
    r,terms,_,_ = previous.FAMILIES[family]
    poly,source_affine,groups,noise = fixture(k,terms,r,copies,seed,mixing,perturb)
    affine = source_affine
    if k<=18:
        truth = physical_truth(k,terms,groups,noise)
    if table:
        if perturb:
            raise ValueError('perturbation control uses polynomial input')
        values = bytearray((truth>>x)&1 for x in range(1<<k))
        retained = len(values)+4
        setup = meter(retained)
        _,_,law,affine,constant = next(core.descriptions(values,k,setup))
    else:
        retained = poly.words
        setup = meter(retained)
        law = core.factor(poly,setup)
        constant = 0
    run = meter(retained+law.words+nearest.words)
    data = dict(family=family,copies=copies,inputs=k,core_rank=len(law.forms),
                input_format='truth table' if table else 'polynomial',mixing=mixing,
                seed=seed,perturb=perturb,source_words=retained,acquire=cost(setup))
    baseline = meter(retained+law.words)
    try:
        direct = minima.nearest(law,baseline)
    except previous.LimitReached as exc:
        data['cold_search'] = dict(status='unresolved',resource=exc.resource,required=exc.required,**cost(baseline))
    else:
        data['cold_search'] = dict(status='complete',distance=direct.distance,count=direct.count,**cost(baseline))
    try:
        blocks = sums.recover(law,nearest,run)
    except previous.LimitReached as exc:
        return dict(data,status='unresolved',resource=exc.resource,required=exc.required,recovery=cost(run))
    if (blocks is None)!=perturb:
        raise AssertionError(('incorrect block recovery',data))
    if blocks is None:
        return dict(data,status='declined',recovery=cost(run))
    size = 1<<k
    local_bias = (1<<r)-2*(nearest.distance>>(nearest.law.arity-1-r))
    difference = (size-(local_bias**copies << (k-r*copies)))//2
    if data['cold_search']['status']=='complete' and difference!=direct.distance:
        raise AssertionError('cold distance mismatch')
    rng = Random(seed+55)
    seen = set()
    lift_cost = scan_cost = coefficient_work = coefficient_peak = 0
    for _ in range(10):
        choices = [(rng.randrange(len(nearest.seeds)),rng.randrange(1<<r)) for _ in range(copies)]
        lift = meter(blocks.words)
        q = blocks.lift(choices,lift)
        lift_cost = max(lift_cost,lift.work)
        seen.add((q.edges.neighbors,q.slope^affine,q.constant^constant))
        if k<=18:
            packed = previous.packed_edges(q.edges.neighbors,q.slope^affine,
                                           q.constant^constant,previous.axes(k),(1<<size)-1)
            if (truth^packed).bit_count()!=difference:
                raise AssertionError('wrong physical error weight')
        # Check the proposed errors at independently sampled points of the original source.
        checks = meter(blocks.words+retained+q.edges.words+5)
        for _ in range(40):
            x = rng.randrange(1<<k)
            source = (values[x] if table else
                      poly.value(x,checks)^core.parity(x&affine))
            if source!=masked_point(x,terms,groups,noise):
                raise AssertionError('fixture polynomial differs from the planted truth')
            predicted = q.value(x,checks)^core.parity(x&affine)^constant
            for fs,(i,shift) in zip(blocks.forms,choices):
                checks.visit('check_named_block_error',r*7+7)
                z = sum(core.parity(x&f)<<j for j,f in enumerate(fs))
                predicted ^= (nearest.seeds[i]>>(z^shift))&1
            if predicted!=source:
                raise AssertionError('source discrepancy did not equal the generated error')
        scan_cost = max(scan_cost,checks.work)
        if len(seen)==1:
            audit = meter(blocks.words+retained+q.edges.words+5)
            verify_coefficients(blocks,choices,q,affine,constant,values if table else poly.terms,
                                source_affine,audit,table=table)
            coefficient_work,coefficient_peak = audit.work,audit.peak
    return dict(data,status='recovered',recovery=cost(run),words=blocks.words,
                separable_distance=difference,separable_backgrounds=nearest.count**copies,
                unrestricted_distance_certified=copies<=certified_through or family=='one triple',
                sampled_lifts=len(seen),max_lift_work=lift_cost,source_sample_work=scan_cost,
                first_lift_identity=dict(work=coefficient_work,peak_words=coefficient_peak,
                                         evaluations=sum(comb(k,i) for i in range(4))),
                full_table_points_per_lift=size if k<=18 else 0)


def rank_matrix_count(r,h):
    return prod(((1<<r)-(1<<j))**2 for j in range(h))//prod((1<<h)-(1<<j) for j in range(h))


def raw_control():
    raw,_ = previous.signed_fixture(7,'disjoint',3116)
    setup = meter()
    profile = previous.base.signed.compile_signed_nae(raw,setup,scheme='cubic-core')
    local,_ = donor('one triple')
    run = meter(profile.words+local.words)
    law = profile.table.factors[0][2]
    blocks = sums.recover(law,local,run)
    cold = meter(profile.words)
    baseline = minima.nearest(law,cold)
    if blocks is None or baseline.count!=64:
        raise AssertionError('raw disjoint triples failed to separate')
    lifted = {blocks.lift([(0,a),(0,b)],meter(blocks.words)) for a,b in product(range(8),repeat=2)}
    if lifted!={baseline.lift(0,a,meter(baseline.words)) for a in range(64)}:
        raise AssertionError('raw named backgrounds disagree')
    row = previous.signed(6,'disjoint',3116)
    return dict(raw=row,explanations=dict(checked=len(lifted),warm=cost(run),cold=cost(cold)))


def two_copy_orbits(nearest):
    r = len(nearest.law.forms)
    n = 1<<r
    types = Counter()
    reps = {}
    for e in nearest.seeds:
        w = sums.symmetry.walsh(e,r,meter())
        # Spectrum of (-1)^e on nonzero frequencies.
        signature = tuple(sorted(Counter(abs(2*v) for v in w[1:]).items()))
        types[signature] += n
        reps[signature] = e
    bias = n-2*nearest.distance
    peak = max(v for s in types for v,_ in s)*bias
    local_types = sorted((dict(nonconstant_max=max(dict(s)),multiplicity=dict(s)[max(dict(s))],
                               named_backgrounds=count) for s,count in types.items()),
                         key=lambda row:row['nonconstant_max'])
    if len(local_types)!=2 or local_types[0]['nonconstant_max']>=local_types[1]['nonconstant_max']:
        raise AssertionError('unexpected local spectra')
    sizes = Counter()
    distances = set()
    for a,b in product(types, repeat=2):
        ws = [sums.symmetry.walsh(reps[s],r,meter()) for s in (a,b)]
        factors = [[bias]+[-2*v for v in w[1:]] for w in ws]
        at_peak = sum(abs(x*y)==peak for x,y in product(*factors))
        sizes[at_peak] += types[a]*types[b]
        error = [(reps[a]>>(x%(1<<r)) ^ (reps[b]>>(x>>r)))&1 for x in range(n*n)]
        distances.add(sum(error))
        # Verify Fourier tensorization using an independent transform of the full product.
        packed = previous.packed_table(error)
        vals = sums.symmetry.walsh(packed,r*2,meter())
        predicted = [x*y for y in factors[1] for x in factors[0]]
        if [n*n-2*vals[0]]+[-2*v for v in vals[1:]] != predicted:
            raise AssertionError('affine orbit invariant failed on the product')
    if distances!={(n*n-bias*bias)//2}:
        raise AssertionError('incorrect root weights')
    return dict(local_types=local_types,nonconstant_frequency_magnitude=peak,
                orbit_sizes_by_multiplicity=dict(sorted(sizes.items())),
                cross_matrices_by_rank=[rank_matrix_count(r,h) for h in range(r+1)])


def cut_witness(nearest):
    # Split the first bit from each block. Two suffixes witnessing opposite
    # first derivatives suffice to distinguish all left assignments.
    error = nearest.seeds[0]
    r = len(nearest.law.forms)
    suffixes = {}
    for z in range(0,1<<r,2):
        suffixes[((error>>z)^(error>>(z+1)))&1] = z
    if len(suffixes)!=2:
        raise AssertionError('missing varying derivative')
    panels = []
    for m in (2,4,8):
        probes = [[suffixes[0]]*m]
        for i in range(m):
            probe = probes[0].copy()
            probe[i] = suffixes[1]
            probes.append(probe)
        functions = set()
        for left in range(1<<m):
            functions.add(tuple(sum((error>>(z+((left>>i)&1)))&1 for i,z in enumerate(p))%2
                                for p in probes))
        if len(functions)!=1<<m:
            raise AssertionError('left assignments merged')
        panels.append(dict(copies=m,balanced_merge_depth=(m-1).bit_length(),chain_merge_depth=m-1,
                           grouped_merge_alphabet=2,split_block_alphabet=len(functions)))
    return dict(zero_derivative=suffixes[0],one_derivative=suffixes[1],panels=panels)


def measure():
    donors = []
    cases = []
    for family in ('one triple','rank-seven extension'):
        nearest,report = donor(family)
        donors.append(report)
        r = len(nearest.law.forms)
        through = report['certified_through']
        if family=='rank-seven extension':
            verified,exact = load_proved_donor(nearest.law)
            if verified.distance!=nearest.distance or set(verified.seeds)!=set(nearest.seeds):
                raise AssertionError('independent donor searches disagree')
            nearest = verified
            through = float('inf')
        conditions = [(2,2*r,'linear',True),(2,2*r+2,'linear',False),(2,2*r,'shuffle',False),
                      (3,3*r,'linear',False),(4,4*r,'shuffle',False),(4,4*r,'linear',False),
                      (5,5*r,'shuffle',False)]
        for i,(m,k,mode,table) in enumerate(conditions):
            cases.append(test_instance(family,m,k,mode,82731+i,nearest,through,table=table))
        if family=='rank-seven extension':
            cases.append(test_instance(family,2,14,'linear',90318,nearest,through,perturb=True))
            cases.append(test_instance(family,5,35,'linear',82738,nearest,through))
            pair = two_copy_orbits(nearest)
            cuts = cut_witness(nearest)
    # The affine types are indexed by the number of copies of the 6,144-member type.
    b,a = (t['named_backgrounds'] for t in pair['local_types'])
    classes = [dict(copies=m,essential_rank=7*m,prototypes=m+1,
                    distance=((1<<(7*m))-48**m)//2,
                    named_counts=[comb(m,j)*a**j*b**(m-j) for j in range(m+1)])
               for m in (1,2,3,4,5,8,16)]
    return dict(donors=donors,cases=cases,pair=pair,walsh_proof=exact,growing_family=classes,
                raw_control=raw_control(),fixed_explanation_cuts=cuts,
                limits=dict(work=meter().limits.work,
                storage=meter().limits.storage))


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    args = parser.parse_args()
    args.destination.parent.mkdir(parents=True,exist_ok=True)
    previous.base.write(args.destination,measure())
