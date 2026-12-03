"""Audit cubic SAT schemes, structural types, exact quadratic distances and cut costs."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations, product
from pathlib import Path
from random import Random

from . import cnf_palette_cubic_blocks as blocks
from . import cnf_palette_cubic_types as types
from . import cnf_palette_polynomial as anf
from . import measure_cnf_palette_quadratic_edits as prior

meter = prior.meter
base = prior.base
SCHEMES = ('explicit','block-counts','quadratic-edits','cubic')
SIGNED = [(6,'two cubics',891455),(6,'halfway',891454),(5,'hinge',751203),
          (6,'hinge',751204),(6,'three-term form',751205),(6,'five-term form',751206),
          (6,'dense cubic',751207),(5,'cycle',512645),(6,'grid',118623),
          (5,'one flip',819535),(6,'cubic point flip',751208),(6,'quartic',751209),(4,'one row',712501)]


def cubic_supports(k,family,seed):
    if family in ('two cubics','disjoint'):
        return tuple(7 << i for i in range(0,k-2,3))
    if family in ('halfway','cubic point flip'):
        return (7,)
    if family == 'hinge':
        return tuple(1 | (3 << i) for i in range(1,k-1,2))
    if family == 'three-term form':
        return (35,21,14)
    if family == 'five-term form':
        return (21,37,41,38,26)
    if family == 'dense cubic':
        rng = Random(seed)
        return tuple(sum(1 << i for i in indices) for indices in combinations(range(k),3) if rng.randrange(2))
    return ()


def correction(k,family,seed):
    if family in ('one flip','grid','cycle','halfway','two cubics'):
        return prior.correction(k,family,seed)
    table = prior.prior.truth_table(k,'cycle')
    terms = cubic_supports(k,family,seed)
    if family == 'quartic':
        terms = (15,)
    for x in range(1 << k):
        table[x] ^= sum((x & term) == term for term in terms)%2
    if family == 'cubic point flip':
        table[1] ^= 1
    return table


def fixture(k,family,seed):
    if family=='one row':
        return prior.fixture(k,family,seed)
    table = correction(k,family,seed)
    return prior.prior.prior.previous.scopes_from_correction(k,seed,lambda x,_: table[x])


def signed_fixture(b,family,seed):
    return prior.prior.prior.previous.signed_fixture(b,family,seed,make_scopes=fixture)


def degrees(terms):
    return dict(sorted(Counter(term.bit_count() for term in terms).items()))


def hidden(k,family,seed):
    source,planted = fixture(k,family,seed)
    run = meter()
    result = anf.recover(source,k+1,run)
    if family=='one row':
        degree = None
    else:
        coeff = types.coefficients_from_values(correction(k,family,seed),k)
        degree = max((x.bit_count() for x,c in enumerate(coeff) if c),default=0)
    if (result is not None) != (degree is not None and degree<=3):
        raise AssertionError(('shuffled admission',k,family,seed))
    summary = dict(inputs=k,family=family,seed=seed,listed_rows=len(source),degree=degree,
                   accepted=result is not None,work=run.work,peak=run.peak)
    if result is None:
        return summary
    binding,law = result
    locations = {v:divmod(i,4) for i,v in enumerate(binding)}
    for row in source:
        upper = lower = 0
        for v in row:
            i,d = locations[v]
            upper |= (d//2) << i
            lower ^= d%2
        if upper.bit_count()%2 or lower != sum(upper & t == t for t in law.terms)%2:
            raise AssertionError('polynomial changed a listed row')
    acquisition = meter(law.words)
    cert = blocks.recover(law,acquisition)
    if family in ('two cubics','halfway','cycle') and cert is None:
        raise AssertionError('missed a disjoint representation under hidden names')
    return dict(summary,output=planted.index(binding[-1])//4,degrees=degrees(law.terms),words=law.words,
                disjoint_blocks=None if cert is None else len(cert.triples),block_work=acquisition.work,
                block_peak=acquisition.peak,block_output=None if cert is None else cert.omitted)


def exhaustive_admission():
    k = 4
    accepted = checked = 0
    for truth in range(65536):
        table = [(truth >> x) & 1 for x in range(16)]
        response = next(anf.descriptions(table,k,meter()),None)
        if (response is not None) != (truth.bit_count()%2 == 0):
            raise AssertionError('quartic coefficient differs from truth parity')
        if response is not None:
            _,_,law,slope,offset = response
            for x,value in enumerate(table):
                if law.value(x,meter()) ^ ((x & slope).bit_count()%2) ^ offset != value:
                    raise AssertionError('cubic admission did not reproduce the input')
            accepted += 1
            checked += len(table)
    return dict(inputs=k,tables=65536,accepted=accepted,values_checked=checked)


def exhaustive_masks():
    k = 4
    law = anf.Polynomial(5,(7,14,9))
    digits = [[0]*4 for _ in range(k+1)]
    for index,data in enumerate(product(range(4),repeat=k)):
        a,b,c,d = [v//2 for v in data]
        low = sum(data)%2 ^ (a*b*c) ^ (b*c*d) ^ (a*d)
        for i,v in enumerate((*data,2*((a+b+c+d)%2)+low)):
            digits[i][v] |= 1 << index
    allowed = [[sum(col[d] for d in range(4) if mask & (1 << d)) for mask in range(16)] for col in digits]
    total = feasible = 0
    for masks in product(range(16),repeat=k+1):
        possible = (1 << (4**k))-1
        for i,mask in enumerate(masks):
            possible &= allowed[i][mask]
        if law.has_scope(masks,meter()) != bool(possible):
            raise AssertionError(('incorrect constrained cubic',masks))
        total += 1
        feasible += bool(possible)
    return dict(inputs=k,restrictions=total,feasible=feasible)


def orientations(k,family,seed):
    table = correction(k,family,seed)
    plane = [x | ((x.bit_count()%2) << k) for x in range(1 << k)]
    bins = Counter()
    for omitted in range(k+1):
        keep = (1 << omitted)-1
        for translation in plane:
            values = [0]*len(table)
            for x,p in enumerate(plane):
                moved = p ^ translation
                values[(moved & keep) | ((moved >> (omitted+1)) << omitted)] = table[x]
            coeff = types.coefficients_from_values(values,k)
            counts = degrees(x for x,c in enumerate(coeff) if c)
            bins[counts.get(2,0),counts.get(3,0)] += 1
    return dict(inputs=k,family=family,orientations=sum(bins.values()),
                quadratic_and_cubic_terms=[[*key,v] for key,v in sorted(bins.items())])


def quotient(k,family,seed):
    table = correction(k,family,seed)
    run = meter(len(table)+4)
    found = next(anf.descriptions(table,k,run),None)
    coeff = types.coefficients_from_values(table,k)
    expected = [x for x,c in enumerate(coeff) if c]
    degree = max(x.bit_count() for x in expected)
    if (found is not None) != (degree<=3):
        raise AssertionError('wrong supplied quotient decision')
    summary = dict(inputs=k,entries=len(table),family=family,degree=degree,work=run.work,peak=run.peak)
    if found:
        _,_,law,slope,offset = found
        if (list(law.terms) != [x for x in expected if x.bit_count()>1] or
            slope != sum(x for x in expected if x.bit_count()==1) or offset != coeff[0]):
            raise AssertionError('coefficient vector differs from independent transform')
        summary.update(words=law.words,degrees=degrees(law.terms))
    return summary


def nearest_certificate(k,family,seed):
    table = correction(k,family,seed)
    if k <= 6:
        rows,_ = fixture(k,family,seed)
        _,law = anf.recover(rows,k+1,meter())
    else:
        law = next(anf.descriptions(table,k,meter()))[2]
    run = meter(law.words)
    cert = blocks.recover(law,run)
    if cert is None:
        raise AssertionError('expected to recover component triples')
    n = 1 << k
    m = len(cert.triples)
    distance = (1 << (k-3*m)) * (8**m-6**m)//2
    choices = list(product(range(8),repeat=m)) if m<=2 else [tuple(Random(seed+i).choices(range(8),k=m)) for i in range(8)]
    # Tabulate each individual monomial independently in the recovered parity basis.
    truth = 0
    used = set(law.terms)
    forms = []
    for option in choices:
        quadratic = cert.nearest_quadratic(option,meter(cert.words))
        if any(t.bit_count()>2 for t in quadratic):
            raise AssertionError('nonquadratic generated background')
        forms.append(quadratic)
        used.update(quadratic)
    byte_count = (n+7)//8
    masks = {term:bytearray(byte_count) for term in used}
    for x in range(n):
        even = x | ((x.bit_count()%2) << k)
        for term,mask in masks.items():
            mask[x//8] |= int((even & term)==term) << (x%8)
    masks = {term:int.from_bytes(mask,'little') for term,mask in masks.items()}
    for term in law.terms:
        truth ^= masks[term]
    generated = set()
    for form in forms:
        value = 0
        for term in form:
            value ^= masks[term]
        if (value ^ truth).bit_count()!=distance:
            raise AssertionError('generated background has incorrect distance')
        generated.add(value)
    if len(generated)!=len(set(choices)):
        raise AssertionError('different local choices gave the same quadratic')
    if k<=6:
        basis = prior.monomials(k)
        residual = truth
        closest = set()
        for i in range(1 << len(basis)):
            if i:
                residual ^= basis[(i & -i).bit_length()-1]
            weight = residual.bit_count()
            if weight < distance:
                raise AssertionError('closer quadratic exists')
            if weight==distance:
                closest.add(residual ^ truth)
        if generated!=closest:
            raise AssertionError('compact certificate missed a nearest quadratic')
    return dict(inputs=k,blocks=m,nearest_backgrounds=8**m,distance=distance,
                choices_verified=len(generated),all_quadratics_searched=k<=6,
                polynomial_words=law.words,certificate_words=cert.words,certificate_work=run.work,peak=run.peak)


def cut_symbols(m,side):
    if not side:
        return 1
    counts = [(side & (7 << (3*i))).bit_count() for i in range(m)]
    split = counts.count(1)+counts.count(2)
    patterns = 1 << split
    if 3 in counts:
        patterns *= 2
    elif 2 in counts:
        patterns = 2*patterns - (1 << counts.count(1))
    return 2*patterns


def cut_audit(m):
    k = 3*m
    full = (1 << k)-1
    def output(x):
        return 2*(x.bit_count()%2) + sum((x >> (3*i)) & 7 == 7 for i in range(m))%2
    for side in range(1,full):
        prefix = [x for x in range(1 << k) if not x & ~side]
        suffix = [x for x in range(1 << k) if not x & side]
        signatures = {tuple(output(x ^ y) ^ low for y in suffix) for x in prefix for low in (0,1)}
        if len(signatures)!=cut_symbols(m,side):
            raise AssertionError('incorrect exact cut alphabet')
    return dict(inputs=k,cuts=full-1)


def widths(m):
    if m & (m-1):
        raise ValueError('equal-depth comparison requires a power of two')
    k = 3*m
    first = sum(1 << (3*i) for i in range(m))
    grouped = list(range(k))
    separated = sorted(grouped,key=lambda i:(i%3,i//3))
    def chain(order):
        side = 0
        peak = 0
        for i in order[:-1]:
            side |= 1 << i
            peak = max(peak,cut_symbols(m,side))
        return peak
    return dict(blocks=m,inputs=k,balanced_depth=m.bit_length()+1,grouped_tree_peak=6,
                separated_tree_left_cut=cut_symbols(m,first),chain_depth=k-1,
                grouped_chain_peak=chain(grouped),separated_chain_peak=chain(separated))


def large_query(k):
    # On even input parity, u0*u1 times the sum of all k inputs cancels identically.
    terms = tuple(3 | (1 << i) for i in range(2,k))
    law = anf.Polynomial(k+1,terms)
    run = meter(law.words)
    if law.has_scope([5]*k+[2],run):
        raise AssertionError('failed to detect complete cubic cancellation')
    return dict(inputs=k,free_dimension=k-1,monomials=len(terms),words=law.words,work=run.work,peak=run.peak)


def pivot_cost(k):
    # A common high coordinate gates a matching of independent quadratic terms.
    center = 1 << (k-1)
    terms = tuple(center | (3 << j) for j in range(0,k-2,2))
    law = anf.Polynomial(k+1,terms)
    free = (1 << k)-1
    run = meter(law.words)
    pivot = law.choose_pivot(0,center,free ^ center,0,1,run)
    result = {}
    for name,p in [('highest',center),('scored',pivot)]:
        cost = meter(law.words)
        try:
            coeff = law.restricted_terms(0,p,free ^ p,0,1,cost)
        except prior.prior.prior.previous.single.earlier.groups.LIMIT_REACHED as stop:
            result[name] = dict(outcome='unresolved',resource=stop.resource,required=stop.required,
                                work=cost.work,peak=cost.peak)
        else:
            result[name] = dict(outcome='complete',terms=len(coeff),degrees=degrees(coeff),
                                work=cost.work,peak=cost.peak)
            if name=='scored':
                result[name]['work_with_selection'] = run.work+cost.work
                result[name]['peak_with_selection'] = max(run.peak,cost.peak)
    return dict(inputs=k,monomials=len(terms),routes=result)


def measure():
    signed = []
    for k,f,s in SIGNED:
        case = base.signed_panel(k+1,f,s,fixture=signed_fixture,schemes=SCHEMES)
        expected = f not in ('one row','one flip','cubic point flip','quartic')
        if f=='grid':
            coeff = types.coefficients_from_values(correction(k,f,s),k)
            expected = not any(v and x.bit_count()>3 for x,v in enumerate(coeff))
        if case['routes']['cubic']['rules'] != (['Polynomial'] if expected else []):
            raise AssertionError(('wrong raw route',k,f,s))
        signed.append(case)
    orbit_counts = [types.count_types(k) for k in range(3,10)]
    direct = [types.direct_shore_orbits(k) for k in (3,4,5)]
    if [r['types'] for r in direct]!=[r['types'] for r in orbit_counts[:3]]:
        raise AssertionError('independent label orbits disagree')
    return dict(signed=signed,admission=exhaustive_admission(),restrictions=exhaustive_masks(),
                hidden=[hidden(k,f,s) for k,f in [(4,'halfway'),(4,'one flip'),(5,'hinge'),(6,'two cubics'),
                        (6,'halfway'),(6,'hinge'),(6,'three-term form'),(6,'five-term form'),(6,'dense cubic'),
                        (6,'cubic point flip'),(6,'quartic'),(5,'one row')] for s in range(41252,41256)],
                types=orbit_counts,direct_shore_orbits=direct,direct_four_by_degree=types.direct_types_four(),
                polar_classes=[types.tensor_census(k) for k in range(3,7)],
                nearest=[nearest_certificate(k,'disjoint',31976) for k in (3,4,6,9,12,18)],
                supplied=[quotient(k,f,8340) for k in (8,12,16,18) for f in ('disjoint','cubic point flip','quartic')],
                orientations=[orientations(6,f,751207) for f in ('two cubics','halfway','hinge','dense cubic')],
                targeted=[prior.targeted_signed(k,f,s,scheme='cubic',fixture=signed_fixture,truth=correction)
                          for k,f,s in SIGNED if f in ('two cubics','hinge','quartic','five-term form')],
                large_queries=[large_query(k) for k in (8,32,128,512,1024)],pivot_costs=[pivot_cost(k) for k in (32,128,512,1024)],
                cuts=[cut_audit(m) for m in (1,2)],tree_widths=[widths(m) for m in (1,2,4,8,32,128)],
                limits=dict(work=meter().limits.work,storage=meter().limits.storage))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--timings',action='store_true')
    args = parser.parse_args()
    args.destination.parent.mkdir(parents=True,exist_ok=True)
    if args.timings:
        result = [base.raw_timings(k+1,f,s,fixture=signed_fixture,schemes=SCHEMES)
                  for k,f,s in SIGNED if f in ('two cubics','halfway','five-term form')]
    else:
        result = measure()
    base.write(args.destination,result)
