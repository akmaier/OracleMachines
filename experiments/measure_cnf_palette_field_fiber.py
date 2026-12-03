"""Verify clean-character ranks, conditional slope lifts and four-exponent field profiles."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations, product
import json
from pathlib import Path
from random import Random

from . import measure_cnf_palette_paired_field as paired
from . import cnf_palette_field_fiber as fiber

prior, meter = paired.prior, paired.meter
EXPONENTS = paired.EXPONENTS


def four_term_lines():
    """Enumerate profiles whose four columns lie on two projective field lines."""
    table,powers,trace,inverse = prior.field_arithmetic()
    selectors = [prior.six.truth((m,)) for m in range(1,64) if m.bit_count()<=2]
    low = paired.prev.basis(selectors)
    coordinates = [prior.six.truth((1 << j,)) for j in range(6)]
    def columns(values):
        quotient = [table[v][z] for v,z in zip(values,inverse)]
        words = [sum(trace[table[q][1 << i]] << t for t,q in enumerate(quotient)) for i in range(6)]
        return tuple(paired.prev.reduction(word & axis,low)[0] for axis in coordinates for word in words)
    data = {e:[columns([table[a][r[e]] for r in powers]) for a in range(64)] for e in EXPONENTS}
    template = {}
    for kind,values in [('top',[r[32] for r in powers])]+[
            (w,[r[4]^table[w][r[8]]^r[16] for r in powers]) for w in (2,4)]:
        template[kind] = [columns([table[a][v] for v in values]) for a in range(64)]

    log = {powers[2][i]:i for i in range(63)}
    spectrum = Counter()
    witnesses = []
    orbits = 0
    profiles = 0
    tests = 0
    open_weight = 0
    for support in combinations(EXPONENTS,4):
        for mask in range(1,15,2):
            groups = [[e for i,e in enumerate(support) if bool(mask & (1 << i))==flag] for flag in (True,False)]
            extras = [(side,e,e-group[0]) for side,group in enumerate(groups) for e in group[1:]]
            shifts = [(h*extras[0][2],h*extras[1][2]) for h in range(63)]
            seen = set()
            for a,b in product(range(63),repeat=2):
                if (a,b) in seen:
                    continue
                members = {(((a << j)+x)%63,((b << j)+y)%63) for j in range(6) for x,y in shifts}
                assert min(members)==(a,b)
                seen.update(members)
                orbits += 1
                profiles += len(members)
                parts = [list(data[g[0]][1]) for g in groups]
                coefficients = {g[0]:(i,1) for i,g in enumerate(groups)}
                for (i,e,_),v in zip(extras,(powers[2][a],powers[2][b])):
                    parts[i] = paired.xor_columns(parts[i],data[e][v])
                    coefficients[e] = i,v
                def vector(e):
                    if e not in coefficients:
                        return (0,0)
                    i,v = coefficients[e]
                    return (0,v) if i else (v,0)
                av = vector(6)+vector(18)
                bv = vector(12)+vector(24)
                if 20 in support:
                    distance_rank = 5
                elif not any(av):
                    distance_rank = 3 if any(bv) else 0
                elif not any(bv):
                    distance_rank = 2
                else:
                    k = next(i for i,v in enumerate(av) if v)
                    ratio = table[bv[k]][inverse[av[k]]]
                    dependent = ratio and log[ratio]%3==0 and all(table[ratio][x]==y for x,y in zip(av,bv))
                    distance_rank = 4 if dependent else 5
                upper = 37+distance_rank
                attempts = 0
                repaired = False
                for e,f in combinations(support,2):
                    i,c = coefficients[e]
                    k,d = coefficients[f]
                    if i==k:
                        continue
                    for weight in (2,4):
                        for kind1,kind2 in (('top',weight),(weight,'top')):
                            attempts += 1
                            left = paired.xor_columns(parts[i],template[kind1][c])
                            right = paired.xor_columns(parts[k],template[kind2][d])
                            if paired.rank(left+right)==upper:
                                break
                        else:
                            continue
                        break
                    else:
                        continue
                    break
                else:
                    # Re-evaluate the four deficient representative charts,
                    # construct their exact annihilators and test one label rotation.
                    field = table,powers,trace,inverse
                    record = repair_chart(groups,(a,b),upper+21,field)
                    record['original_chart_replays'] = replay_orbit(groups,(a,b),members,field,
                                                                  record['cubic_targets_excluded']['witness'])
                    witnesses.append(dict(groups=groups,ratios=(a,b),orbit=len(members),**record))
                    open_weight += len(members)
                    repaired = True
                tests += attempts
                spectrum['requires_rotation' if repaired else str(attempts)] += len(members)
            assert len(seen)==63**2
    assert profiles==210*7*63**2
    return dict(raw_profiles=profiles,representatives=orbits,representative_native_rank_tests=tests,
                first_full_rank_on_representative_by_orbit_size=dict(spectrum),
                profiles_in_orbits_with_deficient_representative=open_weight,rotation_certificates=witnesses)



def replay_orbit(groups,canonical,members,field,witness):
    """Transport a missing cubic back to each original scalar profile and verify the returned slopes."""
    table,powers,_,inverse = field
    extras = [(s,e) for s,g in enumerate(groups) for e in g[1:]]
    gaps = [e-groups[s][0] for s,e in extras]
    histogram = Counter()
    for ratios in sorted(members):
        j,h = next((j,h) for j in range(6) for h in range(63)
                   if tuple(((v << j)+h*d)%63 for v,d in zip(ratios,gaps))==canonical)
        values = [r[groups[0][0]] | (r[groups[1][0]] << 12) for r in powers]
        for (s,e),v in zip(extras,ratios):
            c = powers[2][v]
            values = [x^(table[c][r[e]] << (12*s)) for x,r in zip(values,powers)]
        scale = inverse[powers[2][h]]
        phase = sum(((witness >> table[scale][r[1 << j]]) & 1) << t for t,r in enumerate(powers))
        fit = paired.native(phase,values,2,field)
        assert fit['status']=='checked' and not fit['missed_labels']
        histogram[fit['attempts']] += 1
    return dict(checked=len(members),attempt_histogram=dict(histogram))


def excluded_targets(spaces,universe):
    """Count the complement of a union of binary subspaces via their joint check signatures."""
    checks = sorted(set(w for group in spaces for w in group))
    masks = [sum(1 << checks.index(w) for w in group) for group in spaces]
    signatures = [sum(((c&word).bit_count()%2) << j for j,c in enumerate(checks)) for word in universe]
    basis = paired.prev.basis(signatures)
    points = [(0,0)]
    for _,row,choice in basis:
        points.extend([(v^row,b^choice) for v,b in points])
    outside = [choice for v,choice in points if all(v&group for group in masks)]
    witness = 0
    if outside:
        for i,word in enumerate(universe):
            if (outside[0] >> i)&1:
                witness ^= word
    return dict(count=len(outside) << (len(universe)-len(basis)),witness=witness)


def repair_chart(groups,ratios,upper,field):
    table,powers,trace,inverse = field
    support = sorted(groups[0]+groups[1])
    extras = [(s,e) for s,g in enumerate(groups) for e in g[1:]]
    coefficients = {g[0]:(i,1) for i,g in enumerate(groups)}
    for (i,e),v in zip(extras,ratios):
        coefficients[e] = i,powers[2][v]
    low = [prior.six.truth((m,)) for m in range(1,64) if m.bit_count()<=2]
    bits = [prior.six.truth((1 << j,)) for j in range(6)]
    spaces = []
    ranks = []
    for h in (0,1):
        scaled = {e:(i,table[c][powers[2][(h*(e-groups[i][0]))%63]]) for e,(i,c) in coefficients.items()}
        data = [[0]*64 for _ in groups]
        for e,(i,c) in scaled.items():
            data[i] = [v^table[c][r[e]] for v,r in zip(data[i],powers)]
        for e,f in combinations(support,2):
            i,c = scaled[e]
            k,d = scaled[f]
            if i==k:
                continue
            for w in (2,4):
                maps = ([r[32] for r in powers],[r[4]^table[w][r[8]]^r[16] for r in powers])
                for one,two in (maps,maps[::-1]):
                    words = list(low)
                    for side,scale,values in ((i,c,one),(k,d,two)):
                        q = [table[v^table[scale][a]][inv] for v,a,inv in zip(data[side],values,inverse)]
                        for u in range(6):
                            word = sum(trace[table[x][1 << u]] << t for t,x in enumerate(q))
                            words.extend(word&b for b in bits)
                    basis = paired.prev.basis(words)
                    if h:
                        assert len(basis)==upper  # first application in the rotated chart
                        all_words = excluded_targets(spaces,[1 << t for t in range(1,64)])
                        cubics = excluded_targets(spaces,[prior.six.truth((m,)) for m in range(1,64)
                                                          if m.bit_count()<=3])
                        physical_values = [[0]*64 for _ in groups]
                        for power,(side,v) in coefficients.items():
                            physical_values[side] = [a^table[v][r[power]] for a,r in zip(physical_values[side],powers)]
                        native = [x|(y << 12) for x,y in zip(*physical_values)]
                        for target in (all_words,cubics):
                            if target['count']:
                                fit = paired.native(target['witness'],native,2,field)
                                assert fit['status']=='checked' and not fit['missed_labels']
                                target['lift'] = fit
                        return dict(prior_ranks=ranks,annihilators=spaces,rotated_rank=upper,
                                    all_targets_excluded=all_words,cubic_targets_excluded=cubics)
                    ranks.append(len(basis))
                    assert len(basis)<upper
                    residual = [paired.prev.reduction(1 << t,basis)[0] for t in range(1,64)]
                    unfilled = sorted({v.bit_length()-1 for v in residual if v})
                    # Every missing pivot appears as its own unreduced coordinate.
                    checks = [sum(((v >> j)&1) << t for t,v in enumerate(residual,1)) for j in unfilled]
                    assert len(checks)==63-len(basis) and all((c&w).bit_count()%2==0 for c in checks for w in words)
                    spaces.append(checks)
    raise AssertionError('no independent field columns')



def field_rank(matrix,table,inverse):
    rows = {}
    for original in matrix:
        row = list(original)
        for pivot,old in sorted(rows.items()):
            v = row[pivot]
            if v:
                row = [a^table[v][b] for a,b in zip(row,old)]
        if any(row):
            pivot = next(i for i,v in enumerate(row) if v)
            scale = inverse[row[pivot]]
            rows[pivot] = [table[scale][v] for v in row]
    return len(rows)


def character_certificate():
    table,powers,trace,inverse = prior.field_arithmetic()
    def matrix(w,h,bit):
        a,b,c = w
        x,y,z = h
        return [[table[a][a],x,y,a],[x,table[b][b],z,b],[y,z,table[c][c],c],[a,b,c,bit]]
    small = []
    for q in (2,4,8):
        sub = [v for v in range(64) if powers[v][q]==v]
        assert len(sub)==q
        ranks = [0]*5
        for a,b,c,x,y,z in product(sub,repeat=6):
            for bit in (0,1):
                ranks[field_rank(matrix((a,b,c),(x,y,z),bit),table,inverse)] += 1
        assert tuple(ranks)==fiber.polar_character_counts(q)
        small.append(dict(order=q,ranks=ranks))
    # Derive the binary bilinear form independently from 36 x 36 physical
    # slope products on K*. The first two powers contribute only quadratics.
    params = [((0,0,0),(0,0,0),0),((0,0,0),(0,0,0),1),((0,0,0),(1,0,0),0),
              ((1,0,0),(0,1,1),1),((1,0,0),(0,0,1),0)]
    rng = Random(95561)
    params += [(tuple(rng.randrange(64) for _ in range(3)),tuple(rng.randrange(64) for _ in range(3)),
                rng.randrange(2)) for _ in range(12)]
    # These 37 binary basis characters also certify the complete matrix identity
    # by linearity in w, h and the top bit.
    basis = []
    for k in range(6):
        for u in range(6):
            coeffs = tuple((1 << u) if j==k else 0 for j in range(6))
            basis.append((coeffs[:3],coeffs[3:],0))
    basis.append(((0,0,0),(0,0,0),1))
    signs = {}
    for i,j in product(range(6),repeat=2):
        e = (1 << i)+(1 << j)-1
        signs[i,j] = [sum(trace[table[powers[2][u]][r[e]]] << t for t,r in enumerate(powers)) for u in range(11)]
    reference = []
    for case,(w,h,bit) in enumerate(params+basis):
        coeffs = dict(zip((7,15,31),[table[v][v] for v in w]))
        coeffs.update(zip((11,19,23),h))
        mask = 0
        for t in range(1,64):
            value = bit
            for e,c in coeffs.items():
                value ^= trace[table[c][powers[inverse[t]][e]]]
            mask |= value << t
        binary = [sum(((mask & signs[i,j][u+v]).bit_count()%2) << (6*j+v) for j,v in product(range(6),repeat=2))
                  for i,u in product(range(6),repeat=2)]
        field_matrix = matrix(w,h,bit)
        predicted = [sum(trace[table[field_matrix[i-2][j-2]][powers[2][u+v]]] << (6*j+v)
                         for j in range(2,6) for v in range(6)) if i>=2 else 0
                     for i,u in product(range(6),repeat=2)]
        assert predicted==binary
        rk = field_rank(field_matrix,table,inverse)
        assert paired.rank(binary)==6*rk
        assert all(not row for row in binary[:12]) and all(row & 4095==0 for row in binary)
        if case<len(params):
            reference.append(dict(w=w,h=h,parity=bit,field_rank=rk,binary_rank=6*rk))
    bad = fiber.failure_bound(4)
    return dict(subfield_census=small,physical_character_checks=reference,physical_basis_characters=len(basis),
                ranks_at_64=fiber.polar_character_counts(64),
                conditional_failure_bound=str(bad),independent_expected_attempts_at_most=str(1/(1-bad)))


def native_cases():
    field = prior.field_arithmetic()
    table,powers,trace,inverse = field
    phase = sum(trace[row[21]] << t for t,row in enumerate(powers))
    rows = []
    def add(name,n,values,target,expected):
        result = paired.native(target,values,n,field,strategy='fiber')
        default = paired.native(target,values,n,field)
        assert result['status']==default['status']=='checked'
        assert len(result['missed_labels'])==len(default['missed_labels'])==expected
        rows.append(dict(name=name,pairs=n,fit=result,default=default))
    for e,expected in ((6,0),(10,2),(12,1)):
        values = [row[e]*sum(1 << (6*s) for s in range(8)) for row in powers]
        add('both_sides_power_'+str(e),4,values,phase,expected)
    target = sum(trace[table[2][row[27]]] << t for t,row in enumerate(powers))
    add('core_plane_zero_excludes_target',3,[r[20] for r in powers],target,0)
    assert rows[-1]['fit']['attempts']==2
    for n in (3,4,8):
        # Every n-column minor is nonsingular, including the eight-direction
        # configuration with two dependencies and no missing exponent.
        matrix = [[powers[x][i] for x in range(1,11)] for i in range(n)]
        data = [paired.prev.field_values(EXPONENTS,row,field) for row in matrix]
        values = [sum(row[t] << (12*i+6*(i%2)) for i,row in enumerate(data)) for t in range(64)]
        add('one_sided_vandermonde',n,values,phase,0)
    return rows


def physical_cases():
    rows = []
    for copies,slots,exponents,mode,compare in [
            (3,(0,2,4),(12,24,34),'linear',True),
            (4,tuple(range(8)),(6,10,12,18,20,24,34,36),'named',True),
            (4,tuple(range(8)),(6,10,12,18,20,24,34,36),'linear',True),
            (5,tuple(range(10)),EXPONENTS,'permutation',False)]:
        terms = set()
        for e,slot in zip(exponents,slots):
            terms.symmetric_difference_update(prior.prior.refinement_terms(copies,e,1,slot))
        # Recover the mixed baseline (which includes P_i Q_i/t) in the source verifier.
        field = prior.field_arithmetic()
        _,powers,trace,_ = field
        vals = [sum(r[e] << (6*slot) for e,slot in zip(exponents,slots)) for r in powers]
        phase = sum(trace[r[21]] << t for t,r in enumerate(powers))
        native = paired.native(phase,vals,copies,field,strategy='fiber')
        expected = len(native['missed_labels'])
        for strategy in ('fiber',True):
            row = prior.prior.physical(copies,21,mode,95562,expected_misses=expected,extra_terms=terms,
                                       compare=compare and strategy=='fiber',joint_slopes=strategy)
            assert row['field']['status']=='checked'
            rows.append(dict(strategy=strategy,**row))
    return rows


def measure():
    if not __debug__:
        raise RuntimeError('Run the finite certificate with Python assertions enabled.')
    return dict(four_term_lines=four_term_lines(),characters=character_certificate(),native=native_cases(),
                physical=physical_cases(),shared_trees=prior.shared_data(0,joint_slopes='fiber',
                    marked=(3,4,8,16,32),proportional=True))


if __name__=='__main__':
    args = ArgumentParser(description=__doc__)
    args.add_argument('destination',type=Path)
    path = args.parse_args().destination
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(measure(),sort_keys=True,indent=2)+'\n')
