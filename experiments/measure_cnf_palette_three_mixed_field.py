"""Replay the three-pair closure and the two-pair low-slope certificates."""
from argparse import ArgumentParser
from fractions import Fraction
from itertools import combinations, product
import json
from pathlib import Path
from random import Random

from . import cnf_palette_low_field_characters as low
from . import measure_cnf_palette_field_fiber as previous

paired,prior = previous.paired,previous.prior
EXPONENTS = previous.EXPONENTS


def original_distance(values,phase,copies,field):
    """Direct truth-word columns and all attainable syndromes, independent of the slope solver."""
    table,powers,trace,inverse = field
    checks = [powers[z][21] | (powers[z][27] << 6) for z in inverse]
    def syndrome(word):
        value = 0
        for t,check in enumerate(checks):
            if (word >> t)&1:
                value ^= check
        return value
    target = phase ^ (((1 << 64)-1) if phase&1 else 0)
    span = {0}
    for pair in range(copies):
        sides = [[(point >> (12*pair+offset)) & 63 for point in values] for offset in (0,6)]
        for t,(p,q) in enumerate(zip(*sides)):
            target ^= trace[table[inverse[t]][table[p][q]]] << t
        for side in sides:
            for j in range(6):
                quotient = [table[v][powers[t][(1 << j)-1]] for t,v in enumerate(side)]
                for u in range(6):
                    word = sum(trace[table[v][1 << u]] << t for t,v in enumerate(quotient))
                    sy = syndrome(word)
                    if sy not in span:
                        span |= {p^sy for p in span}
    target_sy = syndrome(target)
    distance = 0 if target_sy in span else (1 if any((target_sy^s) in span for s in checks[1:]) else 2)
    return len(span).bit_length()-1,distance


def get_certificate(values,n,g):
    run = paired.meter()
    result = low.certificate(values,tuple(range(0,2*n,2)),prior.six.field_tables(run),run,syndrome_rank=g)
    return {k:str(v) if isinstance(v,Fraction) else v for k,v in result.items()}


def two_pair_census(field):
    rows = []
    table,powers,_,inverse = field
    rng = Random(95622)
    certified = fixed = 0
    for support in combinations(EXPONENTS,4):
        values = [sum(r[e] << (6*i) for i,e in enumerate(support)) for r in powers]
        g,_ = original_distance(values,0,2,field)
        cert = get_certificate(values,2,g)
        joint = Fraction(cert['joint_bias_bound'])<1
        fixed += Fraction(cert['fixed_failure_bound'])<1
        certified += joint
        while True:
            mix = [[rng.randrange(64) for _ in range(4)] for _ in range(4)]
            if previous.field_rank(mix,table,inverse)==4:
                break
        sides = [paired.prev.field_values(support,row,field) for row in mix]
        mixed = [sum(side[t] << (6*i) for i,side in enumerate(sides)) for t in range(64)]
        phase = rng.getrandbits(64)
        mixed_g,expected = original_distance(mixed,phase,2,field)
        assert mixed_g==g and get_certificate(mixed,2,g)['joint_bias_bound']==cert['joint_bias_bound']
        fit = paired.native(phase,mixed,2,field,strategy='low_fiber')
        if joint:
            assert fit['status']=='checked'
        if fit['status']=='checked':
            assert len(fit['missed_labels'])==expected
        rows.append(dict(exponents=support,syndrome_rank=g,cubic_rank=cert['cubic_rank'],
                         fixed_bound=cert['fixed_failure_bound'],joint_bound=cert['joint_bias_bound'],
                         mixing=mix,phase=phase,minimum_misses=expected,fit=fit))
    return dict(supports=rows,certified=certified,uniform_fixed_bound=fixed,unresolved_by_joint_bound=len(rows)-certified)


def rank_census(field):
    table,_,_,inverse = field
    result = []
    for a,y,z in ((2,4,0),(0,3,7),(0,0,0)):
        hist = [0]*5
        for b,c,h in product(range(64),repeat=3):
            m = [[table[a][a],y,z,a],[y,table[b][b],h,b],[z,h,table[c][c],c],[a,b,c,0]]
            for bit in (0,1):
                m[3][3] = bit
                hist[previous.field_rank(m,table,inverse)] += 1
        one = 1 if a else (0 if y or z else 64**2)
        two = 64**2 if a or y or z else 64**3-1
        zero = int(not (a or y or z))
        assert hist==[zero,one,two,64**3-one,64**3-two-zero]
        result.append(dict(first_core=a,first_off_diagonals=(y,z),ranks=hist))
    return result


