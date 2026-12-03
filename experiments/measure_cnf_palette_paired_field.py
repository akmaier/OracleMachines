"""Certify a common pair of slope maps on independent and singly dependent field coefficients."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations, product
import json
from pathlib import Path
from random import Random

from . import measure_cnf_palette_four_term_field as prev

codes, meter, prior = prev.codes, prev.meter, prev.prior
EXPONENTS = prior.POWERS


def rank(words):
    """Binary rank with a leading-bit pivot, including for the five-bit syndrome."""
    pivots = [0]*64
    size = 0
    for word in words:
        while word:
            top = word.bit_length()-1
            if pivots[top]:
                word ^= pivots[top]
            else:
                pivots[top] = word
                size += 1
                break
    return size


def xor_columns(left,right):
    return tuple(a^b for a,b in zip(left,right))


def census():
    table,powers,trace,inverse = prior.field_arithmetic()
    selectors = [prior.six.truth((m,)) for m in range(1,64) if m.bit_count()<=2]
    low = prev.basis(selectors)
    coordinates = [prior.six.truth((1 << j,)) for j in range(6)]
    def columns(values):
        quotient = [table[v][z] for v,z in zip(values,inverse)]
        words = [sum(trace[table[q][1 << i]] << t for t,q in enumerate(quotient)) for i in range(6)]
        return tuple(prev.reduction(word & axis,low)[0] for axis in coordinates for word in words)
    # Construct the entire clean image independently from the trace exponents.
    clean = prev.basis([prev.reduction(sum(trace[table[c][r[e]]] << t for t,r in enumerate(powers)),low)[0]
                        for e in (7,11,15,19,23,31,63) for c in (1,2,4,8,16,32)])
    assert len(low)==21 and len(clean)==37
    raw = {e:[columns([table[a][r[e]] for r in powers]) for a in range(64)] for e in EXPONENTS}
    syndrome = {e:[tuple(prev.reduction(w,clean)[0] for w in vector) for vector in family]
                for e,family in raw.items()}
    top = [r[32] for r in powers]
    weighted_top = [columns([table[c][v] for v in top]) for c in range(64)]
    weighted_middle = {}
    for weight in (2,4):
        middle = [r[4]^table[weight][r[8]]^r[16] for r in powers]
        weighted_middle[weight] = [columns([table[c][v] for v in middle]) for c in range(64)]

    def fitted(u,v,weight):
        return xor_columns(weighted_top[u],weighted_middle[weight][v])

    def trace_dimension(vectors):
        # The two relative traces lose one dimension precisely when their
        # nonzero coefficient rows are proportional by an order-21 subgroup element.
        if 20 in vectors:
            return 63
        zero = (0,0)
        a = vectors.get(6,zero)+vectors.get(18,zero)
        b = vectors.get(12,zero)+vectors.get(24,zero)
        if not any(a):
            return 61 if any(b) else 58
        if not any(b):
            return 60
        i = next(i for i,v in enumerate(a) if v)
        ratio = table[b[i]][inverse[a[i]]]
        dependent = ratio and powers[ratio][21]==1 and all(table[ratio][x]==y for x,y in zip(a,b))
        return 62 if dependent else 63
    pair_cases = []
    for e,f in combinations(EXPONENTS,2):
        image = xor_columns(raw[e][1],weighted_top[1])+xor_columns(raw[f][1],weighted_middle[2][1])
        actual = rank(image)
        upper = len(clean)+rank(syndrome[e][1]+syndrome[f][1])
        fitted_basis = prev.basis(image)
        assert upper+21==trace_dimension({e:(1,0),f:(0,1)})
        assert actual==upper and all(prev.reduction(w,fitted_basis)[0]==0 for _,w,_ in clean)
        pair_cases.append(dict(exponents=(e,f),rank=actual+len(low)))

    def profile(e,f,g,coefficients):
        # The e and f columns form the ordered field basis. The g column is (a,b).
        left = [xor_columns(raw[e][1],col) for col in raw[g]]
        right = [xor_columns(raw[f][1],col) for col in raw[g]]
        left_checks = [xor_columns(syndrome[e][1],col) for col in syndrome[g]]
        right_checks = [xor_columns(syndrome[f][1],col) for col in syndrome[g]]
        forward_left = [xor_columns(ws,weighted_top[1]) for ws in left]
        forward_right = [xor_columns(ws,weighted_middle[2][1]) for ws in right]
        reverse_left = [xor_columns(ws,weighted_middle[2][1]) for ws in left]
        reverse_right = [xor_columns(ws,weighted_top[1]) for ws in right]
        counts,ranks = Counter(),Counter()
        for a,b in coefficients:
            upper = len(clean)+rank(left_checks[a]+right_checks[b])
            vectors = {e:(1,0),f:(0,1),g:(a,b)}
            assert upper+21==trace_dimension(vectors)
            ranks[upper+21] += 1
            if rank(forward_left[a]+forward_right[b])==upper:
                counts[1] += 1
                continue
            if rank(reverse_left[a]+reverse_right[b])==upper:
                counts[2] += 1
                continue
            attempt = 2
            for i,j in combinations(sorted(vectors),2):
                u,v = vectors[i],vectors[j]
                if table[u[0]][v[1]]==table[u[1]][v[0]]:
                    continue
                for weight in (2,4):
                    if {i,j}=={e,f} and weight==2:
                        continue
                    for one,two in ((u,v),(v,u)):
                        attempt += 1
                        extra_left = xor_columns(left[a],fitted(one[0],two[0],weight))
                        extra_right = xor_columns(right[b],fitted(one[1],two[1],weight))
                        if rank(extra_left+extra_right)==upper:
                            break
                    else:
                        continue
                    break
                else:
                    continue
                counts[attempt] += 1
                break
            else:
                raise AssertionError(('uncovered dependent profile',e,f,g,a,b,upper))
        return counts,ranks

    triples,totals = [],Counter()
    for e,f,g in combinations(EXPONENTS,3):
        counts,ranks = profile(e,f,g,((a,b) for a,b in product(range(64),repeat=2) if a or b))
        same,other = profile(e,g,f,((a,0) for a in range(1,64)))
        counts.update(same)
        ranks.update(other)
        assert sum(counts.values())==4158
        totals.update(counts)
        triples.append(dict(exponents=(e,f,g),first_full_rank=dict(counts),target_ranks=dict(ranks)))
    assert sum(totals.values())==498960
    return dict(pairs=pair_cases,triples=triples,first_full_rank=dict(totals),
                template_rank_tests=45+sum(k*v for k,v in totals.items()),
                dirty_column_table_words=10*64*36,stored_syndrome_words=10*64*36,
                weighted_template_words=3*64*36)


def native(phase, values, copies, field, *, strategy=True):
    run = meter(64*(4+(12*copies+63)//64))
    fit = codes.solve_refinement(phase,values,copies,run,joint_slopes=strategy)
    if fit is None:
        return dict(status='declined',work=run.work,peak_words=run.peak)
    assert prev.prev.wrong_labels(phase,values,copies,fit,field)==fit.missed_labels
    run.visit('independent_full_label_check',64*(6*8+copies*32+6*6))
    return dict(status='checked',work=run.work,peak_words=run.peak,missed_labels=fit.missed_labels,
                method=fit.prescribed_method,attempts=fit.templates_tried,
                slope_basis=fit.slope_basis,selector=fit.selector_truth)


def ten_pair_fixtures():
    field = prior.field_arithmetic()
    _,powers,trace,_ = field
    phase = sum(trace[row[21]] << t for t,row in enumerate(powers))
    exponents = (6,10,12,18,24,34,36,40,48,20)
    rng = Random(95520)
    matrix = []
    for j in range(10):
        row = [0]*j+[rng.randrange(1,64)]+[rng.randrange(64) for _ in exponents[j+1:]]
        matrix.append(row)
    data = [prev.field_values(exponents,row,field) for row in matrix]
    cases = []
    for mixed in (False,True):
        slots = [2*i+i%2 for i in range(10)]
        if mixed:
            slots = [0,1]+[2*i+i%2 for i in range(1,9)]
            assert matrix[2][-1] and matrix[3][-1]  # requires a nontrivial shear
        values = [sum(r[t] << (6*slot) for r,slot in zip(data,slots)) for t in range(64)]
        result = native(phase,values,10,field)
        assert result['method']==('mixed_spare' if mixed else 'paired_span') and not result['missed_labels']
        cases.append(dict(slots=slots,fit=result,previous=native(phase,values,10,field,strategy='algebraic')))
    return dict(bits=126,exponents=exponents,coefficient_matrix=matrix,cases=cases)


def nine_one_sided():
    field = prior.field_arithmetic()
    _,powers,trace,_ = field
    # Every nine-column minor is a Vandermonde determinant on distinct field
    # elements. The unique dependency uses all ten columns.
    matrix = [[powers[x][i] for x in range(1,11)] for i in range(9)]
    data = [prev.field_values(EXPONENTS,row,field) for row in matrix]
    slots = [2*i+i%2 for i in range(9)]
    values = [sum(row[t] << (6*slot) for row,slot in zip(data,slots)) for t in range(64)]
    phase = sum(trace[row[21]] << t for t,row in enumerate(powers))
    result = native(phase,values,9,field)
    assert result['method']=='paired_span' and not result['missed_labels']
    return dict(bits=114,exponents=EXPONENTS,slots=slots,coefficient_matrix=matrix,fit=result)


def controls():
    field = prior.field_arithmetic()
    table,powers,trace,_ = field
    records = []
    for rows,scalar,expected in [(({12:1},{24:1}),1,1),(({10:1},{34:1}),1,2),
                                (({6:1,34:1},{24:1,34:1}),58,0)]:
        values = [prev.field_values(row,row.values(),field) for row in rows]
        defects = [a|(b << 12) for a,b in zip(*values)]
        phase = sum(trace[table[scalar][r[21]]] << t for t,r in enumerate(powers))
        result = native(phase,defects,2,field)
        assert result['status']=='checked' and len(result['missed_labels'])==expected
        record = dict(coefficients=rows,scalar=scalar,fit=result)
        if scalar==58:
            # A parity check orthogonal to the first fixed span excludes the
            # unique zero-error target. Construct it from an unfilled echelon bit.
            first = [a^r[32] for a,r in zip(values[0],powers)]
            second = [b^r[4]^table[2][r[8]]^r[16] for b,r in zip(values[1],powers)]
            words = [prior.six.truth((m,)) for m in range(1,64) if m.bit_count()<=2]
            for vals in (first,second):
                for i,j in product(range(6),repeat=2):
                    words.append(sum(trace[table[table[v][field[3][t]]][1 << i]] << t
                                     for t,v in enumerate(vals) if t & (1 << j)))
            basis = prev.basis(words)
            remainder = prev.reduction(phase,basis)[0]
            bit = remainder & -remainder
            check = sum(bool(prev.reduction(1 << t,basis)[0] & bit) << t for t in range(1,64))
            assert all((w&check).bit_count()%2==0 for w in words) and (phase&check).bit_count()%2==1
            assert result['attempts']==2
            record.update(first_template_rank=len(basis),excluding_check=check)
        records.append(record)
    return records


def physical_cases():
    records = []
    for copies,extra,mode,compare in [(2,0,'named',True),(2,0,'linear',True),(2,12,'permutation',True),
                                      (2,24,'linear',False),(2,36,'linear',False)]:
        terms = set(prior.prior.refinement_terms(copies,12,1,0)) ^ set(prior.prior.refinement_terms(copies,24,1,2))
        row = prior.prior.physical(copies,21,mode,95500,extra_bits=extra,compare=compare,extra_terms=terms,
                                   expected_misses=1)
        assert row['field']['status'] in ('checked','budget')
        if not extra:
            assert row['field']['status']=='checked' and row['field']['prescribed_method']=='paired_span'
        records.append(row)
    return records


def mixed_source(copies,mode):
    # One or two fully occupied hyperbolic planes and independent radical
    # coefficients on all remaining pairs. Only native fixtures know these slots.
    cases = {3:((6,10,12,24),(0,1,2,4)),8:(EXPONENTS,(0,1,2,3,4,6,8,10,12,14)),
             9:(EXPONENTS,(0,1,2,4,6,8,10,12,14,16))}
    exponents,slots = cases[copies]
    terms = set()
    for e,slot in zip(exponents,slots):
        terms.symmetric_difference_update(prior.prior.refinement_terms(copies,e,1,slot))
    result = prior.prior.physical(copies,21,mode,95501,expected_misses=0,extra_terms=terms,
                                  joint_slopes='intrinsic' if copies==3 else True)
    if mode=='linear' and copies>=8:
        assert result['field']['status'] in ('checked','budget')
    else:
        assert result['field']['status']=='checked' and result['field']['prescribed_method']=='mixed_paired_span'
    return result


def measure():
    if not __debug__:
        raise RuntimeError('Run the finite certificate with Python assertions enabled.')
    return dict(census=census(),controls=controls(),ten_pairs=ten_pair_fixtures(),nine_one_sided=nine_one_sided(),
                physical=physical_cases(),
                mixed_sources=[mixed_source(n,mode) for n,mode in
                               ((3,'linear'),(8,'permutation'),(9,'named'),(9,'permutation'),(9,'linear'))],
                shared_trees=prior.shared_data(0,joint_slopes=True,marked=(2,4,8,16,32),proportional=True))


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    path = parser.parse_args().destination
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(measure(),sort_keys=True,indent=2)+'\n')
