"""Reproduce the two-pair certificate for arbitrary coefficients on the cubic-row support."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from random import Random

from . import cnf_palette_cubic_line_width as wide
from . import cnf_palette_outer_row as outer
from .measure_cnf_palette_three_term_field import generic_field
from . import cnf_palette_low_field_characters as low
from . import measure_cnf_palette_trace_seed as prior

paired,design,cubic = prior.paired,prior.design,prior.cubic
SUPPORT = prior.SUPPORT


def fixture(kind,rng,field):
    matrix = design.full_matrix(rng,field)
    ratio = rng.randrange(1,64)
    for row in matrix:
        row[1] = row[2] = 0
        if kind=='proportional':
            row[3] = field[0][ratio][row[0]]
        if kind in ('pure6','zero'):
            row[3] = 0
        if kind in ('pure34','zero'):
            row[0] = 0
    return matrix


def compare(phase,values,copies,field):
    row,counts = prior.prior.verified_comparison(phase,values,copies,field,'outer_row','trace_seed')
    return dict(**row,nonzero_line=bool(counts['reduce_outer_line']),reflection=bool(counts['construct_outer_reflection']),
                independent=bool(counts['read_outer_power_eight']),pair_scan_work=sum(counts[k] for k in
                ('scan_pair_degrees','scan_cubic_pair_moments','unpack_cubic_pair_flags','read_cubic_pair_flag')))


def panel(field,translated,cases):
    seed = 96100+int(translated)
    rng = Random(seed)
    totals,examples,declines = {},[],[]
    for kind in ('independent','proportional','pure6','pure34','zero'):
        stats = Counter()
        for i in range(cases):
            matrix = fixture(kind,rng,field)
            data = design.mixed_values(SUPPORT,matrix,field)
            changes = None
            if translated:
                data,changes = cubic.translated(data,rng,field)
            row = compare(rng.getrandbits(64),data,2,field)
            assert row['independent']==(kind=='independent')
            assert row['nonzero_line']==(kind in ('pure6','pure34','proportional'))
            stats['checked'] += 1
            stats['work'] += row['work']
            stats['baseline_work'] += row['previous']['work']
            stats['baseline_checked'] += row['previous']['status']=='checked'
            stats['peak_words'] = max(stats['peak_words'],row['peak_words'])
            stats['baseline_peak_words'] = max(stats['baseline_peak_words'],row['previous']['peak_words'])
            stats['reflections'] += row['reflection']
            example = dict(kind=kind,index=i,matrix=matrix,translation=changes,**row)
            if i==0:
                examples.append(example)
            if row['previous']['status']!='checked':
                declines.append(example)
        totals[kind] = stats
    return dict(seed=seed,cases_per_kind=cases,by_kind=totals,examples=examples,former_declines=declines)


def syndrome_sweep(field):
    rng = Random(96102)
    basis,labels = [],[]
    for t in range(1,64):
        v = field[1][field[3][t]][21] | (field[1][field[3][t]][27] << 6)
        if prior.previous.low.binary_rank(basis+[v])>len(basis):
            basis.append(v)
            labels.append(1 << t)
    assert len(basis)==5
    output = []
    for kind in ('independent','proportional','pure6','pure34','zero'):
        matrix = fixture(kind,rng,field)
        values,changes = cubic.translated(design.mixed_values(SUPPORT,matrix,field),rng,field)
        base = design.product_signs(values,field)^cubic.trace_word(23,1,field)
        fits = [compare(base^e,values,2,field) for e in paired.codes.binary_sums(labels)]
        histogram = Counter(r['minimum_misses'] for r in fits)
        assert histogram==({0:1,1:21,2:10} if kind in ('pure34','zero') else {0:4,1:28})
        output.append(dict(kind=kind,matrix=matrix,translation=changes,label_basis=labels,histogram=histogram,fits=fits))
    return output


def physical_boundaries(field):
    high = cubic.trace_word(23,1,field)
    run = paired.meter()
    tables = prior.six.field_tables(run)
    g = prior.prior.rotated.SeedGeometry(tables,run)
    clean = cubic.cubic.products.minimum_products(high,6,tables,run)
    rng = Random(96103)
    def entries(w):
        return [(w >> (6*i)) & 63 for i in range(4)]
    # Force the first oriented B8 to be Z; its orbit-11 changes with orbit 19
    # fixed have absolute trace zero. Pick an explicit forbidden coefficient.
    for _ in range(64):
        a = rng.randrange(1,1 << 24)
        trial = rng.randrange(1,1 << 24)
        slopes,v = prior.seed.orient(clean,entries(a),entries(trial),1,g)
        points = paired.codes.binary_sums(slopes)
        u = 0
        for t,p in enumerate(points[1:],1):
            u ^= g.scale(p,g.powers[-8*g.logs[t]%63])
        z = u
        other,_ = prior.seed.orient(clean,entries(a),entries(z),1,g)
        if other==slopes and g.eliminate(z,a):
            break
    else:
        raise AssertionError('no forced reflection fixture')
    matrix = [[b,0,0,c] for b,c in zip(entries(a),entries(z))]
    data = design.mixed_values(SUPPORT,matrix,field)
    original = [d^p for d,p in zip(data,points)]
    base = design.product_signs(original,field)
    missing = field[2].index(1)
    target = base^cubic.trace_word(11,missing,field)
    columns = []
    for e in (2,4):
        for axis in range(4):
            for j in range(6):
                moved = [d^(field[0][1 << j][p[e]] << (6*axis)) for d,p in zip(original,field[1])]
                delta = base^design.product_signs(moved,field)
                columns.append(cubic.coefficient(delta,11,field) | cubic.coefficient(delta,19,field) << 6)
    reachable = paired.codes.binary_sums(prior.independent(columns))
    assert len(reachable)==2048 and missing not in reachable
    assert all(not cubic.coefficient(cubic.trace_word(e,1 << j,field),i,field)
               for i in (11,19) for e in (3,5,7) for j in range(6))
    fit = compare(target,data,2,field)
    assert fit['reflection'] and not fit['missed_labels']
    singular = prior.controls(field)['both_middle_zero']
    case = compare(singular['phase'],design.mixed_values(SUPPORT,singular['matrix'],field),2,field)
    assert not case['missed_labels']

    # A forbidden intrinsic power activates the other short orbit.
    off = [r[12] for r in field[1]]
    witness = [field[0][2][r[16]] << 6 for r in field[1]]
    phase = design.product_signs([d^w for d,w in zip(off,witness)],field)
    assert cubic.coefficient(phase,27,field) and not cubic.coefficient(phase,21,field)
    rejected = paired.native(phase,off,2,field,strategy='outer_row')
    assert rejected.get('method')!='outer_row' and rejected['status']=='checked' and not rejected['missed_labels']
    return dict(forced_reflection=dict(matrix=matrix,first_slopes=slopes,B8=u,B16=v,relative_trace=1,
                        original_rank=11,forbidden_coefficient=missing,original_columns=columns,fit=fit),
                previous_control=dict(matrix=singular['matrix'],fit=case),
                outside_support=dict(exponent=12,coefficient=1,axis=0,phase=phase,slope_basis=[witness[1 << j]
                               for j in range(6)],orbit27=cubic.coefficient(phase,27,field),portfolio=rejected))


class PolynomialGeometry:
    """Independent packed arithmetic for testing the same reflection at other widths."""
    def __init__(self,width,modulus):
        self.width = width
        self.mask = (1 << width)-1
        self.mul,self.power = prior.polynomial_field(width,modulus)
    def entries(self,v):
        return [(v >> (i*self.width)) & self.mask for i in range(4)]
    def scale(self,v,c):
        return sum(self.mul(x,c) << (i*self.width) for i,x in enumerate(self.entries(v)))
    def inverse(self,c):
        assert c
        return self.power(c,self.mask-1)
    def norm(self,v):
        x,y,z,t = self.entries(v)
        return self.mul(x,y)^self.mul(z,t)
    def polar(self,v,w):
        return self.norm(v^w)^self.norm(v)^self.norm(w)
    def eliminate(self,v,pivot):
        i = (pivot.bit_length()-1)//self.width
        return v^self.scale(pivot,self.mul(self.entries(v)[i],self.inverse(self.entries(pivot)[i])))


def width_checks():
    rows = []
    for width,modulus in ((3,0xb),(4,0x13),(5,0x25),(6,0x43),(8,0x11b),(10,0x409),(16,0x1100b)):
        rng = Random(96104+width)
        g = PolynomialGeometry(width,modulus)
        stats = Counter()
        for i in range(160):
            v,u = (rng.randrange(1,1 << (4*width)) for _ in range(2))
            if i%4==0:
                v,u = 1,rng.randrange(1,1 << width) << (2*width)
            elif i%4==1:
                v = 1 | (rng.randrange(1,1 << width) << width)
                mate = 1 << width
                u ^= g.scale(mate,g.polar(u,v))
            while not g.eliminate(u,v):
                u = rng.randrange(1,1 << (4*width))
                if i%4==1:
                    u ^= g.scale(mate,g.polar(u,v))
            w = outer.stabilizing_reflection(v,u,g,width)
            def reflect(p):
                return p^g.scale(w,g.mul(g.polar(p,w),g.inverse(g.norm(w))))
            other = reflect(u)
            assert reflect(v)==v and outer.outside_plane(other,v,u,g)
            for x in (u,v,u^v,rng.randrange(1 << (4*width))):
                assert g.norm(reflect(x))==g.norm(x) and reflect(reflect(x))==x
            stats['checks'] += 1
            stats['zero_polar'] += not g.polar(v,u)
            stats['singular_fixed_vector'] += not g.norm(v)
        rows.append(dict(width=width,modulus=modulus,**stats))
    return rows


def hidden(field):
    rows = []
    for i,(kind,mode,copies,extra) in enumerate((
            ('independent','permutation',2,0),('independent','linear',2,0),('proportional','linear',2,0),
            ('pure6','linear',2,0),('pure34','linear',2,0),('independent','linear',2,12),
            ('independent','linear',2,36),('independent','linear',3,0),('independent','linear',4,0),
            ('independent','linear',5,0))):
        rng = Random(96120+i)
        matrix = fixture(kind,rng,field)
        matrix.extend([rng.randrange(64),0,0,rng.randrange(64)] for _ in range(2*copies-4))
        item = prior.prior.physical_replay(matrix,mode,96120+i,field,strategy='outer_row',
                                            baseline='trace_seed',extra_bits=extra)
        status = item['field']['status']
        if copies<=4:
            assert status=='checked'
        else:
            assert (status,item['field']['stage'])==('budget','recover_selectors')
        rows.append(dict(kind=kind,essential_bits=6+12*copies,extra_bits=extra,**item))
    return rows


def shuffled_pairs(field):
    """Hide the two cubic pairs among pairs containing forbidden or higher-degree terms."""
    cases = []
    rng = Random(96150)
    for copies in (3,8,32):
        for kind in ('quadratic','unrestricted'):
            eligible = sorted(rng.sample(range(1,copies),2))
            matrix = fixture('independent',rng,field)
            good,translation = cubic.translated(design.mixed_values(SUPPORT,matrix,field),rng,field)
            values = [0]*64
            for i in range(copies):
                if i in eligible:
                    part = [(v >> (12*eligible.index(i))) & 4095 for v in good]
                else:
                    # Each forbidden coefficient lives on just one side of its pair.
                    e = (12,20,24,36,40,48)[copies%6] if kind=='quadratic' else 7
                    c = rng.randrange(1,64)
                    sides = [(rng.randrange(1,64),rng.randrange(1,64)) for _ in range(2)]
                    part = [sum((field[0][a][p[6]]^field[0][z][p[34]]^
                                 (field[0][c][p[e]] if side==i%2 else 0)) << (6*side)
                                for side,(a,z) in enumerate(sides)) for p in field[1]]
                values = [v^(w << (12*i)) for v,w in zip(values,part)]
            meter = paired.meter()
            tables = prior.six.field_tables(meter)
            assert low.cubic_slots(values,copies,tables,meter)==[2*i for i in eligible]
            row = compare(rng.getrandbits(64),values,copies,field)
            assert row['pair_scan_work'] and row['independent']
            cases.append(dict(pairs=copies,other_pairs=kind,eligible=eligible,chart_matrix=matrix,
                              translation=translation,**row))
    return dict(seed=96150,cases=cases)


def scan_audit(field):
    # Independent interpolation at every positive exponent, on each scalar lane.
    allowed = {1,2,4,8,16,32,3,5,9,17,33,*SUPPORT}
    forbidden = set(range(1,64))-allowed
    assert len(allowed)==15 and len(forbidden)==48
    rng = Random(96151)
    total = 0
    run = paired.meter()
    tables = prior.six.field_tables(run)
    for e in sorted(forbidden):
        copies = 4
        good_slot = rng.randrange(4)
        matrix = fixture('independent',rng,field)
        good,_ = cubic.translated(design.mixed_values(SUPPORT,matrix,field),rng,field)
        values = [v | (v << 24) for v in good]
        # Three bad pairs, then two: check both one-side offsets and every forbidden exponent.
        perturbations = [0]*64
        for offset,i in enumerate(j for j in range(4) if j!=good_slot):
            bit = rng.randrange(2)
            c = 1 << (offset+2)
            for t,p in enumerate(field[1]):
                perturbations[t] ^= field[0][c][p[e]] << (12*i+6*bit)
            corrupted = [a^b for a,b in zip(values,perturbations)]
            good_pairs = []
            for j in range(copies):
                if all(not any(cubic_coefficient([(v >> (12*j+6*k)) & 63 for v in corrupted],power,field)
                               for power in forbidden) for k in (0,1)):
                    good_pairs.append(2*j)
            assert low.cubic_slots(corrupted,copies,tables,run)==good_pairs[:2]
            total += 1
    return dict(positive_exponents=63,forbidden_exponents=sorted(forbidden),comparisons=total)


def cubic_coefficient(values,e,field):
    result = 0
    for v,t in zip(values[1:],field[3][1:]):
        result ^= field[0][v][field[1][t][e]]
    return result


def partition():
    q = 64
    nonzero = q**4-1
    ranks = [1,nonzero*(q+1),nonzero*(q**4-q)]
    assert sum(ranks)==q**8
    covered = nonzero*q**12+nonzero*q**8+sum(ranks)
    assert covered==q**16
    rng = Random(96105)
    states = []
    for blocks in (1,2,8,32):
        for i in range(100):
            a,b = ([rng.getrandbits(144) for _ in range(blocks)] for _ in range(2))
            if i%2:
                b = a.copy()
                b[i%blocks] ^= 1 << (i%144)
            witness = next(j for j in range(blocks) if a[j]!=b[j])
            updates = [a[witness] if j==witness else next(k for k in range(3) if k not in (x,y))
                       for j,(x,y) in enumerate(zip(a,b))]
            assert any(x==u for x,u in zip(a,updates)) and all(y!=u for y,u in zip(b,updates))
        states.append(dict(blocks=blocks,distinguishing_trials=100,promised_gate_bits=0,arbitrary_gate_bits=144*blocks))
    any_two = []
    for copies in (2,3,8,32):
        for bits in (72,576):
            for _ in range(50):
                a = [rng.getrandbits(bits) for _ in range(copies)]
                b = a.copy()
                j,k = rng.sample(range(copies),2)
                b[j] ^= 1 << rng.randrange(bits)
                if rng.randrange(2):
                    b[k] ^= 1 << rng.randrange(bits)
                update = [x if i in (j,k) else next(u for u in range(3) if u not in (x,y))
                          for i,(x,y) in enumerate(zip(a,b))]
                assert sum(x==v for x,v in zip(a,update))==2 and sum(y==v for y,v in zip(b,update))<2
            any_two.append(dict(pairs=copies,forbidden_bits_per_pair=bits,minimum_bits=bits*copies,trials=50))
    return dict(outer_ordered_profiles_by_rank=ranks,all_cubic_profiles=covered,gate_states=states,any_two=any_two)


def growing_line():
    output = []
    for s in range(4,11):
        tables,mul,power = generic_field(s)
        _,powers,trace = tables
        mask = len(powers)
        high = [1 << i for i in range(3,s-1)]
        protected = [(high[i]+high[i+1]-1,1) for i in range(0,len(high)-1,2)]
        hard = sum((int(t!=0)^sum(trace[mul(c,power(t,e))] for e,c in protected)%2) << t for t in range(mask+1))
        rng = Random(96160+s)
        cases = []
        def evaluate(fit,values):
            out = fit.selector_truth
            for t,point in enumerate(paired.codes.binary_sums(fit.slope_basis)):
                product = 0
                point ^= values[t]
                for _ in range(fit.pairs):
                    product ^= mul(point & mask,(point >> s) & mask)
                    point >>= 2*s
                out ^= trace[mul(product,power(t,mask-1))] << t
            return out
        for kind in ('zero','top','dense'):
            coeff = [0]*s
            if kind=='top':
                coeff[-1] = rng.randrange(1,mask+1)
            if kind=='dense':
                coeff = [rng.randrange(1,mask+1) for _ in coeff]
            values = []
            for t in range(mask+1):
                linear = 0
                for i,c in enumerate(coeff):
                    linear ^= mul(c,power(t,1 << i))
                values.append(mul(mul(t,t),linear))
            donor = wide.LineFit(s//2,tuple(rng.getrandbits(2*s*(s//2)) for _ in coeff),rng.choice((0,(1 << (mask+1))-1)))
            # Plant one right slope on the mark and a clean t^4 times one binary-linear slope.
            slopes = tuple((rng.randrange(mask+1) << s) | (power(1 << j,4) << (2*s)) |
                           (rng.randrange(mask+1) << (3*s)) for j in range(s))
            cube = evaluate(wide.LineFit(2,slopes,0),values)
            for case,target in (('protected',hard),('planted',evaluate(donor,values)),('cubic',cube)):
                records = []
                for separate in (False,True):
                    run = paired.meter()
                    fit = wide.fit(target,coeff,tables,run,separate=separate)
                    assert fit and evaluate(fit,values)==target
                    if case=='cubic' and not separate:
                        assert fit.pairs<=2
                    if case=='protected':
                        assert fit.pairs>=s//2-1
                    mark = run.work
                    run.visit('independent_full_label_check',(mask+1)*(20*s+fit.pairs*(32*s+24)+(mask+64)//64))
                    records.append(dict(pairs=fit.pairs,selector=fit.selector_truth,slopes=fit.slope_basis,
                                        construction_work=mark,check_work=run.work-mark,peak_words=run.peak))
                cases.append(dict(profile=kind,case=case,coefficients=coeff,target=target,compiled=records[0],separate=records[1]))
        # Any high-degree orbit outside the clean code remains impossible after cubic cross terms.
        degrees = [1 << i for i in range(2,s-1)]
        clean_orbits = {(e+d-1)*(1 << j)%mask for e in degrees for d in degrees for j in range(s)}|{mask}
        outside = next((e for e in range(1,mask) if e.bit_count()>=4 and e not in clean_orbits),None)
        if outside is not None:
            c = trace.index(1)
            word = sum(trace[mul(c,power(t,outside))] << t for t in range(mask+1))
            assert word and wide.fit(word,coeff,tables,paired.meter()) is None
        output.append(dict(width=s,table_size=mask+1,protected_core=high,protected_lower_bound=s//2-1,
                           all_compatible_upper_bound=s//2,excluded_high_orbit=outside,cases=cases))
    return output


def compact_trials():
    from itertools import combinations
    out = []
    for s,modulus,k in ((4,0x13,1),(6,0x43,1),(6,0x43,4),(8,0x11b,2),(12,0x1053,1),(16,0x1100b,3)):
        raw,power = prior.polynomial_field(s,modulus)
        calls = 0
        def mul(a,b):
            nonlocal calls
            calls += 1
            return raw(a,b)
        trace_mask = 0
        for j in range(s):
            v = 1 << j
            total = v
            for _ in range(1,s):
                v = raw(v,v)
                total ^= v
            assert total in (0,1)
            trace_mask |= total << j
        rng = Random(96200+31*s+k)
        profiles = [[rng.getrandbits(s) for _ in range(s)] for _ in range(k)]
        planted = [[rng.getrandbits(s) for _ in range(s)] for _ in range(k+1)]
        def sign(t,slopes,selector):
            def value(basis):
                v = 0
                for j,u in enumerate(basis):
                    if (t >> j)&1:
                        v ^= u
                return v
            # Reconstruct the physical pairs, including the division by t.
            square = raw(t,t)
            acc = raw(raw(square,square),value(slopes[-1]))
            for ps,cs in zip(profiles,slopes):
                acc ^= raw(raw(square,value(ps)),value(cs))
            return ((raw(acc,power(t,(1 << s)-2))&trace_mask).bit_count()+sum(t&m==m for m in selector))%2
        probes = [sum(1 << j for j in bits) for d in range(4) for bits in combinations(range(s),d)]
        source = {t:sign(t,planted,(0,3)) for t in probes}
        terms = []
        for t in probes:
            subset = t
            v = 0
            while True:
                v ^= source[subset]
                if not subset:
                    break
                subset = (subset-1)&t
            if v:
                terms.append(t)
        fit = wide.compact_cubic(terms,profiles,s,mul)
        assert fit and fit['probes']==len(probes)
        checks = list(range(1 << s)) if s<=8 else probes+[rng.getrandbits(s) for _ in range(192)]
        assert all(sign(t,fit['right_slopes'],fit['selector_terms'])==sign(t,planted,(0,3)) for t in checks)
        out.append(dict(width=s,modulus=modulus,marks=k,source_anf=terms,profiles=profiles,checked_labels=len(checks),
                        construction_field_products=calls,**fit))
    return out


def universal_profiles():
    from math import comb
    rows = []
    for s,modulus in ((4,0x13),(6,0x43),(8,0x11b),(12,0x1053),(16,0x1100b)):
        mul,_ = prior.polynomial_field(s,modulus)
        # L_i(t) is a single coordinate bit, embedded as 0 or 1 in K.
        profiles = [[int(i==j) for j in range(s)] for i in range(s-2)]
        fit = wide.compact_cubic([],profiles,s,mul)
        dimension = sum(comb(s,j) for j in range(4))
        assert fit['rank']==fit['probes']==dimension
        deficit = max(0,comb(s,3)-s*(s-3))
        rows.append(dict(width=s,coordinate_marks=s-2,necessary_marks=(deficit+s*s-1)//(s*s),
                         reachable_cubic_dimension=fit['rank'],all_cubic_dimension=dimension))
    return rows


def measure():
    field = prior.previous.prior.field_arithmetic()
    return dict(partition=partition(),unshifted=panel(field,False,256),translated=panel(field,True,48),
                absolute_syndromes=syndrome_sweep(field),boundaries=physical_boundaries(field),
                reflection_widths=width_checks(),sources=hidden(field),scan_audit=scan_audit(field),
                shuffled=shuffled_pairs(field),growing_line=growing_line(),compact_cubics=compact_trials(),universal_profiles=universal_profiles(),
                joins=prior.prior.joined_cases(field,expand=lambda row,_:row,score=compare,seed_base=96140,
                                               selected_width=4,cancel_columns=(1,2)))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run the certificate with assertions enabled.')
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    path = parser.parse_args().destination
    result = measure()
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
