"""Replay sixteen-slice recognition and the subfield boundary at six selectors."""
from argparse import ArgumentParser
from contextlib import closing
from itertools import combinations
from math import comb
from pathlib import Path
from random import Random
import json

from . import cnf_palette_cubic_four_selectors as four
from . import cnf_palette_cubic_six_selector_field as six
from . import measure_cnf_palette_three_selectors as previous

prior, pencils, core, meter = previous.prior, four.pencils, four.core, previous.meter


def scan(slices, equations, shuffled, counter, run):
    n = 4*slices.data_bits
    mask = (1 << n)-1
    step = (Random(95200).getrandbits(n) | 1) if shuffled else 1
    point = 0
    for _ in range(1 << n):
        counter[0] += 1
        run.visit('advance_slope_scan', 9+5*((n+63)//64))
        if all(not equation.value(point,run) for equation in equations):
            return four.three.lift_from_zero(slices,0,point,run)
        point = (point+step) & mask
    raise AssertionError('no flat witness on a certified four-selector input')


def table_distance(values, fit, run):
    """Gray traversal checks every physical input by one derivative of the fit."""
    run.visit('check_physical_truth_table', len(values)*(20+4*((fit.edges.arity+63)//64)))
    value = fit.constant
    distance = value ^ values[0]
    point = 0
    for step in range(1,len(values)):
        bit = step & -step
        row = fit.edges.neighbors[bit.bit_length()-1]
        value ^= bool(fit.slope & bit) ^ core.parity(row & point)
        point ^= bit
        distance += value ^ values[point]
    return distance


def case(m, terms, k, mode, seed, *, table=False, compare=True, expected=None):
    if mode == 'named':
        poly, affine = previous.named_polynomial(k,terms), 0
    else:
        poly, affine, groups, noise = prior.study.fixture(k,terms,2*m+4,1,seed,mode)
    constant = seed % 2
    if table:
        truth = prior.study.physical_truth(k,terms,groups,noise)
        packed = truth.to_bytes(1 << (k-3),'little')
        values = bytearray(((byte >> j) & 1) ^ constant for byte in packed for j in range(8))
    result = dict(physical_bits=k, essential_bits=2*m+4, seed=seed, mixing=mode,
                  source='truth table' if table else 'polynomial', source_terms=len(poly.terms))
    routes = ('indexed','numeric','shuffled') if compare else ('indexed','shuffled')
    for route in routes:
        run = meter(len(values)+4 if table else poly.words+4)
        record, counter = {}, [0]
        stage = 'acquire'
        try:
            if table:
                with closing(core.descriptions(values,k,run)) as options:
                    _, _, law, source_slope, source_offset = next(options)
            else:
                law = core.factor(poly,run)
                source_slope, source_offset = affine, constant
            run.reserve(law.words)
            record['acquisition_work'] = mark = run.work
            stage = 'recognize'
            slices = pencils.recover_slices(law,4,run,slope=source_slope,constant=source_offset)
            if slices is None:
                raise AssertionError('declined a promised input')
            run.reserve(slices.words)
            record['recognition_work'] = run.work-mark
            stage = 'sign_equations'
            eqs = four.sign_equations(slices,run)
            run.reserve(sum(eq.edges.words+6 for eq in eqs))
            mark = run.work
            stage = 'align'
            if route == 'indexed':
                zeros = four.simultaneous_zeros(eqs,run)
                family = four.FourSelectorOptima(slices,zeros)
                if expected is not None and family.count != expected:
                    raise AssertionError('count differs from the field formula')
                run.reserve(zeros.words+8)
                record.update(compile_work=run.work-mark, count=family.count, descriptor_words=family.words,
                              constant_check_rank=2*(4*slices.data_bits-zeros.forms[0].exponents[-1]))
                mark = run.work
                fit = family.lift((family.count//32)*16+11,run)
                record['indexed_lift_work'] = run.work-mark
            else:
                fit = scan(slices,eqs,route=='shuffled',counter,run)
            run.reserve(fit.edges.words+6)
            stage = 'check_source'
            mark = run.work
            if table:
                if table_distance(values,fit,run) != slices.distance:
                    raise AssertionError('wrong physical truth table distance')
                record['points_checked'] = len(values)
            else:
                scores = prior.check_source(poly,affine,constant,fit,slices.forms[-4:],run)
                if sum(scores) != slices.correlation:
                    raise AssertionError('wrong physical polynomial correlation')
            record.update(status='checked', distance=slices.distance, correlation=slices.correlation,
                          check_work=run.work-mark)
        except previous.LimitReached as exc:
            record.update(status='budget',stage=stage,resource=exc.resource,required=exc.required)
        if route != 'indexed':
            record['candidates_attempted'] = counter[0]
        result[route] = dict(**record,**prior.cost(run))
    return result


def field_count(m, cubic):
    if cubic:
        return ((1 << (8*m))-(1 << (6*m)))//2
    return ((1 << (8*m))+(16 << (7*m))+(15 << (6*m)))//2


def controls():
    m, k = 7, 18
    good = prior.terms_for(m,4,131)
    result = []
    for tag,terms in [('singular polar',prior.terms_for(m,4,129)),('data cubic',good+(7,))]:
        for seed in (95211,95212):
            poly, affine, _, _ = prior.study.fixture(k,terms,k,1,seed,'linear')
            run = meter(poly.words+4)
            if four.recover(poly,run,slope=affine) is not None:
                raise AssertionError('invalid pencil accepted')
            result.append(dict(control=tag,seed=seed,status='declined',**prior.cost(run)))
    # t2*t3*t4 has even sign parity but violates the t1-weighted test.
    poly = previous.named_polynomial(k,good+(14 << (2*m),))
    run = meter(poly.words+4)
    law = core.factor(poly,run)
    run.reserve(law.words)
    slices = pencils.recover_slices(law,4,run)
    run.reserve(slices.words)
    eqs = four.sign_equations(slices,run)
    syndrome = [q.constant for q in eqs]
    if syndrome != [0,1,0,0,0] or slices.try_lift(0,(0,)*4,run) is not None:
        raise AssertionError('the global parity check alone accepted an invalid fit')
    result.append(dict(control='one parity passes, cubic sign remains',zero_slope_syndrome=syndrome,
                       status='unaligned',**prior.cost(run)))
    return result


def trace_terms(exponent, multiplier=1):
    logs,powers,traces = six.field_tables(meter())
    values = [0]+[traces[six.multiply(multiplier,powers[(logs[t]*exponent) % 63])] for t in range(1,64)]
    for bit in (1,2,4,8,16,32):
        for t in range(64):
            if t & bit:
                values[t] ^= values[t ^ bit]
    return tuple(i for i,v in enumerate(values) if v)


def check_six_physical(terms, fit, run):
    copies = fit.copies
    d, k = 12*copies, 12*copies+6
    _,_,traces = six.field_tables(run)
    top, rows = [], [0]*(k+1)
    for h in range(6):
        mixed = six.coordinates(fit,1 << h)
        label = 1 << (d+h)
        for group in range(copies):
            x, y = 12*group, 12*group+6
            b,c = mixed[group] if group < len(mixed) else (0,0)
            for i in range(6):
                for pos,coefficient in ((x+i,b),(y+i,c)):
                    if traces[six.multiply(coefficient,1 << i)]:
                        rows[pos] ^= label
                        rows[d+h] ^= 1 << pos
                for j in range(6):
                    product = six.multiply(1 << h,six.multiply(1 << i,1 << j))
                    if traces[product]:
                        top.append(label | (1 << (x+i)) | (1 << (y+j)))
    def split(terms):
        return (sum(t == 0 for t in terms)%2, sum(t << d for t in terms if t.bit_count()==1),
                [t << d for t in terms if t.bit_count() >= 2])
    constant, affine, phase = split(terms)
    qconst, qslope, edges = split(fit.selector_terms)
    for edge in edges:
        a,b = core.set_bits(edge)
        rows[a.bit_length()-1] ^= b
        rows[b.bit_length()-1] ^= a
    poly = previous.named_polynomial(k,tuple(top+phase))
    q = four.sums.minima.LiftedQuadratic(core.Quadratic(tuple(rows)),qslope,qconst)
    run.reserve(poly.words+q.edges.words+20)
    run.visit('expand_named_field_source_and_fit', copies*6*6*(6*154+200))
    scores = prior.check_source(poly,affine,constant,q,tuple(1 << j for j in range(d,k)),run)
    misses = tuple(t for t,score in enumerate(scores) if score < 0)
    if sum(scores) != fit.correlation or misses != fit.missed_labels:
        raise AssertionError('fully expanded coefficient check disagrees')
    return dict(physical_bits=k, source_terms=len(poly.terms), score=sum(scores),
                negative_labels=misses, **prior.cost(run))


def six_cases():
    cases = []
    for exponent, coefficient, copies in ((11,1,2),(21,1,2),(21,32,2),(21,33,2),(21,1,4),
                                           (21,1,8),(21,1,64)):
        terms = trace_terms(exponent,coefficient)
        run = meter(len(terms)+4)
        fit = six.nearest(terms,copies,run)
        run.reserve(len(fit.maps)*5+len(fit.selector_terms)+16)
        mark = run.work
        score = six.check_labels(terms,fit,run)
        row = dict(exponent=exponent, coefficient=coefficient, copies=copies, phase_terms=terms,
                   physical_bits=12*copies+6, missed=fit.missed_labels, correlation=score,
                   native_compile_work=mark, native_checked=prior.cost(run))
        if copies<=4:
            row['physical_check'] = check_six_physical(terms,fit,run)
        cases.append(row)
    return cases


def six_partition_audit():
    """Interpolate independently on GF(64) and exhaust every cubic part modulo quadratics."""
    run = meter()
    logs,powers,_ = six.field_tables(run)
    triples = [x for x in range(64) if x.bit_count()==3]
    def coefficient(word, exponent):
        value = 0
        for t in range(1,64):
            if word & (1 << t):
                value ^= powers[(-logs[t]*exponent) % 63]
        run.visit('interpolate_selector_coefficient',64*12)
        return value

    phases = [coefficient(six.truth((term,)),21) for term in triples]
    histogram = {0:1}
    syndrome = 0
    for step in range(1,1 << len(triples)):
        syndrome ^= phases[(step & -step).bit_length()-1]
        histogram[syndrome] = histogram.get(syndrome,0)+1
    run.visit('enumerate_cubic_syndromes',11*(1 << len(triples)))
    if histogram != {v:1 << 18 for v in (0,1,58,59)}:
        raise AssertionError('unexpected coverage of the 20-dimensional cubic quotient')
    certificates = []
    for labels,alpha,u,v in six.REPAIRS:
        points = sum(1 << t for t in labels)
        expected = [u,v ^ six.multiply(alpha,u),six.multiply(alpha,v)]
        if [coefficient(points,i) for i in (15,23,31)] != expected:
            raise AssertionError('wrong correction on a higher-degree orbit')
        if coefficient(points,27) or coefficient(points,63):
            raise AssertionError('a forbidden quartic or degree-six term survived')
        certificates.append(dict(labels=labels,forbidden_coefficient=coefficient(points,21),
                                 alpha=alpha,u=u,v=v,quartic_and_quintic_coefficients=expected))
    return dict(cubics_by_forbidden_coefficient=histogram, certificates=certificates, **prior.cost(run))


def six_field_terms(copies, phase, coefficient=1):
    d = 12*copies
    _,_,traces = six.field_tables(meter())
    terms = [t << d for t in trace_terms(phase,coefficient) if t.bit_count()==3]
    for group in range(copies):
        for i in range(6):
            for j in range(6):
                xy = six.multiply(1 << i,1 << j)
                for h in range(6):
                    if traces[six.multiply(xy,1 << h)]:
                        terms.append((1 << (d+h)) | (1 << (12*group+i)) | (1 << (12*group+6+j)))
    return terms


def hidden_six(copies, phase, mode):
    k = 12*copies+6
    terms = six_field_terms(copies,phase)
    poly, affine, _, _ = prior.study.fixture(k,terms,k,1,95206,mode)
    run = meter(poly.words+4)
    row = dict(physical_bits=k, phase_exponent=phase, mixing=mode, seed=95206)
    stage = 'recognize'
    try:
        law = core.factor(poly,run)
        run.reserve(law.words)
        slices = pencils.recover_slices(law,6,run,slope=affine)
        if slices is None:
            raise AssertionError('six-selector recognition declined')
        run.reserve(slices.words)
        row['coordinate_work'] = run.work
        stage = 'prove_obstruction'
        cert = six.hidden_obstruction(slices,run)
        row.update(cert)
        if cert['minimum_misses_lower_bound'] != (0 if phase==11 else 2):
            raise AssertionError('wrong signed linear obstruction')
        # Rebuild each dependency directly as a weighted quadratic. Each must
        # annihilate the constant, linear and pair terms in the selector fit.
        stage = 'recheck_dependencies'
        for i,labels in enumerate(cert['dependencies']):
            eq = four.three.alignment_equation(slices,run,labels=labels)
            for monomial in range(64):
                if monomial.bit_count() <= 2:
                    if sum(1 for t in range(64) if labels & (1 << t) and (t & monomial)==monomial)%2:
                        raise AssertionError('dependency does not annihilate selector fits')
            if eq.slope or any(eq.edges.neighbors) or eq.constant != ((cert['syndrome'] >> i) & 1):
                raise AssertionError('dependency does not give a constant on the mixed slopes')
            run.visit('verify_selector_orthogonality',64*22*6)
        row['status'] = 'checked'
    except previous.LimitReached as exc:
        row.update(status='budget',stage=stage,resource=exc.resource,required=exc.required)
    return dict(**row,**prior.cost(run))


def subfield_partition(width):
    # Independent character support census from all pairs of linearized powers.
    mask = (1 << width)-1
    exponents = set()
    for i in range(width):
        for j in range(i,width):
            exponent = (1 << i)+(1 << j)-1
            for _ in range(width):
                if exponent.bit_count()==3:
                    exponents.add(exponent)
                exponent = ((exponent << 1) & mask) | (exponent >> (width-1))
    triples = [sum(1 << i for i in positions) for positions in combinations(range(width),3)]
    good = {v for v in triples if v & (((v << 1) & mask) | (v >> (width-1)))}
    if good != exponents:
        raise AssertionError('adjacency rule disagrees with multiplication')
    missing = len(triples)-len(good)
    if width >= 5 and missing != width*(width-4)*(width-5)//6:
        raise AssertionError('incorrect codimension')
    return dict(selectors=width,cubic_dimension=comb(width,3), attainable_dimension=len(good),
                obstruction_dimension=missing, trace_21_missing=(21 in triples and 21 not in good))


def donor_terms(changed):
    terms = set(prior.terms_for(12,4,4105))
    if changed:
        # Add x_0 (y_2 + y_5) t_4. All fifteen ranks are verified below.
        for j in (2,5):
            terms.symmetric_difference_update((1 | (1 << (12+j)) | (8 << 24),))
    return tuple(sorted(terms))


def donor_signature(terms):
    """Direct ranks of 31 bilinear character matrices in supplied field coordinates."""
    m = 12
    run = meter()
    inverses = {}
    axes = tuple(1 << i for i in range(m))
    for t in range(1,16):
        rows = [0]*m
        for monomial in terms:
            x, y = monomial & 4095, (monomial >> m) & 4095
            if t & (monomial >> 24):
                rows[x.bit_length()-1] ^= y
        if pencils.rank(rows,run,1) != m:
            raise AssertionError('singular donor difference')
        inverses[t] = four.sums.dual_forms(rows,axes,run,1)
    ranks = []
    for step in range(1,32):
        character = step ^ (step >> 1)
        rows = [0]*(4*m)
        for t,inv in inverses.items():
            if not ((character & 1) ^ core.parity((character >> 1) & t)):
                continue
            for i in range(4):
                if t & (1 << i):
                    for j in range(4):
                        if t & (1 << j):
                            for a,row in enumerate(inv):
                                rows[m*i+a] ^= row << (m*j)
        ranks.append(2*pencils.rank(rows,run,1))
    return ranks


def shared_donors():
    signatures = []
    for changed in (False,True):
        terms = donor_terms(changed)
        ranks = donor_signature(terms)
        family = four.recover(previous.named_polynomial(28,terms),meter())
        actual = [2*(96-form.exponents[-1]) for form in family.aligned.forms]
        if ranks != actual or any(form.bias(96,form.initial) <= 0 for form in family.aligned.forms):
            raise AssertionError('direct matrix certificate disagrees with sign equations')
        signatures.append(ranks)
    plain, changed = signatures
    if any(b < a for a,b in zip(plain,changed)):
        raise AssertionError('replacement must increase ranks monotonically')
    if not any(b > a for a,b in zip(plain,changed)):
        raise AssertionError('at least one character must strictly lose bias')

    def count(n,r):
        biases = (1 << (96*n-((n-r)*a+r*b)//2) for a,b in zip(plain,changed))
        return ((1 << (96*n)) + sum(biases))//2

    censuses = []
    for n in (1,2,4,8,16,32):
        totals = [count(n,r) for r in range(n+1)]
        if not all(a>b for a,b in zip(totals,totals[1:])):
            raise AssertionError('two independent counts coincide')
        censuses.append(dict(blocks=n,essential_bits=24*n+4,distinct_counts=n+1,
                             largest_bits=totals[0].bit_length()))
    trees = []
    for n in (8,64,256):
        for balanced in (True,False):
            run = meter(n+80)
            def visit(lo,hi):
                with pencils.sums.workspace(run):
                    run.reserve(70)
                    run.visit('read_shared_label_tree',8)
                    if hi-lo == 1:
                        return signatures[lo%2],0
                    mid = (lo+hi)//2 if balanced else hi-1
                    left,ld = visit(lo,mid)
                    right,rd = visit(mid,hi)
                    run.visit('add_shared_label_ranks',31*(6+((96*n).bit_length()+63)//64))
                    return [a+b for a,b in zip(left,right)],1+max(ld,rd)
            ranks,depth = visit(0,n)
            limbs = (96*n+63)//64
            run.reserve(8*limbs+32)
            run.visit('total_shared_label_biases',32*(10+5*limbs))
            actual = ((1 << (96*n)) + sum(1 << (96*n-r//2) for r in ranks))//2
            if actual != count(n,n//2):
                raise AssertionError('joined rank summaries disagree')
            trees.append(dict(blocks=n,essential_bits=24*n+4,depth=depth,joins=n-1,interface_labels=16,
                              nontrivial_characters=31, count_bits=actual.bit_length(),**prior.cost(run)))
    return dict(plain_ranks=plain,modified_ranks=changed,censuses=censuses,trees=trees)


def measure():
    cases = []
    for m,modulus in ((7,131),(8,283),(12,4105),(16,65579),(20,1048585)):
        k = 2*m+4
        terms = prior.terms_for(m,4,modulus)
        for tag,extra,mode,seed in (
                ('field',(),'linear',95201),('selector cubic',(14 << (2*m),),'named',95202),
                ('selector cubic',(14 << (2*m),),'linear',95203)):
            cases.append(dict(family=tag,**case(m,terms+extra,k,mode,seed,
                    table=(m==7 and tag=='field'),compare=(m<=12),expected=field_count(m,bool(extra)))))
        if m <= 8:
            extra = (14 << (2*m), (5 << (2*m)) | 1)
            cases.append(dict(family='selector pair times data', **case(m,terms+extra,k+2,'linear',95204)))
    cases.append(dict(family='noncommuting donor',**case(12,donor_terms(True),28,'linear',95205)))
    return dict(four_selectors=cases, controls=controls(), six_selectors=six_cases(),shared_donors=shared_donors(),
                six_partition_audit=six_partition_audit(),
                hidden_six=[hidden_six(n,e,mode) for n,e,mode in
                            ((2,11,'linear'),(2,21,'permutation'),(2,21,'linear'),(3,21,'linear'))],
                subfield_partition=[subfield_partition(w) for w in (4,5,6,7,8,12,16,27,64)])


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    dest = parser.parse_args().destination
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(measure(),indent=2,sort_keys=True)+'\n')
