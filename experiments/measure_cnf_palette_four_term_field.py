"""Exhaust normalized four-term GF(64) refinements and verify two-pair witnesses."""
from argparse import ArgumentParser
from collections import Counter
from functools import lru_cache, reduce
from hashlib import sha256
from itertools import combinations
import json
from operator import xor
from pathlib import Path
from random import Random

from . import measure_cnf_palette_three_term_field as prev

prior = prev.prior
codes, meter = prev.codes, prev.meter
EXPONENTS = tuple(e for e in prior.POWERS if e!=20)
PHASE_EXPONENT = 21


def basis(words):
    """Echelon rows retaining a binary combination of the original columns."""
    rows = {}
    for i,word in enumerate(words):
        choice = 1 << i
        while word:
            pivot = word.bit_length()-1
            if pivot not in rows:
                rows[pivot] = word,choice
                break
            value,mask = rows[pivot]
            word ^= value
            choice ^= mask
    return tuple((1 << p,*rows[p]) for p in sorted(rows,reverse=True))


def reduction(word, rows):
    choice = 0
    for bit,value,mask in rows:
        if word & bit:
            word ^= value
            choice ^= mask
    return word,choice


def coefficient_orbits(support):
    # The bitmap is reused one support at a time. Increasing encoded indices
    # select the lexicographically least still-unassigned log-ratio triple.
    p = support[0]
    actions = [tuple(tuple((v*(1 << j)+3*h*(e-p))%63 for j in range(6) for h in range(21))
                     for v in range(63)) for e in support[1:]]
    seen = bytearray(63**3)
    for index in range(len(seen)):
        if seen[index]:
            continue
        a,tail = divmod(index,3969)
        b,c = divmod(tail,63)
        members = {i*3969+j*63+k for i,j,k in zip(actions[0][a],actions[1][b],actions[2][c])}
        assert min(members)==index and not any(seen[i] for i in members)
        for i in members:
            seen[i] = 1
        yield (a,b,c),members
    assert all(seen)


def field_values(support, coeffs, field):
    table,powers,_,_ = field
    return [reduce(xor,(table[c][row[e]] for c,e in zip(coeffs,support)),0) for row in powers]


