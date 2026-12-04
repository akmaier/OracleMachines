"""Replay a prescribed high trace on cubic rows with a zero exponent-18 column."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations, product
import json
from pathlib import Path
from random import Random

from . import cnf_palette_trace_seed as seed
from . import measure_cnf_palette_rotated_row as prior

previous,paired,SUPPORT = prior.previous,prior.paired,prior.SUPPORT
cubic = prior.prior
design = cubic.prior
six = previous.prior.six


def compare(phase,values,copies,field):
    row,counts = prior.verified_comparison(phase,values,copies,field,'trace_seed','rotated_row')
    assert counts['generate_trace_seed_isometry']==2400
    return dict(**row,generated_isometries=1,spare_power16=bool(counts['add_spare_power_sixteen']),
                binary_polar_tests=counts['test_cubic_binary_polar']//160)


def fixture(h,i,rng,field):
    matrix = design.full_matrix(rng,field)
    table = field[0]
    lam,alpha,beta = 1+i%63,rng.randrange(64),rng.randrange(64)
    for row in matrix:
        row[2] = 0
        if h==6:
            row[0] = table[alpha if i%2 else 0][row[1]]
            row[3] = table[beta][row[1]]
        elif h==1:
            row[3] = table[lam][row[0]]^table[beta][row[1]]
        elif i%4==1:
            row[0] = 0
        elif i%4==2:
            row[0] = table[alpha][row[1]]
        elif i%4==3:
            row[3] = table[beta][row[1]]
    return matrix


def panel(field,translated):
    rng = Random(96001 if translated else 96002)
    cases = 64 if translated else 512
    stats,declines,examples = {},[],[]
    for h in (0,1,6):
        totals = Counter()
        for i in range(cases):
            matrix = fixture(h,i,rng,field)
            values = design.mixed_values(SUPPORT,matrix,field)
            changes = None
            if translated:
                values,changes = cubic.translated(values,rng,field)
            assert previous.get_certificate(values,2,2)['cubic_rank']==12-h
            row = compare(rng.getrandbits(64),values,2,field)
            totals['checked'] += 1
            totals['work'] += row['work']
            totals['previous_work'] += row['previous']['work']
            totals['previous_checked'] += row['previous']['status']=='checked'
            totals['peak_words'] = max(totals['peak_words'],row['peak_words'])
            totals['previous_peak_words'] = max(totals['previous_peak_words'],row['previous']['peak_words'])
            if translated or i==0:
                examples.append(dict(h=h,index=i,matrix=matrix,linear_and_section=changes,**row))
            if row['previous']['status']!='checked':
                declines.append(dict(h=h,index=i,matrix=matrix,linear_and_section=changes,**row))
        stats[h] = totals
    return dict(seed=96001 if translated else 96002,by_h=stats,examples=examples,previous_declines=declines)


def syndrome_sweep(field):
    rng = Random(96003)
    checks,labels = [],[]
    powers,inverse = field[1],field[3]
    for t in range(1,64):
        v = powers[inverse[t]][21] | (powers[inverse[t]][27] << 6)
        if previous.low.binary_rank(checks+[v])>len(checks):
            checks.append(v)
            labels.append(1 << t)
    assert len(labels)==5
    output = []
    for h,i in ((0,0),(0,1),(1,23),(6,2),(6,3)):
        matrix = fixture(h,i,rng,field)
        values,changes = cubic.translated(design.mixed_values(SUPPORT,matrix,field),rng,field)
        fixed = design.product_signs(values,field)^cubic.trace_word(23,43,field)
        trials = [compare(fixed^e,values,2,field) for e in paired.codes.binary_sums(labels)]
        histogram = Counter(row['minimum_misses'] for row in trials)
        expected = {0:4,1:28} if any(r[0] for r in matrix) else {0:1,1:21,2:10}
        assert histogram==expected
        output.append(dict(h=h,matrix=matrix,linear_and_section=changes,basis_labels=labels,
                           minimum_miss_histogram=histogram,tests=trials))
    return output


def partition(field):
    q = 64
    projected = prior.partition(field)['projection_counts']
    counts = {h:n*(q**4-1)*q**2 for h,n in projected.items()}
    new = (q**4-1)*q**8
    previous_gate = (q**4-1)*q**12
    assert sum(counts.values())==new and previous_gate+new+q**8==q**16
    return dict(new_profiles_by_h=counts,new_gate=new,either_middle_column=previous_gate+new,
                both_middle_columns_zero=q**8,projected_pair_orbits=67)


def controls(field):
    old = prior.boundaries(field)['zero_d18']
    data = design.mixed_values(SUPPORT,old['matrix'],field)
    saved = compare(old['phase'],data,2,field)
    assert saved['spare_power16'] and not saved['missed_labels']

    # q(B16)=0 and <A,B16>=1. If the canonical free entry is fixed at 1,
    # B16 = X and orbit 19 has image b^16 + b, which excludes 1.
    matrix = [[1,0,0,0],[0,1,0,0],[0,1,0,0],[0,0,0,1]]
    data = design.mixed_values(SUPPORT,matrix,field)
    target = design.product_signs(data,field)^cubic.trace_word(21,1,field)^cubic.trace_word(19,1,field)
    fixed = 64+4096
    points = [v^seed.pack_matrix((0,row[16],0,row[16])) for v,row in zip(data,field[1])]
    origin = design.product_signs(points,field)
    assert cubic.coefficient(origin^target,19,field)==1
    def changes(exponent):
        image = []
        for axis in range(4):
            for j in range(6):
                moved = [v^(field[0][1 << j][p[exponent]] << (6*axis)) for v,p in zip(points,field[1])]
                image.append(cubic.coefficient(origin^design.product_signs(moved,field),19,field))
        return set(paired.codes.binary_sums(independent(image)))
    expected = {b^p[16] for b,p in enumerate(field[1])}
    assert changes(2)=={0} and changes(4)==expected and len(expected)==16 and 1 not in expected
    # Products between corrections have exponent 3, 5 or 7, all disjoint from orbit 19.
    assert all(not cubic.coefficient(cubic.trace_word(e,1 << j,field),19,field)
               for e in (3,5,7) for j in range(6))
    adaptive = compare(target,data,2,field)
    assert not adaptive['missed_labels']

    # With both middle columns zero the simple power-16 seed e0 supplies the
    # right short trace but ties C11 to C19 squared. Moving it to e0+e2 frees both.
    edge = [[0,0,0,1],[1,0,0,0],[0,0,0,0],[0,0,0,0]]
    data = design.mixed_values(SUPPORT,edge,field)
    phase = design.product_signs(data,field)^cubic.trace_word(21,1,field)^cubic.trace_word(11,1,field)
    delta = [p[16]^p[16] << 12^p[4] << 6^p[4] << 18 for p in field[1]]
    assert design.product_signs([v^w for v,w in zip(data,delta)],field)==phase
    fixed_points = [v^p[16] for v,p in zip(data,field[1])]
    base = design.product_signs(fixed_points,field)
    residual = base^phase
    assert (cubic.coefficient(residual,11,field),cubic.coefficient(residual,19,field))==(1,0)
    for e in (2,4):
        for axis in range(4):
            for j in range(6):
                moved = [v^(field[0][1 << j][p[e]] << (6*axis)) for v,p in zip(fixed_points,field[1])]
                diff = base^design.product_signs(moved,field)
                c11,c19 = (cubic.coefficient(diff,k,field) for k in (11,19))
                assert c11==field[0][c19][c19]
    fallback = paired.native(phase,data,2,field,strategy='trace_seed')
    assert fallback.get('method')!='trace_seed'
    return dict(saved_power16=dict(matrix=old['matrix'],**saved),
                fixed_parameter=dict(matrix=matrix,fixed_power16=fixed,attainable_orbit19=sorted(expected),fit=adaptive),
                both_middle_zero=dict(matrix=edge,phase=phase,excluded_residual=(1,0),slope_basis=[delta[1 << j]
                                      for j in range(6)],selector=0,fallback=fallback))


def independent(cols):
    result = []
    for c in cols:
        if previous.low.binary_rank(result+[c])>len(result):
            result.append(c)
    return result


def polynomial_field(width,modulus):
    """Polynomial-basis arithmetic with independent modulus verification and no log table."""
    size = 1 << width
    def mul(a,b):
        value = 0
        while b:
            if b & 1:
                value ^= a
            b >>= 1
            a <<= 1
            if a & size:
                a ^= modulus
        return value
    def power(x,n):
        value = 1
        while n:
            if n & 1:
                value = mul(value,x)
            x = mul(x,x)
            n >>= 1
        return value
    def remainder(a,b):
        while a.bit_length()>=b.bit_length():
            a ^= b << (a.bit_length()-b.bit_length())
        return a
    assert modulus.bit_length()==width+1
    x = 2
    for degree in range(1,width+1):
        x = mul(x,x)
        if degree<=width//2:
            a,b = modulus,x^2
            while b:
                a,b = b,remainder(a,b)
            assert a==1
    assert x==2
    return mul,power


def width_trials():
    moduli = {4:0x13,6:0x43,8:0x11b,10:0x409,16:0x1100b}
    output = []
    rng = Random(96005)
    for width,modulus in moduli.items():
        size = 1 << width
        mul,power = polynomial_field(width,modulus)
        roots = [r for r in range(size) if power(r,4)==r]
        assert len(roots)==4
        def determinant(a):
            return mul(a[0],a[3])^mul(a[1],a[2])
        def polar(a,b):
            return determinant(tuple(x^y for x,y in zip(a,b)))^determinant(a)^determinant(b)
        def nonzero():
            while True:
                a = tuple(rng.randrange(size) for _ in range(4))
                if any(a):
                    return a
        costs = []
        examples = []
        for i in range(96):
            original = nonzero()
            if i%2==0:
                x,y = original[:2]
                z = rng.randrange(size)
                original = (x or 1,y,mul(z,x or 1),mul(z,y))
            anchor = nonzero() if i%3 else tuple(int(j==i%4) for j in range(4))
            avoid = anchor if i%4==0 else nonzero()
            for target in roots:
                counts = Counter()
                def counted(a,b):
                    counts['multiply'] += 1
                    return mul(a,b)
                def inv(a):
                    assert a
                    counts['inverse'] += 1
                    return power(a,size-2)
                value = seed.trace_lift(target,width,counted,inv)
                transform = seed.prescribe(original,anchor,avoid,value,counted,inv)
                out = seed.apply(original,transform,counted)
                assert determinant(transform[0])==determinant(transform[1])==1
                assert determinant(out)==determinant(original) and polar(anchor,out)==value and value
                rel = 0
                for j in range(width//2):
                    rel ^= power(value,4**j)
                assert rel==target
                assert any(mul(out[j],avoid[k])!=mul(out[k],avoid[j]) for j,k in combinations(range(4),2))
                # Include square-and-multiply inversion work using the exact exponent cost.
                costs.append(counts['multiply']+counts['inverse']*(width+(size-2).bit_count()))
                if i==0:
                    examples.append(dict(input=original,anchor=anchor,avoid=avoid,trace=target,lifted=value,
                                         left=transform[0],right=transform[1],output=out))
        output.append(dict(width=width,modulus=modulus,tests=len(costs),max_field_multiplications=max(costs),
                           fixed_catalog_lower_bound=6*width+1,examples=examples))
    return output


def norm_catalog(width,n,roots,mul):
    """A minimum trace-covering list on a prescribed nonzero-vector determinant orbit."""
    base = (1,0,0,n)
    other = (1,1,0,n)
    directions = ((0,1,0,0),(0,0,1,0),(1,1,n,n),(0,0,1,1))
    basis = [tuple(mul(v,1 << j) for v in d) for d in directions for j in range(width//2)]
    branches = [(base,None,None)]
    for i,d in enumerate(basis):
        origin = base if i<3*(width//2) else other
        for a in roots:
            if a:
                branches.append((tuple(v^mul(a,b) for v,b in zip(origin,d)),i,a))
    assert len({point for point,_,_ in branches})==6*width+1
    assert all(any(v) and mul(v[0],v[3])^mul(v[1],v[2])==n for v,_,_ in branches)
    return basis,branches


def catalog_witnesses(width,modulus,n):
    """Separate every catalog point from all the others by a physical trace query."""
    mul,power = polynomial_field(width,modulus)
    size = 1 << width
    roots = [r for r in range(size) if mul(mul(r,r),mul(r,r))==r]
    basis,branches = norm_catalog(width,n,roots,mul)
    def pairing(a,b):
        return seed.relative_trace(mul(a[0],b[3])^mul(a[1],b[2])^mul(a[2],b[1])^mul(a[3],b[0]),width,mul)
    def vector(v):
        return tuple((v >> (width*i)) & (size-1) for i in range(4))
    meter = paired.meter()
    cols = [sum(pairing(vector(1 << i),b) << (width*j) for j,b in enumerate(basis)) for i in range(4*width)]
    rows = cubic.cubic.column_basis(cols,meter)
    assert len(rows)==4*width
    records = []
    for index,(point,k,a) in enumerate(branches):
        # Prescribe the F4-values on the tangent basis. The last batch of
        # affine lines starts at the first positive point on the first line.
        if k is None:
            u = [int(j<3*width//2) for j in range(len(basis))]
        else:
            u = [int(j==k or (k==0 and a==1 and j>=3*width//2)) for j in range(len(basis))]
        rem,preimage = six.reduce_word(sum(v << (width*j) for j,v in enumerate(u)),rows,meter)
        assert not rem
        anchor = vector(preimage)
        wanted = pairing(anchor,point)
        successes = [j for j,(v,_,_) in enumerate(branches) if pairing(anchor,v)==wanted]
        assert successes==[index]
        records.append(dict(index=index,anchor=anchor,trace=wanted))
    return dict(width=width,norm=n,size=len(branches),verified_necessary_points=len(records),
                witnesses=records if width==6 else [records[0],records[-1]])


def catalog_physical(field,records):
    """Interpolate orbit 21 on all 37 clean high seeds for each of the 37 input queries."""
    table,_,_,inv = field
    mul = lambda a,b:table[a][b]
    roots = [r for r in range(64) if field[1][r][4]==r]
    _,branches = norm_catalog(6,0,roots,mul)
    meter = paired.meter()
    high = cubic.trace_word(23,1,field)
    fit = cubic.cubic.products.minimum_products(high,6,six.field_tables(meter),meter)
    original = paired.codes.binary_sums(fit.slope_basis)
    source = 0
    for t,v in enumerate(original[1:],1):
        m = seed.unpack_matrix(v)
        c = field[1][inv[t]][16]
        source ^= seed.pack_matrix(tuple(mul(c,x) for x in m))
    assert source and not prior.rotated.SeedGeometry(six.field_tables(meter),meter).norm(source)
    transforms = [seed.transport(seed.unpack_matrix(source),w,mul,inv.__getitem__) for w,_,_ in branches]
    candidates = []
    for transform in transforms:
        columns = [seed.pack_matrix(seed.apply(seed.unpack_matrix(c),transform,mul)) for c in fit.slope_basis]
        points = paired.codes.binary_sums(columns)
        assert design.product_signs(points,field)==design.product_signs(original,field)
        candidates.append(points)
    output = []
    for r in records:
        x,y,z,t = r['anchor']
        basis = [[x,t,y,z]]
        for j in range(4):
            unit = [int(i==j) for i in range(4)]
            if previous.previous.field_rank(basis+[unit],table,inv)>len(basis):
                basis.append(unit)
            if len(basis)==3:
                break
        matrix = [[a,c,0,b] for a,c,b in zip(*basis)]
        data = design.mixed_values(SUPPORT,matrix,field)
        phase = design.product_signs(data,field)^high^cubic.trace_word(21,r['trace'],field)
        hits = []
        for j,points in enumerate(candidates):
            residual = phase^design.product_signs([v^w for v,w in zip(data,points)],field)
            if not cubic.coefficient(residual,21,field):
                hits.append(j)
        assert hits==[r['index']]
        compiled = compare(phase,data,2,field)
        assert compiled['minimum_misses']==0
        # Make the only trace match coincide with X. Its power-4 orbit-19
        # response now has rank four, irrespective of the selected affine seed.
        image = branches[r['index']][0]
        u,v,w,s = image
        avoid = [u,s,v,w]
        edge_matrix = [[a,c,0,b] for a,c,b in zip(basis[0],avoid,basis[2])]
        edge_data = design.mixed_values(SUPPORT,edge_matrix,field)
        edge_phase = design.product_signs(edge_data,field)^high^cubic.trace_word(21,r['trace'],field)
        chosen_points = [v^w for v,w in zip(edge_data,candidates[r['index']])]
        origin = design.product_signs(chosen_points,field)
        gamma = 1^cubic.coefficient(edge_phase^origin,19,field)
        edge_phase ^= cubic.trace_word(19,gamma,field)
        assert cubic.coefficient(edge_phase^origin,19,field)==1
        matches = [j for j,chosen in enumerate(candidates)
                   if not cubic.coefficient(edge_phase^design.product_signs([v^w for v,w in zip(edge_data,chosen)],field),
                                            21,field)]
        assert matches==hits
        columns = []
        for exponent in (2,4):
            for axis in range(4):
                for bit in (1,2,4,8,16,32):
                    moved = [v^(table[bit][p[exponent]] << (6*axis)) for v,p in zip(chosen_points,field[1])]
                    columns.append(cubic.coefficient(origin^design.product_signs(moved,field),19,field))
        attainable = paired.codes.binary_sums(independent(columns))
        assert len(attainable)==16 and 1 not in attainable
        repaired = compare(edge_phase,edge_data,2,field)
        assert not repaired['missed_labels']
        output.append(dict(unique_trace_image=hits[0],matrix=matrix,**compiled,
                           whole_catalog_exclusion=dict(matrix=edge_matrix,remaining_orbit19=1,
                           reachable_coefficients=sorted(attainable),fit=repaired)))
    return output


def small_catalog():
    """Enumerate the two-dimensional F4 affine blocking problem without a norm constraint."""
    mul,_ = polynomial_field(2,7)
    points = list(product(range(4),repeat=2))
    directions = [(1,i) for i in range(4)]+[(0,1)]
    fibers = [sum(1 << i for i,(x,y) in enumerate(points) if mul(a,x)^mul(b,y)==r)
              for a,b in directions for r in range(4)]
    result = []
    for k in (6,7):
        total,hitting,first = 0,0,None
        for indices in combinations(range(16),k):
            mask = sum(1 << j for j in indices)
            total += 1
            if all(mask & fiber for fiber in fibers):
                hitting += 1
                if first is None:
                    first = [points[j] for j in indices]
        result.append(dict(points=k,subsets=total,meeting_every_fiber=hitting,example=first))
    assert not result[0]['meeting_every_fiber'] and result[1]['meeting_every_fiber']
    return result


def hidden(field):
    rng = Random(96006)
    rows = []
    for h,i,mode in ((0,0,'permutation'),(0,0,'linear'),(0,1,'linear'),(1,11,'linear'),(6,5,'linear')):
        matrix = fixture(h,i,rng,field)
        item = prior.physical_replay(matrix,mode,96006,field,strategy='trace_seed',baseline='rotated_row')
        assert item['field']['status']=='checked'
        rows.append(dict(h=h,**item))
    return rows


def wider_sources(field):
    rows = []
    for copies,extra in ((2,12),(2,36),(3,0),(4,0),(5,0)):
        seed_value = 96010+copies+extra
        rng = Random(seed_value)
        if extra:
            matrix = fixture(0,1,rng,field)
        else:
            matrix = [[rng.randrange(64),rng.randrange(64),0,rng.randrange(64)] for _ in range(2*copies)]
        item = prior.physical_replay(matrix,'linear',seed_value,field,strategy='trace_seed',baseline='rotated_row',
                                     extra_bits=extra)
        if extra:
            assert item['field']['prescribed_method']=='trace_seed' and len(item['field']['missed_labels'])==2
        elif copies<=4:
            assert item['field']['status']=='checked'
        else:
            assert (item['field']['status'],item['field']['stage'])==('budget','recover_selectors')
        rows.append(dict(essential_bits=6+12*copies,extra_bits=extra,**item))
    return rows


def zero_eighteen(row,field):
    a,x,z = row
    return [a,x,0,z]


def measure():
    field = previous.prior.field_arithmetic()
    catalogs = [catalog_witnesses(w,modulus,n) for w,modulus in ((4,0x13),(6,0x43),(8,0x11b),(16,0x1100b))
                for n in (0,1)]
    six_bit = next(row for row in catalogs if row['width']==6 and row['norm']==0)
    return dict(catalogs=catalogs,physical_catalog=catalog_physical(field,six_bit['witnesses']),
                partition=partition(field),retention=prior.retention_states(field,middle=(10,18)),
                primitive_widths=width_trials(),small_catalog=small_catalog(),controls=controls(field),
                mixed=panel(field,True),unshifted=panel(field,False),syndromes=syndrome_sweep(field),
                hidden=hidden(field),wider_hidden=wider_sources(field),
                joins=prior.joined_cases(field,expand=zero_eighteen,score=compare,seed_base=96004))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run the certificate with assertions enabled.')
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    path = parser.parse_args().destination
    result = measure()
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