def three_pair_bounds():
    """Check all allowed binary rank triples in the high-intrinsic-rank proof."""
    maxima = {}
    for k in range(6,21):
        for k0 in range(max(0,k-6),min(14,k)+1):
            for ku in (0,2):
                if not ku<=k0<=12+ku:
                    continue
                t,t0,u = 1 << (20-k),1 << (14-k0),1 << (2-ku)
                one = 8*(t-t0+64**2*u)
                two = 8*(64**2*t+(64**3-1-64**2)*u)
                counts = [one,two,8*64**3*t-one,8*64**3*t-two-8*u]
                if k>=7:
                    group = 'at_least_seven'
                elif ku:
                    group = 'six_with_twenty'
                elif k0<=5:
                    group = 'six_with_diagonal'
                else:
                    group = 'six_second_constraint'
                    counts[0] -= (1 << 16)-(1 << 11)
                bound = sum(Fraction(c,64**(3*j)) for j,c in enumerate(counts,1))
                maxima[group] = max(maxima.get(group,Fraction()),bound)
    assert len(maxima)==4 and max(maxima.values())<Fraction(993,1000)
    return {key:str(value) for key,value in maxima.items()}


def check_moments(field):
    """Compare direct trace characters on low slope columns against the moment formulas."""
    table,powers,trace,inverse = field
    rng = Random(95603)
    sub4 = [v for v in range(64) if powers[v][4]==v]
    sub8 = [v for v in range(64) if powers[v][8]==v]
    observations = 0
    for _ in range(64):
        coeff = {e:rng.randrange(64) for e in EXPONENTS}
        data = paired.prev.field_values(EXPONENTS,[coeff[e] for e in EXPONENTS],field)
        a,b,c = (rng.randrange(64) for _ in range(3))
        if observations%2==0:
            a = 0
        u,v = rng.choice(sub4),rng.choice(sub8)
        moments = {7:table[a][a],15:table[b][b],31:table[c][c],11:table[a][b],
                   19:table[a][c],23:table[b][c],21:u,27:v,63:1}
        # A binary character at t is the sum of its Fourier coefficients at
        # all distinct conjugate positions, including the short orbits.
        expanded = {}
        for e,w in moments.items():
            shift = e%63
            while shift not in expanded:
                expanded[shift] = w
                shift,w = 2*shift%63,table[w][w]
        observed = []
        for j in (1,2):
            total = 0
            for t in range(1,64):
                chi = 0
                for e,w in expanded.items():
                    chi ^= table[w][powers[inverse[t]][e]]
                assert chi in (0,1)
                if chi:
                    total ^= table[data[t]][powers[t][(1 << j)-1]]
            observed.append(total)
        x,y,z = table[a][a],table[a][b],table[a][c]
        first = ((6,x),(34,powers[x][32]),(48,powers[x][16]),(10,y),(24,powers[y][8]),
                 (36,powers[y][32]),(12,powers[z][4]),(18,z),(40,powers[z][32]),(20,u))
        def weighted(pairs):
            value = 0
            for e,w in pairs:
                value ^= table[coeff[e]][w]
            return value
        assert observed[0]==weighted(first)
        if not a:
            s,h = table[b][b],table[b][c]
            second = ((12,s),(36,powers[s][32]),(48,powers[s][16]),(20,h),(40,powers[h][32]),(18,u),(24,v))
            assert observed[1]==weighted(second)
        observations += 1
    return observations


def fixtures(field):
    _,powers,trace,_ = field
    phase = sum(trace[r[21]] << t for t,r in enumerate(powers))
    rows = []
    rng = Random(95604)
    for n,supports in [(3,[(6,)]*6),(3,[(12,)]*6),(3,[(10,)]*6),(3,[(20,)]*6),
                       (3,[(6,),(10,),(12,),(18,),(20,),(24,)]),
                       (3,[EXPONENTS]*6),(2,[EXPONENTS]*4),
                       (2,[(e,) for e in (6,10,12,18)]),(2,[(10,)]*4)]:
        dense = len(supports[0])>1
        data = [paired.prev.field_values(s,[rng.randrange(1,64) if dense else 1 for _ in s],field)
                for s in supports]
        values = [sum(row[t] << (6*i) for i,row in enumerate(data)) for t in range(64)]
        target = rng.getrandbits(64) if dense or supports==[(20,)]*6 else phase
        g,expected = original_distance(values,target,n,field)
        proof = get_certificate(values,n,g)
        fit = paired.native(target,values,n,field,strategy='low_fiber')
        if n==3 or Fraction(proof['joint_bias_bound'])<1:
            assert fit['status']=='checked'
        if fit['status']=='checked':
            assert len(fit['missed_labels'])==expected
        old = paired.native(target,values,n,field,strategy='algebraic')
        if old['status']=='checked':
            assert len(old['missed_labels'])==expected
        rows.append(dict(pairs=n,supports=supports,phase=target,syndrome_rank=g,minimum_misses=expected,
                         certificate=proof,fit=fit,separate_pair_encoder=old))
    return rows


