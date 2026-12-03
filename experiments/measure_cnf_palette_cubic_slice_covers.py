"""Check adaptive separation proofs, count the seven-bit types, and recover mixed products."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
import json
from itertools import combinations
from math import prod
from pathlib import Path
from random import Random

from . import audit_cnf_cubic_slice_covers as audit
from . import cnf_palette_cubic_slice_cover as cover
from . import find_cnf_cubic_slice_covers as find
from . import measure_cnf_palette_cubic_sums as study
from . import measure_cnf_palette_weight_set as fixtures

core = study.core
meter = study.meter
cost = study.cost
DIRECTORY = Path(__file__).parent/'results/cnf-palette-cubic-slice-covers'


def first_cut(law,optimum):
    rank = len(law.forms)
    axes,_,pairs,cubic = cover.phase.quadratic_coordinates(law,meter())
    truth = [(cubic>>v)&1 for v in range(1<<rank)]
    directions = tuple(1<<i for i in range(2,rank))
    polars,columns = cover.cut_data(truth,rank,directions,[(1<<i)|(1<<j) for i,j in pairs],meter())
    table = cover.polar_table(len(directions),meter())
    results = [cover.slice_bound(j,polars,table,len(directions),optimum,meter()) for j in range(len(table))]
    classes = cover.linear_images(columns)
    return dict(selector_bits=[0,1],caps=dict(sorted(Counter(v for v,_ in results).items())),
                unresolved_twists=sum(not results[j][1] for j in classes))


def fixed_cut_obstruction(law,optimum):
    """Exhaust every eligible dimension on f6; a product cut covers at most half the tight twists per block."""
    rank = len(law.forms)
    axes,_,pairs,cubic = cover.phase.quadratic_coordinates(law,meter())
    n = 1<<rank
    truth = [(cubic>>v)&1 for v in range(n)]
    free = [(1<<i)|(1<<j) for i,j in pairs]
    local_truths = cover.linear_images([axes[i]&axes[j] for i,j in pairs])
    linear = cover.phase.symmetry.parity_tables(axes,meter())
    hard = []
    for code,twist in enumerate(local_truths):
        if max(abs(n-2*(cubic^twist^a).bit_count()) for a in linear)==optimum:
            hard.append(code)
    if len(hard)!=8:
        raise AssertionError('unexpected number of attaining local twist classes')
    summary = []
    strict_examples = {}
    for d in (6,5,4):
        worst = Counter()
        hard_capacity = Counter()
        examined = 0
        table = None
        for directions in find.data_spaces(rank,d):
            examined += 1
            data = cover.cut_data(truth,rank,directions,free,meter())
            if data is None:
                continue
            if table is None:
                table = cover.polar_table(d,meter())
            polars,columns = data
            values = [cover.slice_bound(j,polars,table,d,optimum,meter()) for j in range(len(table))]
            # Every quadratic on a data subspace extends to a physical quadratic.
            worst[max(v for v,_ in values)] += 1
            restricted = []
            for code in hard:
                twist = 0
                for i,col in enumerate(columns):
                    if code & (1<<i):
                        twist ^= col
                restricted.append(values[twist])
            hard_capacity[sum(v==optimum for v,_ in restricted)] += 1
            mask = sum(1<<j for j,(v,valid) in enumerate(restricted) if valid and v==optimum)
            strict_examples.setdefault(mask,directions)
        summary.append(dict(dimension=d,examined=examined,worst_bound=dict(worst),
                            tight_twists_reaching_bound=dict(hard_capacity)))
    minimum_at_smaller_dimensions = [(1<<(rank-d))*(1<<((d+1)//2)) for d in range(4)]
    full = (1<<len(hard))-1
    split = next((mask for mask in sorted(strict_examples) if (mask^full) in strict_examples),None)
    if (split is None or min(minimum_at_smaller_dimensions)<=optimum or
            max(k for row in summary for k in row['tight_twists_reaching_bound'])!=4):
        raise AssertionError('fixed-cut capacity did not separate the product scheme')
    examples = [dict(directions=strict_examples[m],tight_codes=[c for j,c in enumerate(hard) if m&(1<<j)])
                for m in (split,split^full)]
    return dict(attaining_twists=hard,dimensions=summary,lower_bounds_dimensions_zero_to_three=minimum_at_smaller_dimensions,
                complementary_cuts=examples,product_checks=[dict(copies=m,attaining_tuples=8**m,
                max_per_product_cut=4**m,minimum_product_cuts=2**m) for m in (1,2,4,8,16)])


def eight_bit_floor():
    """Use seven-bit affine spectra to bound extensions and exhibit one attaining cubic."""
    proofs = json.loads((DIRECTORY/'cuts.json').read_bytes())
    bits = [1<<i for i in range(7)]
    pairs = list(combinations(bits,2))
    affine = audit.characters(7)
    results = {}
    for name,terms in find.FAMILIES.items():
        proof = proofs[name]
        # A spectator doubles correlation. Every seven-bit affine peak is at least 16.
        if proof['bias'] << (7-proof['rank']) >= 64:
            continue
        vals = [sum((x&t)==t for t in terms)%2 for x in range(128)]
        free = audit.derivative_twists(vals,7,pairs,essential=False)
        truth = audit.table_of(vals)
        twists = audit.span([audit.table_of((x&p)==p for x in range(128)) for p in free])
        scores = [max(abs(128-2*(truth^q^a).bit_count()) for a in affine) for q in twists]
        ordered = sorted(range(len(scores)),key=scores.__getitem__,reverse=True)
        local = max(scores)
        best = 2*local
        arg = 0
        comparisons = 0
        # All shifts are tested. An incumbent only prunes shifts already as large.
        for shift in range(1,len(scores)):
            score = 0
            for a in ordered:
                comparisons += 1
                if scores[a]+local<=score:
                    break
                score = max(score,scores[a]+scores[a^shift])
                if score>=best:
                    break
            if score<best:
                best,arg = score,shift
        perturbation = [p for i,p in enumerate(free) if arg&(1<<i)]
        extension = list(terms)+[128|p for p in perturbation]
        # Slice the physical witness on the opposite end of the bit order.
        vals = [sum((x&t)==t for t in extension)%2 for x in range(256)]
        lower,upper = vals[::2],vals[1::2]
        free_check = audit.derivative_twists(lower,7,pairs,essential=False)
        twists_check = audit.span([audit.table_of((x&p)==p for x in range(128)) for p in free_check])
        slices = (audit.table_of(lower),audit.table_of(upper))
        checked = max(sum(max(abs(128-2*(v^q^a).bit_count()) for a in affine)
                          for v in slices) for q in twists_check)
        if checked!=best:
            raise AssertionError('eight-bit witness differs under the other physical slice')
        results[name] = dict(affine_peak_histogram=dict(sorted(Counter(scores).items())),
                             twists=len(twists),slice_pair_checks=comparisons,minimum_over_extensions=best,
                             attaining_extension=extension,alternate_slice_check=checked)
    if min(row['minimum_over_extensions'] for row in results.values())!=80:
        raise AssertionError('unexpected minimum eight-bit correlation')
    return results

def donors():
    data = (DIRECTORY/'cuts.json').read_bytes()
    proofs = json.loads(data)
    if set(proofs)!=set(find.FAMILIES):
        raise ValueError('incomplete donor catalog')
    catalog = {}
    costs = {}
    for name in find.FAMILIES:
        proof = proofs[name]
        if set(proof['terms'])!=set(find.FAMILIES[name]):
            raise ValueError('catalog proof is bound to the wrong donor')
        poly = core.anf.Polynomial(proof['rank']+1,tuple(proof['terms']))
        factor = meter(poly.words)
        law = core.factor(poly,factor)
        run = meter(law.words+2*len(data)+8)
        nearest,report = cover.compile_cover(law,proof,run)
        baseline = meter(law.words)
        fresh = cover.minima.nearest(law,baseline)
        if set(fresh.seeds)!=set(nearest.seeds) or fresh.distance!=nearest.distance or fresh.count!=nearest.count:
            raise AssertionError('extracted explanations differ from exhaustive local enumeration')
        catalog[name] = nearest
        costs[name] = dict(terms=law.triples,rank=len(law.forms),bias=proof['bias'],nearest_count=nearest.count,
                           seeds=len(nearest.seeds),retained_words=nearest.words,factor=cost(factor),
                           check_and_extract=cost(run),fresh=cost(baseline),proof=report,
                           independent=audit.audit_cover(proof))
        if len(law.forms)==7:
            center_run = meter(law.words)
            center_run.reserve((49+6)*13+(7+8)**2*7)
            rows = study.sums.transport.contraction_rows(law,center_run)
            center = study.sums.center(rows,center_run)
            if center!=[sum(1<<(8*i) for i in range(7))]:
                raise AssertionError('rank-seven block lacks scalar center')
            costs[name]['scalar_center_check'] = cost(center_run)
    return catalog,dict(proof_bytes=len(data),decode_once_work=8*len(data),donors=costs)


def mixed_product(names,k,mode,seed,catalog,*,table=False,perturb=False,indexed=True,families=None):
    families = find.FAMILIES if families is None else families
    block_width = len(catalog[names[0]].law.forms)
    if any(len(catalog[name].law.forms)!=block_width for name in names):
        raise ValueError('benchmark expects blocks of equal width')
    width = block_width*len(names)
    terms = tuple(term<<(block_width*i) for i,name in enumerate(names) for term in families[name])
    poly,slope,groups,noise = study.fixture(k,terms,width,1,seed,mode,perturb=perturb)
    repo = {n:q for n,q in catalog.items() if len(q.law.forms)==block_width}
    words = sum(q.words+5 for q in repo.values())
    setup = meter(words)
    index = study.sums.index_donors(repo.values(),setup) if indexed else None
    if index is not None:
        words += sum(len(key)+7*len(bucket) for key,bucket in index.items())
    source = poly.terms
    const = 0
    bits = None
    if k<=16:
        bits = study.physical_truth(k,terms,groups,noise)
        if perturb:
            axes = study.previous.axes(k)
            bits ^= axes[0]&axes[1]&axes[2]
    if table:
        source = bytearray((bits>>v)&1 for v in range(1<<k))
        retained = len(source)+4
        extraction = meter(retained)
        with closing(core.descriptions(source,k,extraction)) as descriptions:
            _,_,law,slope,const = next(descriptions)
    else:
        retained = poly.words+3
        extraction = meter(retained)
        law = core.factor(poly,extraction)
    run = meter(retained+law.words+words)
    baseline = meter(retained+law.words)
    try:
        direct = cover.minima.nearest(law,baseline)
    except study.previous.LimitReached as exc:
        fresh = dict(status='unresolved',resource=exc.resource,required=exc.required,**cost(baseline))
    else:
        fresh = dict(status='complete',distance=direct.distance,count=direct.count,**cost(baseline))
    data = dict(planted=names,inputs=k,core_rank=len(law.forms),seed=seed,mixing=mode,perturbed=perturb,
                source='truth table' if table else 'polynomial',source_words=retained,acquire=cost(extraction),
                retained_catalog_words=words,signature_index_setup=cost(setup),fresh_search=fresh)
    try:
        result = study.sums.recover_catalog(law,tuple(repo.values()),run,index=index)
    except study.previous.LimitReached as exc:
        return dict(data,status='unresolved',resource=exc.resource,required=exc.required,recognition=cost(run))
    if (result is None)!=perturb:
        raise AssertionError('incorrect component admission')
    if result is None:
        return dict(data,status='declined',recognition=cost(run))
    labels = {id(q):name for name,q in repo.items()}
    recovered = [labels[id(q)] for q in result.donors]
    if Counter(recovered)!=Counter(names):
        raise AssertionError('wrong mixture of scalar-center donors')
    block_points = 1<<block_width
    bias = prod(block_points-2*q.distance for q in result.donors)<<(k-width)
    distance = ((1<<k)-bias)//2
    count = prod(q.count for q in result.donors)
    if fresh['status']=='complete' and (distance,count)!=(fresh['distance'],fresh['count']):
        raise AssertionError('direct local optimum disagrees')
    if perturb:
        raise AssertionError('corrupted sum passed')
    rng = Random(seed+55)
    lift_work = 0
    outputs = set()
    for i in range(6):
        choices = [(rng.randrange(len(q.seeds)),rng.randrange(block_points)) for q in result.donors]
        lift = meter(result.words+retained)
        quadratic = result.lift(choices,lift)
        lift_work = max(lift_work,lift.work)
        key = (quadratic.edges.neighbors,quadratic.slope^slope,quadratic.constant^const)
        outputs.add(key)
        if bits is not None:
            qbits = study.previous.packed_edges(*key,study.previous.axes(k),(1<<(1<<k))-1)
            if (bits^qbits).bit_count()!=distance:
                raise AssertionError('wrong distance on physical truth table')
        if i==0:
            check = meter(result.words+retained+quadratic.edges.words+5)
            study.verify_coefficients(result,choices,quadratic,slope,const,source,slope,check,table=table)
    return dict(data,status='recovered',recognition=cost(run),recovered=recovered,distance=distance,
                nearest_count=count,descriptor_words=result.words,sampled_lifts=len(outputs),
                max_lift_work=lift_work,first_lift_check=cost(check),cube_checked_per_lift=(1<<k) if bits is not None else 0)


def signed_frontier():
    def make_scopes(k,name,seed):
        terms = find.FAMILIES[name]
        _,_,groups,noise = study.fixture(k,terms,7,1,seed,'linear')
        truth = study.physical_truth(k,terms,groups,noise)
        return fixtures.scopes_from_correction(k,seed,lambda x,_:(truth>>x)&1)
    raw,names = fixtures.signed_fixture(8,'f6',92704,make_scopes=make_scopes)
    routes = {}
    for kind in ('cubic','explicit'):
        run = meter()
        try:
            profile = study.previous.base.signed.compile_signed_nae(raw,run,scheme=kind)
        except study.previous.LimitReached as exc:
            routes[kind] = dict(status='unresolved',resource=exc.resource,required=exc.required,**cost(run))
        else:
            routes[kind] = dict(status='compiled' if profile else 'declined',**cost(run))
    return dict(variables=3*len(names),clauses=len(raw),routes=routes)


def measure():
    catalog,result = donors()
    result['seven_bit_census'] = audit.seven_bit_census({k:q.law for k,q in catalog.items()})
    result['f6_named_two_selector_cut'] = first_cut(catalog['f6'].law,56)
    result['f6_fixed_cut_obstruction'] = fixed_cut_obstruction(catalog['f6'].law,56)
    cases = [(['f6','f9'],14,'linear',True),(['f5','f11'],16,'linear',True),
             (['f6','f7','f9'],21,'linear',False),(['f5','f6','f9','f11'],28,'linear',False),
             (['f5','f6','f7','f9','f11'],35,'permutation',False),
             (['f5','f6','f7','f9','f11'],35,'linear',False)]
    result['mixed'] = [mixed_product(names,k,mode,92501+i,catalog,table=table) for i,(names,k,mode,table) in enumerate(cases)]
    result['unindexed_dense_four'] = mixed_product(cases[3][0],28,'linear',92504,catalog,indexed=False)
    result['control'] = mixed_product(['f6','f9'],14,'linear',92510,catalog,table=True,perturb=True)
    result['eight_bit_extension_minima'] = eight_bit_floor()
    result['signed_seven_bit_frontier'] = signed_frontier()
    result['limits'] = dict(work=meter().limits.work,words=meter().limits.storage)
    return result


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    args = parser.parse_args()
    args.destination.write_text(json.dumps(measure(),sort_keys=True,indent=2)+'\n')