def census():
    field = prior.field_arithmetic()
    table,powers,trace,inverse = field
    phase = sum(trace[row[PHASE_EXPONENT]] << t for t,row in enumerate(powers))
    masks = [m for m in range(1,64) if m.bit_count()<=2]
    selectors = [sum(((t & m)==m) << t for t in range(64)) for m in masks]
    coordinates = [selectors[masks.index(1 << j)] for j in range(6)]

    def columns(values):
        quotient = [table[v][z] for v,z in zip(values,inverse)]
        bits = [sum(trace[table[q][1 << j]] << t for t,q in enumerate(quotient)) for j in range(6)]
        return [v & b for v in coordinates for b in bits]

    common = basis(selectors+columns([row[4] for row in powers]))
    assert len(common)==39
    checks = [powers[z][21] | (powers[z][27] << 6) for z in inverse]
    def syndrome(word):
        return reduce(xor,(v for t,v in enumerate(checks) if (word >> t) & 1),0)
    assert syndrome(phase)==1

    projected,changes = {},{}
    for e in sorted(set(EXPONENTS) | {8,16,32}):
        for c in range(1,64):
            words = columns([table[c][row[e]] for row in powers])
            projected[e,c] = tuple(reduction(v,common)[0] for v in words)
            changes[e,c] = tuple(syndrome(v) for v in words)

    targets = []
    for weight in range(3):
        group = []
        for labels in combinations(range(1,64),weight):
            target = phase ^ sum(1 << t for t in labels)
            group.append((syndrome(target),reduction(target,common)[0],target,labels))
        targets.append(group)

    @lru_cache(None)
    def minimum_targets(image):
        allowed = set(image)
        for group in targets:
            eligible = [(q,t,labels) for sy,q,t,labels in group if sy in allowed]
            if eligible:
                return eligible
        raise AssertionError('missing syndrome leader')

    @lru_cache(None)
    def extra(p,trial):
        j,i = divmod(trial,7)
        coeffs = tuple(table[powers[c][1 << j]][powers[2][3*i*(e-p)%63]]
                       for e,c in zip((8,16,32),(1,2,3)))
        return (tuple(reduce(xor,v) for v in zip(*(projected[e,c] for e,c in zip((8,16,32),coeffs)))),
                field_values((8,16,32),coeffs,field))

    counts,probes = Counter(),Counter()
    chart = prior.six.field_tables(meter())
    profiles,exceptions,samples = [],[],[]
    digest = sha256()
    for support in combinations(EXPONENTS,4):
        histogram = Counter()
        score_run = meter()
        reps = 0
        sample = Random(95450+sum(1 << e for e in support)).randrange(63**3)
        for ratios,members in coefficient_orbits(support):
            coeffs = (1,)+tuple(powers[2][v] for v in ratios)
            keys = tuple(zip(support,coeffs))
            image = {0}
            for cols in zip(*(changes[key] for key in keys)):
                change = reduce(xor,cols)
                if change not in image:
                    image |= {v^change for v in image}
            eligible = minimum_targets(tuple(sorted(image)))
            data = tuple(reduce(xor,v) for v in zip(*(projected[key] for key in keys)))
            previous = []
            for trial in range(42):
                added,left = extra(support[0],trial)
                rows = basis(x^y for x,y in zip(data,added))
                for q,target,labels in eligible:
                    rem,solution = reduction(q,rows)
                    if not rem:
                        break
                else:
                    if trial<14 and len(eligible)==1:
                        previous.append(rem)
                    continue
                break
            else:
                raise AssertionError(('uncovered four-term orbit',support,coeffs))

            # Decode the dirty right slope in ordinary binary input coordinates.
            # Recover the common correction afresh, then recompute all 64 signs
            # with direct field multiplication on the original (unprojected) word.
            values = field_values(support,coeffs,field)
            right_cols = [(solution >> (6*j)) & 63 for j in range(6)]
            right_vals = codes.binary_sums(right_cols)
            dirty_word = sum(trace[table[table[v^b][z]][c]] << t for t,(v,b,z,c)
                             in enumerate(zip(values,left,inverse,right_vals)))
            residual,choice = reduction(target^dirty_word,common)
            assert not residual
            selector = reduce(xor,(v for i,v in enumerate(selectors) if choice & (1 << i)),0)
            clean_choice = choice >> len(selectors)
            slopes = tuple(left[1 << j] | (right_cols[j] << 6) | (powers[1 << j][4] << 12)
                           | (((clean_choice >> (6*j)) & 63) << 18) for j in range(6))
            fit = codes.NativeSolution(selector,slopes,labels,0,1)
            assert prev.wrong_labels(phase,values,2,fit,field)==labels, (support,coeffs)
            digest.update(bytes((*support,*coeffs,trial,len(labels),*labels)))
            digest.update(selector.to_bytes(8,'little'))
            for v in slopes:
                digest.update(v.to_bytes(3,'little'))
            histogram[len(labels)] += len(members)
            c = dict(keys)
            score = codes.shared_data_misses(1,[tuple(c.get(e,0) for e in (6,12,18,20,24))],chart,score_run)
            assert score==len(labels)
            probes[trial+1] += 1
            reps += 1
            if trial>=14:
                assert len(previous)==14 and all(previous) and not labels
                exceptions.append(dict(support=support,coefficients=coeffs,orbit_size=len(members),
                                       zero_error_remainders=previous,successful_trial=trial+1,
                                       selector=selector,slope_basis=slopes))
            if sample in members:
                a,tail = divmod(sample,3969)
                b,c = divmod(tail,63)
                samples.append((support,(1,powers[2][a],powers[2][b],powers[2][c]),len(labels)))
        assert sum(histogram.values())==63**3
        counts.update(histogram)
        profiles.append(dict(support=support,orbits=reps,misses=dict(histogram),
                             closed_form_score_work=score_run.work))
    assert len(profiles)==len(samples)==126 and sum(counts.values())==31505922
    return dict(profiles=profiles,orbits=sum(probes.values()),normalized_inputs=sum(counts.values()),
                optimum_misses=dict(counts),trial_histogram=dict(probes),exceptions=exceptions,
                witness_sha256=digest.hexdigest(),offline=dict(bitmap_bytes_per_support=63**3,
                group_actions=126*sum(probes.values()),projected_column_sets=len(projected),
                source_signs_rechecked=64*sum(probes.values()),binary_span_eliminations=sum(
                k*v for k,v in probes.items()))),samples