def physical_cases(field):
    _,powers,trace,_ = field
    phase = sum(trace[r[21]] << t for t,r in enumerate(powers))
    rows = []
    for n,exps,mode in ((3,(6,10,12,18,20,24),'linear'),(3,(12,)*6,'permutation'),
                        (2,(6,10,12,18),'linear'),(3,(10,)*6,'linear'),(5,EXPONENTS,'permutation')):
        values = [sum(r[e] << (6*s) for s,e in enumerate(exps)) for r in powers]
        _,expected = original_distance(values,phase,n,field)
        terms = set()
        for s,e in enumerate(exps):
            terms.symmetric_difference_update(prior.prior.refinement_terms(n,e,1,s))
        row = prior.prior.physical(n,21,mode,95605,expected_misses=expected,extra_terms=terms,
                                   compare=n<=3,joint_slopes='low_fiber')
        assert row['field']['status']=='checked'
        rows.append(row)
    return rows


def joined_cases(field):
    _,powers,trace,_ = field
    rows = []
    for n in (3,8,32):
        rng = Random(95606+n)
        width = 120*n+1  # Ten field coefficients on each of 2n sides and one phase bit.
        leaves = [rng.getrandbits(width) for _ in range(127)]
        def join(start,end,balanced):
            if end-start==1:
                return leaves[start],0,1
            cut = (start+end)//2 if balanced else end-1
            a,da,pa = join(start,cut,balanced)
            b,db,pb = join(cut,end,balanced)
            return a^b,1+max(da,db),max(pa,1+pb,2)
        roots = [join(0,len(leaves),b) for b in (True,False)]
        root = roots[0][0]
        assert root==roots[1][0]
        data = [paired.prev.field_values(EXPONENTS,[(root >> (6*(10*s+i))) & 63 for i in range(10)],field)
                for s in range(2*n)]
        values = [sum(row[t] << (6*s) for s,row in enumerate(data)) for t in range(64)]
        phase = sum(trace[r[21]] << t for t,r in enumerate(powers)) if root >> (width-1) else 0
        _,distance = original_distance(values,phase,n,field)
        fit = paired.native(phase,values,n,field,strategy='low_fiber')
        assert fit['method']=='low_fiber' and len(fit['missed_labels'])==distance
        words = (width+63)//64
        # Count 127 stored inputs separately. Charge each range-evaluation
        # frame eight words, and charge full field-table and root expansion
        # even though the independent arithmetic is reused across test cases.
        decode_work = 64**2*6*8 + 2*n*(10*18+64*10*12) + 64*(8+2*n*(8+words))
        rows.append(dict(pairs=n,retained_bits=width,leaves=127,joins=126,join_word_xors=126*words,
                         supplied_leaf_words=len(leaves)*words,root_expansion_work=decode_work,
                         trees=[dict(depth=d,peak_live_payload_words=p*words,frame_words=8*(d+1),
                                     join_peak_words=(len(leaves)+p)*words+8*(d+1),
                                     total_work=decode_work+126*(words+12)+127*6+fit['work']) for _,d,p in roots],
                         fit=fit,minimum_misses=distance))
    return rows


def measure():
    if not __debug__:
        raise RuntimeError('Run the certificate with assertions enabled.')
    field = prior.field_arithmetic()
    return dict(rank_census=rank_census(field),three_pair_bounds=three_pair_bounds(),physical_moments=check_moments(field),
                two_pair_census=two_pair_census(field),native=fixtures(field),
                physical=physical_cases(field),shared=joined_cases(field))


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    path = parser.parse_args().destination
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(measure(),indent=2,sort_keys=True)+'\n')
