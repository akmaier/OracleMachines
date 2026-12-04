"""Certify the four independent intrinsic columns of a two-pair GF(64) refinement."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations, product
from math import gcd
import json
from pathlib import Path
from random import Random

from . import measure_cnf_palette_three_mixed_field as prev

EXPONENTS = prev.EXPONENTS
GROUPS = ((6,34,48),(10,24,36),(12,18,40),(20,))


def representatives(spec,powers):
    """Normalize the first nonzero parameter under selector scaling, retaining stabilizer weights."""
    for first,(weight,domain) in enumerate(spec):
        if any(0 not in allowed for _,allowed in spec[:first]):
            break
        if len(domain)==1:
            continue
        stabilizer = gcd(63,weight)
        for index in range(stabilizer):
            for tail in product(*(allowed for _,allowed in spec[first+1:])):
                yield (0,)*first+(powers[2][index],)+tail,63//stabilizer
    if all(0 in allowed for _,allowed in spec):
        yield (0,)*len(spec),1


def moments(a,b,c,y,z,h,bit,field):
    table = field[0]
    result = [0]*63
    result[0] = bit
    for e,w in ((7,table[a][a]),(15,table[b][b]),(31,table[c][c]),(11,y),(19,z),(23,h)):
        for _ in range(6):
            result[e] = w
            w = table[w][w]
            e = 2*e%63
    return result


def rank_one_mask(a,b,c,m,table):
    mask = 0
    for i,e in enumerate(EXPONENTS):
        top = m[(e+31)%63]
        if (not m[e+1] and m[(e+3)%63]==table[a][top] and m[(e+7)%63]==table[b][top]
                and m[(e+15)%63]==table[c][top]):
            mask |= 1 << i
    return mask


def rank_one_census(field):
    table,powers,_,_ = field
    sub4 = [v for v in range(64) if powers[v][4]==v]
    sub8 = [v for v in range(64) if powers[v][8]==v]
    hist = Counter()
    spec = [(k,range(64)) for k in (47,39,35)]
    for (c,b,a),weight in representatives(spec,powers):
        m = moments(a,b,c,table[a][b],table[a][c],table[b][c],1,field)
        for u,v in product(sub4,sub8):
            m[21],m[27] = u,v
            hist[rank_one_mask(a,b,c,m,table)] += weight
    assert sum(hist.values())==64**3*32
    return hist


def rank_two_matrices(zeros,field):
    """Emit all rank-two symmetric moment matrices with the specified low moments zero, up to scale."""
    table,powers,_,inv = field
    ax,ay,az,_ = zeros
    whole,nonzero,zero = range(64),range(1,64),(0,)
    ys,zs = zero if ay else whole,zero if az else whole
    if not ax:
        for (c,y,z,b,a),weight in representatives(((47,whole),(11,ys),(19,zs),(39,whole),(35,nonzero)),powers):
            h = table[inv[a]][table[b][z]^table[c][y]] ^ table[b][c]
            yield (a,b,c,y,z,h),weight,(0,3)
    # With a=0 and b nonzero the rank-two condition is z=c*y/b.
    sections = [(whole,ys)] if not az else [(zero,ys),(nonzero,zero)]
    for cs,yvals in sections:
        for (h,c,y,b),weight in representatives(((23,whole),(47,cs),(11,yvals),(39,nonzero)),powers):
            z = table[inv[b]][table[c][y]]
            yield (0,b,c,y,z,h),weight,(1,3)
    for (c,z,h),weight in representatives(((47,nonzero),(19,zs),(23,whole)),powers):
        yield (0,0,c,0,z,h),weight,(2,3)
    for (y,z,h),weight in representatives(((11,ys),(19,zs),(23,whole)),powers):
        if y or z or h:
            pivot = (0,1) if y else ((0,2) if z else (1,2))
            yield (0,0,0,y,z,h),weight,pivot


def rank_two_census(supports,zeros,field,*,matrices=None):
    table,powers,_,inv = field
    active = sorted(set().union(*supports))
    positions = [tuple(active.index(e) for e in s) for s in supports]
    sub4 = {x for x in range(64) if powers[x][4]==x}
    sub8 = {x for x in range(64) if powers[x][8]==x}
    us = {0} if zeros[3] else sub4
    # An exponent has at most one short-orbit moment in its four high entries.
    short = {6:(2,us),12:(2,sub8),18:(0,us),20:(1,sub8),24:(0,sub8)}
    counts = [0]*len(supports)
    total = reps = 0
    source = rank_two_matrices(zeros,field) if matrices is None else matrices
    for params,weight,(p,q) in source:
        a,b,c,y,z,h = params
        m = moments(*params,0,field)
        M = ((table[a][a],y,z,a),(y,table[b][b],h,b),(z,h,table[c][c],c),(a,b,c,0))
        denom = table[M[p][p]][M[q][q]] ^ table[M[p][q]][M[p][q]]
        assert denom
        # Put the two left-kernel equations in systematic form on nonpivot entries.
        kernel = []
        for i in range(4):
            if i in (p,q):
                continue
            row = [0]*4
            row[i] = 1
            row[p] = table[inv[denom]][table[M[i][p]][M[q][q]] ^ table[M[i][q]][M[p][q]]]
            row[q] = table[inv[denom]][table[M[i][q]][M[p][p]] ^ table[M[i][p]][M[p][q]]]
            kernel.append((i,row))
        constraints = []
        for e in active:
            high = (m[(e+3)%63],m[(e+7)%63],m[(e+15)%63],m[(e+31)%63])
            residual = [high[i]^table[row[p]][high[p]]^table[row[q]][high[q]] for i,row in kernel]
            if e in short:
                index,domain = short[e]
                s,t = (row[index] for _,row in kernel)
            else:
                s=t=0
            if s or t:
                fixed = table[inv[s]][residual[0]] if s else table[inv[t]][residual[1]]
                if fixed not in domain or table[s][fixed]!=residual[0] or table[t][fixed]!=residual[1]:
                    constraints.append(None)
                else:
                    constraints.append((fixed,-1) if e in (6,18) else (-1,fixed))
            else:
                constraints.append(None if any(residual) else (-1,-1))
        for k,pos in enumerate(positions):
            u=v=-1
            for i in pos:
                condition = constraints[i]
                if condition is None:
                    break
                fu,fv = condition
                if fu>=0:
                    if u>=0 and u!=fu:
                        break
                    u=fu
                if fv>=0:
                    if v>=0 and v!=fv:
                        break
                    v=fv
            else:
                counts[k] += weight*(len(us) if u<0 else 1)*(8 if v<0 else 1)
        total += weight*len(us)*8
        reps += 1
    return dict(zip(supports,counts)),total,reps


def census(field):
    hist = rank_one_census(field)
    rows = {}
    grouped = defaultdict(list)
    for support in combinations(EXPONENTS,4):
        values = [sum(r[e] << (6*i) for i,e in enumerate(support)) for r in field[1]]
        g,_ = prev.original_distance(values,0,2,field)
        cert = prev.get_certificate(values,2,g)
        mask = sum(1 << EXPONENTS.index(e) for e in support)
        one = sum(n for k,n in hist.items() if k&mask==mask)
        counts = list(cert['counts'])
        initial = Fraction(cert['joint_bias_bound'])
        assert one<=cert['compatible_rank_one_upper']
        refined = initial+Fraction(one-cert['compatible_rank_one_upper'],(1 << (5-g))*64**2)
        row = dict(exponents=support,syndrome_rank=g,low_rank=cert['cubic_rank'],prior_bound=str(initial),
                   exact_rank_one=one,rank_one_bound=str(refined),rank_two_before=counts[2],absolute_bound=str(refined))
        rows[support] = row
        if refined>=1:
            grouped[tuple(bool(set(support)&set(group)) for group in GROUPS)].append(support)
    audits = []
    for zeros,supports in sorted(grouped.items()):
        counted,total,reps = rank_two_census(supports,zeros,field)
        audits.append(dict(zero_moments=zeros,field_representatives=reps,weighted_characters=total,
                           distinct_monomial_checks=reps*len(set().union(*supports)),
                           four_monomial_intersections=reps*len(supports)))
        for support,two in counted.items():
            row = rows[support]
            assert total==row['rank_two_before'] and two<=total
            bound = Fraction(row['rank_one_bound'])+Fraction(two-total,(1 << (5-row['syndrome_rank']))*64**4)
            row.update(exact_rank_two=two,absolute_bound=str(bound))
    counts = {key:sum(Fraction(row[key])<1 for row in rows.values())
              for key in ('prior_bound','rank_one_bound','absolute_bound')}
    open_supports = [s for s,row in rows.items() if Fraction(row['absolute_bound'])>=1]
    assert counts==dict(prior_bound=172,rank_one_bound=190,absolute_bound=209)
    assert open_supports==[(6,10,18,34)]
    return dict(certified_by_count=counts,exact_rank_one_masks=dict(hist),rank_two_checks=audits,
                supports=list(rows.values()))


def direct_mask(params,bit,u,v,field):
    """Build the binary character and evaluate its gradient and polar on physical field labels."""
    table,powers,_,inverse = field
    a,b,c,y,z,h = params
    coefficients = {7:table[a][a],15:table[b][b],31:table[c][c],11:y,19:z,23:h,21:u,27:v,63:bit}
    character = [0]*64
    for degree,value in coefficients.items():
        e = degree%63
        while True:
            for t in range(1,64):
                character[t] ^= table[value][powers[inverse[t]][e]]
            e,value = (2*e)%63,table[value][value]
            if e==degree%63:
                break
    assert set(character)<={0,1}
    selected = [t for t in range(1,64) if character[t]]
    def moment(e):
        value = 0
        for t in selected:
            value ^= powers[t][e%63]
        return value
    degrees = (4,8,16,32)
    matrix = [[moment(i+j-1) for i in degrees] for j in degrees]
    rank = prev.previous.field_rank(matrix,table,inverse)
    mask = 0
    for i,e in enumerate(EXPONENTS):
        grad = [moment(e+j-1) for j in degrees]
        if (not moment(e) and not moment(e+1)
                and prev.previous.field_rank(matrix+[grad],table,inverse)==rank):
            mask |= 1 << i
    return mask,rank


def unscaled_rank_one(field,rows):
    """Independently count compatible four-subsets without quotienting by selector scalings."""
    table,powers,_,_ = field
    four = [v for v in range(64) if powers[v][4]==v]
    eight = [v for v in range(64) if powers[v][8]==v]
    counts = Counter()
    characters = 0
    for a,b,c in product(range(64),repeat=3):
        if a and b and c:
            # m7=a², m11=ab and m19=ac and their conjugates are all nonzero.
            # Only exponent 20 can pass the low equation.
            continue
        vector = (a,b,c,1)
        m = moments(a,b,c,table[a][b],table[a][c],table[b][c],1,field)
        for u,v in product(four,eight):
            m[21],m[27] = u,v
            passing = []
            for e in EXPONENTS:
                if m[e+1]:
                    continue
                high = [m[(e+d-1)%63] for d in (4,8,16,32)]
                if high==[table[entry][high[-1]] for entry in vector]:
                    passing.append(e)
            counts.update(combinations(passing,4))
            characters += 1
    assert all(counts[tuple(row['exponents'])]==row['exact_rank_one'] for row in rows)
    return characters


def audit_characters(field,rows):
    """Check all short moments on selected rank-one and rank-two strata by direct interpolation."""
    table,powers,_,inverse = field
    four = [v for v in range(64) if powers[v][4]==v]
    eight = [v for v in range(64) if powers[v][8]==v]
    rng = Random(95700)
    one = two = 0
    for a,b,c in [(0,0,0),(1,0,0),(0,1,1),(0,0,19),(31,17,0),
                  tuple(rng.randrange(64) for _ in range(3))]:
        params = a,b,c,table[a][b],table[a][c],table[b][c]
        m = moments(*params,1,field)
        for u,v in product(four,eight):
            m[21],m[27] = u,v
            mask,rank = direct_mask(params,1,u,v,field)
            assert rank==1 and rank_one_mask(a,b,c,m,table)==mask
            one += 1
    grouped = defaultdict(list)
    for row in rows:
        if 'exact_rank_two' in row:
            support = tuple(row['exponents'])
            grouped[tuple(bool(set(support)&set(group)) for group in GROUPS)].append(support)
    for zeros,supports in grouped.items():
        ax,ay,az,au = zeros
        # Exercise every available principal-pivot case, including small
        # sparse matrices with more surviving monomials than a generic draw.
        y,z,h = (0 if ay else rng.randrange(1,64)),(0 if az else rng.randrange(1,64)),rng.randrange(1,64)
        samples = [((0,0,1,0,z,h),(2,3)),((0,0,0,0,0,h),(1,2)),
                   ((0,1,0,y,0,h),(1,3))]
        if y or z:
            samples.append(((0,0,0,y,z,h),(0,1) if y else (0,2)))
        if not ax:
            a,b,c = (rng.randrange(1,64) for _ in range(3))
            h = table[inverse[a]][table[b][z]^table[c][y]] ^ table[b][c]
            samples.append(((a,b,c,y,z,h),(0,3)))
        for params,pivot in samples:
            optimized,_,_ = rank_two_census(supports,zeros,field,matrices=[(params,1,pivot)])
            masks = Counter()
            for u,v in product([0] if au else four,eight):
                mask,rank = direct_mask(params,0,u,v,field)
                assert rank==2
                masks[mask] += 1
                two += 1
            for support in supports:
                wanted = sum(1 << EXPONENTS.index(e) for e in support)
                assert optimized[support]==sum(n for mask,n in masks.items() if mask&wanted==wanted)
    return dict(rank_one_physical_characters=one,rank_two_physical_characters=two,
                unscaled_rank_one_characters_checked=unscaled_rank_one(field,rows))


def mixed_values(support,matrix,field):
    sides = [prev.paired.prev.field_values(support,row,field) for row in matrix]
    return [sum(side[t] << (6*i) for i,side in enumerate(sides)) for t in range(64)]


def full_matrix(rng,field):
    while True:
        matrix = [[rng.randrange(64) for _ in range(4)] for _ in range(4)]
        if prev.previous.field_rank(matrix,field[0],field[3])==4:
            return matrix


def mixed_targets(field):
    rng = Random(95701)
    rows = []
    for support in combinations(EXPONENTS,4):
        matrix = full_matrix(rng,field)
        values = mixed_values(support,matrix,field)
        phase = rng.getrandbits(64)
        g,distance = prev.original_distance(values,phase,2,field)
        fit = prev.paired.native(phase,values,2,field,strategy='four_columns')
        assert fit['status']=='checked' and len(fit['missed_labels'])==distance
        old = prev.paired.native(phase,values,2,field,strategy='low_fiber')
        if old['status']=='checked':
            assert len(old['missed_labels'])==distance
        rows.append(dict(exponents=support,mixing=matrix,phase=phase,syndrome_rank=g,minimum_misses=distance,
                         fit=fit,previous=dict((k,v) for k,v in old.items() if k not in ('selector','slope_basis'))))
    return rows


def hard_targets(field):
    table,powers,_,_ = field
    rng = Random(95702)
    support = (6,10,18,34)
    # This three-column restriction still supplies all 18 cubic bits.
    matrices = [full_matrix(rng,field),[[1,0,0,0],[0,1,0,0],[0,0,1,0],[1,1,1,0]]]
    rows = []
    for matrix in matrices:
        values = mixed_values(support,matrix,field)
        translations = []
        for axis in range(4):
            a,b = ([rng.randrange(64) for _ in range(6)] for _ in range(2))
            translations.append((a,b))
            linear,section = map(prev.paired.codes.binary_sums,(a,b))
            for t in range(64):
                values[t] ^= (linear[t]^table[t][section[t]]) << (6*axis)
        # Prescribe each of the 32 syndromes of the *absolute* phase after
        # subtracting the original products, then check the exact minimum.
        basis = [0]*5
        pivots = {}
        for t in range(1,64):
            sy = powers[field[3][t]][21] | (powers[field[3][t]][27] << 6)
            for p,v in sorted(pivots.items(),reverse=True):
                if sy & (1 << p):
                    sy ^= v
            if sy:
                basis[len(pivots)] = 1 << t
                pivots[sy.bit_length()-1] = sy
        assert len(pivots)==5
        fixed = product_signs(values,field)
        parity_target = (1 << 64)-2
        tests = []
        for mask,error in enumerate(prev.paired.codes.binary_sums(basis)):
            phase = fixed^parity_target^error
            g,distance = prev.original_distance(values,phase,2,field)
            fit = prev.paired.native(phase,values,2,field,strategy='four_columns')
            assert fit['method']=='cubic_row' and len(fit['missed_labels'])==distance
            tests.append(dict(syndrome_index=mask,phase=phase,minimum_misses=distance,fit=fit))
        rows.append(dict(mixing=matrix,linear_and_section=translations,syndrome_rank=g,tests=tests))
    return rows


def product_signs(values,field):
    table,_,trace,inverse = field
    return sum(trace[table[inverse[t]][table[v & 63][(v >> 6) & 63]^table[(v >> 12) & 63][(v >> 18) & 63]]]
               << t for t,v in enumerate(values))


def physical_cases(field):
    _,powers,trace,_ = field
    phase = sum(trace[row[21]] << t for t,row in enumerate(powers))
    rows = []
    for support,mode in [((6,10,18,34),'named'),((6,10,18,34),'linear'),
                         ((12,18,40,48),'permutation'),((6,20,34,48),'linear')]:
        values = [sum(r[e] << (6*i) for i,e in enumerate(support)) for r in powers]
        _,distance = prev.original_distance(values,phase,2,field)
        terms = set()
        for axis,e in enumerate(support):
            terms.symmetric_difference_update(prev.prior.prior.refinement_terms(2,e,1,axis))
        row = prev.prior.prior.physical(2,21,mode,95703,extra_terms=terms,expected_misses=distance,
                                        compare=True,joint_slopes='four_columns')
        assert row['field']['status']=='checked'
        rows.append(dict(exponents=support,**row))
    return rows


def bounded_probe_comparison(field):
    """Keep the original eight-trial protocol and test 512 new targets under the same meter."""
    rng = Random(95705)
    support = (6,10,18,34)
    attempts,distances = Counter(),Counter()
    declined = []
    work = dict(previous=0,constructive=0)
    peaks = dict(previous=0,constructive=0)
    for index in range(512):
        matrix = full_matrix(rng,field)
        values = mixed_values(support,matrix,field)
        phase = rng.getrandbits(64)
        _,distance = prev.original_distance(values,phase,2,field)
        old = prev.paired.native(phase,values,2,field,strategy='low_fiber')
        fit = prev.paired.native(phase,values,2,field,strategy='four_columns')
        assert fit['method']=='cubic_row' and fit['attempts']==1 and len(fit['missed_labels'])==distance
        distances[distance] += 1
        if old['status']=='checked':
            assert len(old['missed_labels'])==distance
            attempts[old['attempts']] += 1
        else:
            assert old['status']=='declined'
            declined.append(dict(index=index,mixing=matrix,phase=phase,minimum_misses=distance,
                                 previous=old,fit=fit))
        for route,item in [('previous',old),('constructive',fit)]:
            work[route] += item['work']
            peaks[route] = max(peaks[route],item['peak_words'])
    assert len(declined)==5
    return dict(seed=95705,targets=512,previous_successful_trials=dict(attempts),previous_declines=declined,
                constructive_single_factorizations=512,minimum_miss_histogram=dict(distances),
                work_sums=work,peak_words=peaks)


def dependent_control(field):
    """One exact missing cubic bit, with a target sensitive to the probe orientation."""
    support = (6,10,18,34)
    matrix = [[1,0,0,1],[0,1,0,0],[0,0,1,0],[1,1,1,1]]
    phase = 7310512085878837069
    values = mixed_values(support,matrix,field)
    g,distance = prev.original_distance(values,phase,2,field)
    proof = prev.get_certificate(values,2,g)
    assert proof['cubic_rank']==17 and Fraction(proof['joint_bias_bound'])>=1
    original = prev.paired.native(phase,values,2,field,strategy='four_columns')
    def swap(v):
        return (v & ~4095) | ((v & 63) << 6) | ((v >> 6) & 63)
    rotated = prev.paired.native(phase,[swap(v) for v in values],2,field,strategy='four_columns')
    assert original['status']=='declined' and rotated['method']=='low_fiber_probe'
    slopes = tuple(swap(v) for v in rotated['slope_basis'])
    after = [a^b for a,b in zip(values,prev.paired.codes.binary_sums(slopes))]
    error = phase^rotated['selector']^product_signs(after,field)
    assert distance==error.bit_count()==1 and error==1 << rotated['missed_labels'][0]
    return dict(exponents=support,mixing=matrix,phase=phase,syndrome_rank=g,minimum_misses=distance,
                certificate=proof,original=original,swap_first_pair=rotated,original_slope_basis=slopes,
                rotation_and_original_check_work_upper=64*(6*8+2*32+6*6+36)+6*12)


def signed_parity(field):
    """For the exceptional support the rank-one terms exactly cancel the trivial mass."""
    s = 64
    support = (6,10,18,34)
    values = [sum(r[e] << (6*i) for i,e in enumerate(support)) for r in field[1]]
    phase = product_signs(values,field)^((1 << 64)-2)
    g,distance = prev.original_distance(values,phase,2,field)
    assert (g,distance)==(2,0)
    # All compatible characters have a=y=z=u=0. Gradients vanish, so
    # their signs depend just on the parity bit. The v moment is free.
    counts = (8,8*s**2,8*(s**3-1),8*(s**3-s**2),0)
    contributions = [Fraction((-1)**k*n,8*s**(2*k)) for k,n in enumerate(counts)]
    assert sum(contributions[:2])==0 and sum(contributions)>0
    fit = prev.paired.native(phase,values,2,field,strategy='four_columns')
    assert fit['method']=='cubic_row' and not fit['missed_labels']
    return dict(exponents=support,phase=phase,compatible_ranks=counts,
                normalized_contributions=list(map(str,contributions)),normalized_mass=str(sum(contributions)),
                fit=fit)


def distinguish_catalog_states(field):
    """Check a common additive continuation separating two different rank-catalog states."""
    table,_,_,inverse = field
    mask = (1 << 96)-1
    def unpack(block):
        return [[(block >> (6*(4*i+j))) & 63 for j in range(4)] for i in range(4)]
    def recognized(state,blocks):
        return any(prev.previous.field_rank(unpack((state >> (96*i)) & mask),table,inverse)==4
                   for i in range(blocks))
    def separate(a,b):
        # Choose a changed column by inspecting its first changed field entry.
        difference = a^b
        entry = ((difference & -difference).bit_length()-1)//6
        block,position = divmod(entry,16)
        pivot,j = divmod(position,4)
        delta = unpack((difference >> (96*block)) & mask)
        # T has the chosen difference column and the three complementary unit columns.
        target = sum(delta[i][j] << (6*(4*i+j)) for i in range(4))
        for row,col in zip([i for i in range(4) if i!=pivot],[k for k in range(4) if k!=j]):
            target |= 1 << (6*(4*row+col))
        shift = 96*block
        update = (a & ~(mask << shift)) | ((((b >> shift) & mask)^target) << shift)
        return update,block,j
    rng = Random(95707)
    cases = []
    for blocks in (1,2,4,8,16):
        bits = 96*blocks
        same_before = 0
        for index in range(64):
            a = rng.getrandbits(bits)
            if index%2:
                # A sparse change also exercises the last block and every input column.
                entry = 16*(blocks-1)+(index//2)%16
                b = a^(rng.randrange(1,64) << (6*entry))
            else:
                b = rng.getrandbits(bits)
            assert a!=b
            update,block,j = separate(a,b)
            same_before += recognized(a,blocks)==recognized(b,blocks)
            assert not recognized(a^update,blocks) and recognized(b^update,blocks)
        cases.append(dict(candidate_blocks=blocks,physical_pairs=2*blocks,necessary_and_sufficient_bits=bits,
                          distinguishable_states_power_of_two=bits,tested_prefix_pairs=64,
                          same_membership_before_update=same_before,
                          example=dict(first=hex(a),second=hex(b),continuation=hex(update),
                                       changed_block=block,changed_column=j)))
    return cases


def joined_cases(field):
    """Apply the same two-pair rule after additions at different depths and interface widths."""
    rows = []
    for copies in (2,8,32):
        for support in ((6,10,18,34),(12,18,40,48)):
            rng = Random(95704+copies+support[0])
            # Four supported exponents on the first two pairs. The frozen
            # pairs carry arbitrary intrinsic coefficients and the phase is unrestricted.
            schemas = [support]*4+[EXPONENTS]*(2*copies-4)
            width = 64+6*sum(map(len,schemas))
            leaves = [rng.getrandbits(width) for _ in range(127)]
            def join(lo,hi,balanced):
                if hi-lo==1:
                    return leaves[lo],0,1
                cut = (lo+hi)//2 if balanced else hi-1
                left,ld,lp = join(lo,cut,balanced)
                right,rd,rp = join(cut,hi,balanced)
                return left^right,1+max(ld,rd),max(lp,1+rp,2)
            roots = [join(0,len(leaves),b) for b in (True,False)]
            root = roots[0][0]
            assert roots[1][0]==root
            phase = root & ((1 << 64)-1)
            offset = 64
            data,matrix = [],[]
            for schema in schemas:
                coeff = [(root >> (offset+6*i)) & 63 for i in range(len(schema))]
                offset += 6*len(schema)
                matrix.append(coeff)
                data.append(prev.paired.prev.field_values(schema,coeff,field))
            assert offset==width and prev.previous.field_rank(matrix[:4],field[0],field[3])==4
            values = [sum(d[t] << (6*i) for i,d in enumerate(data)) for t in range(64)]
            _,distance = prev.original_distance(values,phase,copies,field)
            fit = prev.paired.native(phase,values,copies,field,strategy='four_columns')
            assert fit['method'] in ('four_column_fiber','cubic_row') and len(fit['missed_labels'])==distance
            old = prev.paired.native(phase,values,copies,field,strategy='low_fiber')
            assert old['status']=='checked' and len(old['missed_labels'])==distance
            words = (width+63)//64
            # Unit cost per 64-bit limb. Charge decoding packed payloads,
            # building the field tables and packing all complete physical points.
            decode = 64**2*6*8 + sum(len(s)*(18+words+64*12) for s in schemas) + 64*(8+2*copies*(8+words))
            trees = []
            for _,depth,peak in roots:
                join_work = 126*(words+12)+127*6
                # Include field powers, products, traces and inverses, individual
                # coefficient arrays, side tables and two packed point buffers.
                decode_peak = ((127+3)*words + 2*64**2+3*64 + 72*len(schemas)
                               + 2*sum(map(len,schemas)) + 128*(1+(12*copies+63)//64) + 1024)
                trees.append(dict(depth=depth,join_work=join_work,join_peak_words=(127+peak)*words+8*(depth+1),
                                  total_work=join_work+decode+fit['work'],previous_work=join_work+decode+old['work'],
                                  # Include field arithmetic and the supplied inputs even during the native solve.
                                  peak_words_upper=max((127+peak)*words+8*(depth+1),decode_peak+fit['peak_words'])))
            rows.append(dict(pairs=copies,selected_pairs=2,support=support,seed=95704+copies+support[0],
                             updates=127,joins=126,retained_bits=width,root_expansion_work=decode,
                             minimum_misses=distance,trees=trees,fit=fit,previous=old))
    return rows


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run the certificate with assertions enabled.')
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    path = parser.parse_args().destination
    field = prev.prior.field_arithmetic()
    result = census(field)
    result['independent_audit'] = audit_characters(field,result['supports'])
    result['mixed_targets'] = mixed_targets(field)
    result['hard_targets'] = hard_targets(field)
    result['signed_parity'] = signed_parity(field)
    result['dependent_control'] = dependent_control(field)
    result['bounded_probe_comparison'] = bounded_probe_comparison(field)
    result['rank_catalog_states'] = distinguish_catalog_states(field)
    result['joined'] = joined_cases(field)
    result['physical'] = physical_cases(field)
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