def online_panel(samples, exceptions):
    field = prior.field_arithmetic()
    _,powers,trace,_ = field
    phase = sum(trace[row[21]] << t for t,row in enumerate(powers))
    panels = []
    for kind,group in [('one_raw_member_per_support',samples),('old_portfolio_failures',
                        [(r['support'],r['coefficients'],0) for r in exceptions])]:
        totals = {s:Counter() for s in ('orbit','enumerate','algebraic')}
        for support,coeffs,weight in group:
            values = field_values(support,coeffs,field)
            for strategy,tot in totals.items():
                run = meter(272)
                try:
                    fit = codes.solve_refinement(phase,values,2,run,joint_slopes=strategy)
                    if fit:
                        assert len(fit.missed_labels)==weight
                        assert prev.wrong_labels(phase,values,2,fit,field)==fit.missed_labels
                        run.visit('independent_full_label_check',64*(6*8+2*32+6*6))
                        tot['checked'] += 1
                        if fit.prescribed_method:
                            tot[fit.prescribed_method] += 1
                        tot['max_tries'] = max(tot['max_tries'],fit.templates_tried)
                    else:
                        tot['declined'] += 1
                except prior.prior.prior.previous.LimitReached:
                    tot['budget'] += 1
                tot['work'] += run.work
                tot['max_work'] = max(tot['max_work'],run.work)
                tot['peak_words'] = max(tot['peak_words'],run.peak)
        assert totals['orbit']['checked']==len(group)
        assert totals['algebraic']['checked']==len(group)
        panels.append(dict(panel=kind,inputs=len(group),costs=totals))
    return panels


def support_panel():
    """Exercise all 1,024 support patterns in source coordinates, in all four phase classes."""
    field = prior.field_arithmetic()
    table,powers,trace,_ = field
    chart = prior.six.field_tables(meter())
    rng = Random(95470)
    modes,weights = Counter(),Counter()
    peak = maximum = total = 0
    digest = sha256()
    for mask in range(1 << len(prior.POWERS)):
        coeffs = {e:rng.randrange(1,64) for j,e in enumerate(prior.POWERS) if mask & (1 << j)}
        active = [tuple(coeffs.get(e,0) for e in (6,12,18,20,24))]
        # Include free linear and t-times-linear terms, and vary which axis holds P.
        coeffs.update({2:rng.randrange(64),8:rng.randrange(64),17:rng.randrange(64)})
        slot = rng.randrange(4)
        values = [v << (6*slot) for v in field_values(coeffs,coeffs.values(),field)]
        for scalar in (0,1,32,33):
            gamma = scalar^powers[scalar][4]^powers[scalar][16]
            free = rng.randrange(64)
            phase = sum((1 ^ trace[table[scalar][row[21]]] ^ trace[table[free][row[11]]]) << t
                        for t,row in enumerate(powers))
            run = meter(272)
            fit = codes.solve_refinement(phase,values,2,run,joint_slopes='algebraic')
            expected = codes.shared_data_misses(gamma,active,chart,meter())
            assert fit and len(fit.missed_labels)==expected
            assert prev.wrong_labels(phase,values,2,fit,field)==fit.missed_labels
            run.visit('independent_full_label_check',64*(6*8+2*32+6*6))
            modes[fit.prescribed_method or 'cubic_cancellation'] += 1
            weights[expected] += 1
            maximum,peak,total = max(maximum,run.work),max(peak,run.peak),total+run.work
            digest.update(fit.selector_truth.to_bytes(8,'little'))
            for col in fit.slope_basis:
                digest.update(col.to_bytes(3,'little'))
    return dict(supports=1024,checked=sum(weights.values()),modes=dict(modes),misses=dict(weights),
                total_work=total,largest_work=maximum,peak_words=peak,witness_sha256=digest.hexdigest())


