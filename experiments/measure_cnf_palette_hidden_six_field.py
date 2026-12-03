"""Replay exact six-selector fits, charging recognition, a physical lift and verification."""
from argparse import ArgumentParser
from functools import partial
from itertools import combinations
import json
from pathlib import Path
from random import Random

from . import cnf_palette_cubic_slice_check as check
from . import cnf_palette_hidden_six_field as hidden
from . import measure_cnf_palette_four_selectors as prior

six, core, meter = prior.six, prior.core, prior.meter


def refinement_terms(copies, exponent, coefficient=1, slot=0):
    """Cubic part of a trace monomial times the specified data coordinate."""
    if not 0 <= slot < 2*copies or not 1 <= coefficient < 64:
        raise ValueError('invalid field coordinate or coefficient')
    logs,powers,traces = six.field_tables(meter())
    terms = []
    for i in range(6):
        table = [0]+[traces[powers[(logs[coefficient]+i+exponent*logs[t])%63]] for t in range(1,64)]
        for mask in hidden.anf_terms(table,6):
            if mask.bit_count()==2:
                terms.append((mask << (12*copies)) | (1 << (6*slot+i)))
    return terms


def scan(slices, run, record):
    """Search mixed slopes once for all minimum-weight targets allowed by linear dependencies."""
    d = slices.data_bits
    eqs = []
    for t in range(64):
        eq = prior.four.three.alignment_equation(slices,run,labels=1 << t)
        run.reserve(eq.edges.words+6)
        eqs.append(eq)
    cert = six.hidden_obstruction(slices,run,equations=eqs)
    dependencies = cert['dependencies']
    weight = cert['minimum_misses_lower_bound']
    # Packed Boolean Moebius transform. Keep the coefficients of degree >2.
    upper = [six.truth((1 << j,)) for j in range(6)]
    high = sum(1 << t for t in range(64) if t.bit_count()>2)
    def project(word):
        for j,mask in enumerate(upper):
            word ^= (word << (1 << j)) & mask
        run.visit('project_candidate_signs',64)
        return word & high
    targets = {}
    for missed in combinations(range(1,64),weight):
        error = sum(1 << t for t in missed)
        syndrome = sum(core.parity(error & v) << j for j,v in enumerate(dependencies))
        run.visit('filter_sign_targets',12+8*len(dependencies))
        if syndrome==cert['syndrome']:
            targets[project(error)] = error
    run.reserve(8*len(targets)+32)
    record.update(target_weight=weight,eligible_targets=len(targets),attempts=0)
    max_slope = (1 << (6*d))-1
    step = Random(95300).getrandbits(6*d) | 1
    point = 0
    while True:
        record['attempts'] += 1
        word = sum(eq.value(point,run) << t for t,eq in enumerate(eqs))
        error = targets.get(project(word))
        if error is not None:
            signs = [(word ^ error) >> t & 1 for t in range(64)]
            masks = [(point >> (d*j)) & ((1 << d)-1) for j in range(6)]
            fit = slices.lift_coefficients(0,slices.slopes[0],masks,signs,run)
            return fit,tuple(t for t in range(64) if error & (1 << t))
        point = (point+step) & max_slope
        run.visit('advance_slope_scan',9+5*((6*d+63)//64))
        if not point:
            return None


def physical(copies, phase, mode, seed, *, refinement=None, coefficient=1,
             extra_bits=0, compare=False, joint_slopes=True, extra_terms=(), expected_misses=None):
    essential = 12*copies+6
    k = essential+extra_bits
    terms = prior.six_field_terms(copies,phase,coefficient)
    if refinement is not None:
        terms += refinement_terms(copies,refinement)
    if extra_terms:
        terms = sorted(set(terms).symmetric_difference(extra_terms))
    if mode=='named':
        poly,affine = prior.previous.named_polynomial(k,terms),0
    else:
        poly,affine,_,_ = prior.prior.study.fixture(k,terms,essential,1,seed,mode)
    if expected_misses is not None:
        expected = expected_misses
    elif phase in (11,21):
        square = six.multiply(coefficient,coefficient)
        fourth = six.multiply(square,square)
        eighth = six.multiply(fourth,fourth)
        forbidden = coefficient ^ fourth ^ six.multiply(eighth,eighth) if phase==21 else 0
        expected = 0 if not forbidden or refinement in (6,18,20) else (1 if refinement in (12,24) else 2)
    else:
        raise ValueError('supply the expected optimum for this phase')
    row = dict(copies=copies,physical_bits=k,phase_exponent=phase,coefficient=coefficient,
               refinement_exponent=refinement,mixing=mode,seed=seed,source_terms=len(poly.terms))
    for route in (('field','scan') if compare else ('field',)):
        run = meter(poly.words+4)
        record = {}
        stage = 'acquire'
        try:
            law = core.factor(poly,run)
            run.reserve(law.words)
            stage = 'recover_selectors'
            slices = prior.pencils.recover_slices(law,6,run,slope=affine,constant=seed%2)
            if slices is None:
                raise AssertionError('missing promised selectors')
            run.reserve(slices.words)
            record['acquire_and_recognize_work'] = mark = run.work
            stage = 'solve'
            if route=='field':
                result = hidden.solve_slices(slices,run,joint_slopes=joint_slopes)
                if result is None:
                    record.update(status='declined',constructive_work=run.work)
                    stage = 'certify_remaining_bound'
                    cert = six.hidden_obstruction(slices,run)
                    record.update(minimum_misses_lower_bound=cert['minimum_misses_lower_bound'],
                                  sign_dependencies=cert['dependencies'],sign_syndrome=cert['syndrome'])
                else:
                    fit,missed = result.quadratic,result.missed_labels
                    record.update(dirty_pairs=result.dirty_pairs,syndrome_rank=result.obstruction_rank,
                                  clean_pairs_used=result.clean_pairs_used)
                    if result.templates_tried:
                        record.update(joint_template=result.joint_template,eligible_targets=result.eligible_targets,
                                      templates_tried=result.templates_tried)
                    if result.orbit_parameters:
                        record['orbit_parameters'] = result.orbit_parameters
                    if result.prescribed_method:
                        record['prescribed_method'] = result.prescribed_method
            else:
                with hidden.sums.workspace(run):
                    result = scan(slices,run,record)
                if result is None:
                    record.update(status='exhausted')
                else:
                    fit,missed = result
            if result is not None:
                run.reserve(fit.edges.words+12)
                record['solve_and_lift_work'] = run.work-mark
                mark = run.work
                stage = 'verify_original'
                scores = check.check_source(poly,affine,seed%2,fit,slices.forms[-6:],run)
                scale = 1 << extra_bits
                exact = scale*((1 << (12*copies))+((63-2*expected) << (6*copies)))
                if (sum(scores)!=exact or len(missed)!=expected or
                        tuple(t for t,v in enumerate(scores) if v<0)!=missed or
                        (route=='field' and result.correlation!=exact)):
                    raise AssertionError('signed physical sums disagree with the predicted optimum')
                record.update(status='checked',correlation=exact,missed_labels=missed,
                              verifier_work=run.work-mark)
                if route=='field':
                    record['physical_witness'] = dict(selectors=slices.forms[-6:],slope=fit.slope,
                            constant=fit.constant,quadratic_rows=fit.edges.neighbors)
        except prior.previous.LimitReached as exc:
            record.update(status='budget',stage=stage,resource=exc.resource,required=exc.required)
        row[route] = dict(**record,**prior.prior.cost(run))
    return row


def nonfield():
    terms = prior.prior.terms_for(12,6,4105)
    poly,affine,_,_ = prior.prior.study.fixture(30,terms,30,1,95304,'linear')
    run = meter(poly.words+4)
    law = core.factor(poly,run)
    run.reserve(law.words)
    slices = prior.pencils.recover_slices(law,6,run,slope=affine)
    if slices is None:
        raise AssertionError('control must reach scalar recognition')
    run.reserve(slices.words)
    if hidden.scalar_field(slices,run) is not None:
        raise AssertionError('accepted a scalar space that is not closed under multiplication')
    return dict(status='declined',full_rank_differences=63,**prior.prior.cost(run))


def native(copies, *, joint_slopes=False):
    run = meter(64*(4+(12*copies+63)//64))
    _,_,traces = six.field_tables(run)
    masks = [(1 << i) | (1 << j) for i,j in combinations(range(1,6),2)]
    defects = [sum(1 << (12*j) for j,m in enumerate(masks) if (t & m)==m) for t in range(64)]
    phase = six.truth(prior.trace_terms(21))
    run.visit('read_field_chart',64*(100+12*len(masks)))
    fit = hidden.codes.solve_refinement(phase,defects,copies,run,joint_slopes=joint_slopes)
    if fit is None:
        raise AssertionError('failed to recover the promised ten-direction fit')
    mark = run.work
    missed = []
    for t,added in enumerate(hidden.codes.binary_sums(fit.slope_basis)):
        point = defects[t] ^ added
        sign = ((phase ^ fit.selector_truth) >> t) & 1
        for group in range(copies):
            b,c = (point >> (12*group)) & 63,(point >> (12*group+6)) & 63
            if t:
                y = next(y for y in range(64) if six.multiply(t,y)==b)
                run.visit('check_field_equation',72*(y+2))
                sign ^= traces[six.multiply(c,y)]
            elif b or c:
                raise AssertionError('unmatched flat slope')
        if sign:
            missed.append(t)
    if tuple(missed)!=fit.missed_labels:
        raise AssertionError('wrong signed field sums')
    return dict(copies=copies,bits=12*copies+6,supplied_data_directions=10,missed_labels=missed,
                syndrome_rank=fit.obstruction_rank,clean_pairs_used=fit.clean_pairs_used,
                solve_work=mark,check_work=run.work-mark,**prior.prior.cost(run))


def shared_tree(n,balanced,mixed):
    """Join attainable five-bit syndromes on a supplied tree, reserving four clean pairs at its root."""
    run = meter(n+100)
    logs,powers,traces = six.field_tables(run)
    checks = [0]+[powers[-21*logs[t]%63] | (powers[-27*logs[t]%63] << 6) for t in range(1,64)]
    def project(values):
        answer = 0
        for t in range(1,64):
            if values[t]:
                answer ^= checks[t]
        run.visit('project_tree_label_word',64*12)
        return answer
    phase = project([traces[powers[21*logs[t]%63]] if t else 0 for t in range(64)])
    leaves = []
    for exponent in ((12,6) if mixed else (12,)):
        # A leaf supplies Tr(t^21 + t^exponent X). Only the Y slope
        # contributes to its two missing coefficients, linearly.
        values = {phase}
        for j in range(6):
            for u in range(6):
                contribution = project([0]+[traces[powers[(u+logs[t]*(exponent+(1<<j)-1))%63]]
                                             for t in range(1,64)])
                run.visit('extend_leaf_syndromes',64*18+8*len(values))
                values |= {v ^ contribution for v in values}
        leaves.append(values)
    run.reserve(sum(4*len(v) for v in leaves))
    def join(lo,hi):
        with hidden.sums.workspace(run):
            run.reserve(20)
            run.visit('read_field_tree',8)
            if hi-lo==1:
                return leaves[lo%len(leaves)],0
            mid = (lo+hi)//2 if balanced else hi-1
            left,ld = join(lo,mid)
            run.reserve(4*len(left))
            right,rd = join(mid,hi)
            run.reserve(4*(32+len(right)))
            run.visit('join_field_syndromes',8*len(left)*len(right))
            return {a^b for a in left for b in right},1+max(ld,rd)
    values,depth = join(0,n)
    run.reserve(4*len(values))
    misses = 0 if 0 in values else (1 if values.intersection(checks[1:]) else 2)
    if len(values)!=(32 if mixed else 8) or misses!=(0 if mixed else n%2):
        raise AssertionError('unexpected root syndrome coset')
    return dict(leaves=n,mixed=mixed,depth=depth,joins=n-1,root_syndromes=len(values),
                minimum_misses=misses,reserved_clean_pairs=4,**prior.prior.cost(run))


def measure():
    separate = partial(physical,joint_slopes=False)
    cases = [separate(2,21,'named',95300,coefficient=0,compare=True),
             separate(2,11,'linear',95206,compare=True),
             separate(2,21,'permutation',95206,compare=True),
             separate(2,21,'linear',95206,compare=True),
             separate(2,21,'linear',95301,coefficient=32,extra_bits=3),
             separate(3,21,'linear',95206,compare=True),
             separate(4,21,'linear',95206),
             separate(5,21,'linear',95206),
             separate(2,21,'linear',95206,refinement=12),
             separate(5,21,'permutation',95206,refinement=12),
             separate(5,21,'permutation',95206,refinement=6)]
    return dict(physical=cases,nonfield_control=nonfield(),supplied_chart=[native(r) for r in (14,32,64)],
                supplied_trees=[shared_tree(n,balanced,mixed) for n in (15,64,255)
                                for mixed in (False,True) for balanced in (True,False)])


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    destination = parser.parse_args().destination
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(json.dumps(measure(),indent=2,sort_keys=True)+'\n')