def physical_panel():
    field = prior.field_arithmetic()
    chart = prior.six.field_tables(meter())
    cases = [((6,10,12,48),(1,1,6,48),2,'linear'),
             ((6,10,12,48),(1,1,6,48),2,'named'),
             ((18,24,34,36,40,48),(41,60,31,47,5,11),2,'linear'),
             ((24,34,36,40,48),(3,7,9,13,51),3,'linear'),
             ((10,34,36,40,48),(1,2,3,4,5),4,'linear'),
             (EXPONENTS,tuple(range(1,10)),5,'permutation'),
             (EXPONENTS,tuple(range(1,10)),5,'linear')]
    rows = []
    for support,coeffs,copies,mode in cases:
        terms = set()
        for e,c in zip(support,coeffs):
            # One field functional touches all native axes before the hidden
            # linear mixing. Its nonzero weights can be absorbed in a change of basis.
            for slot in range(2*copies):
                weight = field[0][c][1+slot]
                terms.symmetric_difference_update(prior.prior.refinement_terms(copies,e,weight,slot))
        data = dict(zip(support,coeffs))
        expected = codes.shared_data_misses(1,[tuple(data.get(e,0) for e in (6,12,18,20,24))],chart,meter())
        strategies = ('algebraic','orbit','enumerate') if len(support)==4 else ('algebraic',)
        for strategy in strategies:
            row = prior.prior.physical(copies,21,mode,95473,joint_slopes=strategy,
                                       extra_terms=terms,expected_misses=expected)
            assert row['field']['status']=='checked' or (
                row['field']['status']=='budget' and (strategy=='enumerate' or copies==5 and mode=='linear'))
            rows.append(dict(strategy=strategy,support=support,coefficients=coeffs,**row))
    return rows


def two_marked_control():
    field = prior.field_arithmetic()
    _,powers,trace,_ = field
    phase = sum(trace[row[21]] << t for t,row in enumerate(powers))
    values = [row[12] | (row[24] << 12) for row in powers]
    run = meter(272)
    small = codes.solve_refinement(phase,values,2,run,joint_slopes='algebraic')
    assert small is None
    large = codes.solve_refinement(phase,values,3,meter())
    assert len(large.missed_labels)==1 and prev.wrong_labels(phase,values,3,large,field)==large.missed_labels
    terms = set(prior.prior.refinement_terms(3,36,36,0)) ^ set(prior.prior.refinement_terms(3,34,13,2))
    hidden = prior.prior.physical(3,21,'linear',95474,extra_terms=terms,expected_misses=2,joint_slopes='algebraic')
    assert hidden['field']['status']=='checked' and hidden['field']['prescribed_method']=='one_spare'
    return dict(marked_directions=2,exponents=(12,24),two_pair_encoder='declined',
                syndrome_lower_bound=1,work_before_decline=run.work,three_pair_misses=large.missed_labels,
                hidden_two_direction_control=hidden)


def ten_marks():
    # A triangular invertible coefficient matrix really uses ten field directions.
    field = prior.field_arithmetic()
    _,powers,trace,_ = field
    phase = sum(trace[row[21]] << t for t,row in enumerate(powers))
    exponents = (6,10,12,18,24,34,36,40,48,20)
    rng = Random(95477)
    rows = []
    for j in range(10):
        coeffs = [0]*10
        coeffs[j] = rng.randrange(1,64)
        for k in range(j+1,9):
            coeffs[k] = rng.randrange(64)
        rows.append(coeffs)
    columns = [field_values(exponents,row,field) for row in rows]
    values = [sum(v[t] << (12*i) for i,v in enumerate(columns)) for t in range(64)]
    run = meter(64*8)
    fit = codes.solve_refinement(phase,values,11,run)
    assert fit and fit.prescribed_method=='one_spare' and not fit.missed_labels
    assert prev.wrong_labels(phase,values,11,fit,field)==()
    run.visit('independent_full_label_check',64*(6*8+11*32+6*6))
    return dict(copies=11,bits=138,exponents=exponents,coefficient_matrix=rows,misses=fit.missed_labels,
                slope_basis=fit.slope_basis,selector=fit.selector_truth,method=fit.prescribed_method,
                work=run.work,peak_words=run.peak)


def measure():
    if not __debug__:
        raise RuntimeError('Run the finite certificate with Python assertions enabled.')
    audit,samples = census()
    trees = prior.shared_data(reserved_pairs=1,joint_slopes='algebraic',proportional=True)
    return dict(census=audit,online=online_panel(samples,audit['exceptions']),all_supports=support_panel(),
                physical=physical_panel(),shared_trees=trees,two_marked=two_marked_control(),
                ten_marked=ten_marks())


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    path = parser.parse_args().destination
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(measure(),indent=2,sort_keys=True)+'\n')
