"""Verify bounded high-seed rotations on the dependent-middle cubic-row family."""
from argparse import ArgumentParser
from collections import Counter
from itertools import product
import json
from pathlib import Path
from random import Random

from . import cnf_palette_field_fiber as fiber
from . import cnf_palette_rotated_row as rotated
from . import measure_cnf_palette_cubic_quotient as prior

previous = prior.prev
paired = previous.paired
SUPPORT = prior.SUPPORT


def fixture(h,mu,rng,field,*,outer='generic'):
    """Start with an invertible mixing and impose only the stated projected relations."""
    matrix = prior.prior.full_matrix(rng,field)
    table = field[0]
    lam,alpha,beta = rng.randrange(1,64),rng.randrange(64),rng.randrange(64)
    for row in matrix:
        row[1] = table[mu][row[2]]
        if h==6 or outer=='zero left':
            row[0] = table[alpha][row[2]]
        if h==6 or outer=='zero right':
            row[3] = table[beta][row[2]]
        if h==1:
            row[3] = table[lam][row[0]]^table[beta][row[2]]
    return matrix


def verified_comparison(phase,values,copies,field,strategy,baseline):
    g,distance = previous.original_distance(values,phase,copies,field)
    old = paired.native(phase,values,copies,field,strategy=baseline)
    run = paired.meter(64*(4+(12*copies+63)//64))
    fit = paired.codes.solve_refinement(phase,values,copies,run,joint_slopes=strategy)
    assert fit and fit.prescribed_method==strategy and fit.templates_tried==1
    assert paired.prev.prev.wrong_labels(phase,values,copies,fit,field)==fit.missed_labels
    run.visit('independent_full_label_check',64*(6*8+copies*32+6*6))
    assert len(fit.missed_labels)==distance
    if old['status']=='checked':
        assert len(old['missed_labels'])==distance
    record = dict(phase=phase,syndrome_rank=g,minimum_misses=distance,seed_completed_once=fit.templates_tried,
                  selector=fit.selector_truth,slope_basis=fit.slope_basis,missed_labels=fit.missed_labels,
                  work=run.work,peak_words=run.peak,previous={k:v for k,v in old.items()
                                                            if k not in ('selector','slope_basis')})
    return record,run.counts


def compare(phase,values,copies,field):
    record,counts = verified_comparison(phase,values,copies,field,'rotated_row','cubic_quotient')
    tests = counts['test_cubic_seed_rotation']//480
    assert 1<=tests<=4
    return dict(**record,rotation_vectors_tested=tests,spare_axis_added=bool(counts['add_spare_high_axis']),
                binary_polar_tests=counts['test_cubic_binary_polar']//160)


def mixed_trials(field):
    rng = Random(95901)
    rows = []
    for h in (0,1,6):
        for mu in range(64):
            outer = ('generic','zero left','zero right')[mu%3] if h==0 else 'generic'
            matrix = fixture(h,mu,rng,field,outer=outer)
            values,changes = prior.translated(prior.prior.mixed_values(SUPPORT,matrix,field),rng,field)
            assert previous.get_certificate(values,2,2)['cubic_rank']==12-h
            phase = rng.getrandbits(64)
            rows.append(dict(h=h,mu=mu,matrix=matrix,outer=outer,linear_and_section=changes,
                             **compare(phase,values,2,field)))
    return rows


def unshifted_panel(field):
    """Retain the complete outcome counts and each earlier decline on a fixed stream."""
    rng = Random(95906)
    failures = []
    stats = {h:Counter() for h in (0,1,6)}
    for index in range(1536):
        h = (0,1,6)[index%3]
        mu = rng.randrange(64)
        matrix = fixture(h,mu,rng,field)
        values = prior.prior.mixed_values(SUPPORT,matrix,field)
        run = compare(rng.getrandbits(64),values,2,field)
        row = stats[h]
        row['cases'] += 1
        row['work'] += run['work']
        row['previous_work'] += run['previous']['work']
        row['previous_checked'] += run['previous']['status']=='checked'
        row['rotations'] += run['rotation_vectors_tested']
        row['peak_words'] = max(row['peak_words'],run['peak_words'])
        if run['previous']['status']!='checked':
            failures.append(dict(index=index,h=h,mu=mu,matrix=matrix,**run))
    return dict(seed=95906,by_h=stats,previous_declines=failures)


def syndrome_sweep(field):
    rng = Random(95902)
    checks,labels = [],[]
    powers,inverse = field[1],field[3]
    for t in range(1,64):
        syndrome = powers[inverse[t]][21] | (powers[inverse[t]][27] << 6)
        if previous.low.binary_rank(checks+[syndrome])>len(checks):
            checks.append(syndrome)
            labels.append(1 << t)
    assert len(labels)==5
    rows = []
    for h in (0,1,6):
        matrix = fixture(h,7,rng,field)
        values,changes = prior.translated(prior.prior.mixed_values(SUPPORT,matrix,field),rng,field)
        phase = prior.prior.product_signs(values,field)^prior.trace_word(23,12,field)
        tests = [compare(phase^e,values,2,field) for e in paired.codes.binary_sums(labels)]
        assert Counter(t['minimum_misses'] for t in tests)=={0:4,1:28}
        rows.append(dict(h=h,matrix=matrix,linear_and_section=changes,syndrome_basis=labels,tests=tests))
    return rows


def dual_vector(images,wanted,field):
    """Solve four physical polar equations by field Gaussian elimination."""
    table,_,_,inv = field
    rows = [[(v >> (6*(i^1))) & 63 for i in range(4)]+[int(j==wanted)] for j,v in enumerate(images)]
    for i in range(4):
        pivot = next(j for j in range(i,4) if rows[j][i])
        rows[i],rows[pivot] = rows[pivot],rows[i]
        rows[i] = [table[inv[rows[i][i]]][c] for c in rows[i]]
        for j,r in enumerate(rows):
            if j!=i:
                rows[j] = [a^table[r[i]][b] for a,b in zip(r,rows[i])]
    return [r[-1] for r in rows]


def supplied_lift(phase,values,field,slots=(0,2)):
    meter = paired.meter()
    tables = previous.prior.six.field_tables(meter)
    checks = [field[1][u][21] | (field[1][u][27] << 6) for u in field[3]]
    axes = tuple(s for slot in slots for s in (slot,slot^1))
    physical = [sum(((v >> (6*i)) & 63) << (6*s) for i,s in enumerate(axes)) for v in values]
    word = phase^prior.prior.product_signs(values,field)
    selector,columns,method,tries = fiber.lift(word,physical,slots,tables,checks,meter,free_low=True,
                                               rotated_row=True,syndrome_rank=2)
    assert (method,tries)==('rotated_row',1)
    assert all(v & ~sum(63 << (6*s) for s in axes)==0 for v in columns)
    changes = [sum(((v >> (6*s)) & 63) << (6*i) for i,s in enumerate(axes))
               for v in paired.codes.binary_sums(columns)]
    final = [a^b for a,b in zip(values,changes)]
    assert selector^prior.prior.product_signs(final,field)==phase
    return dict(selector=selector,slope_basis=columns,slots=slots,rotations=meter.counts['test_cubic_seed_rotation']//480,
                work=meter.work,peak_words=meter.peak)


def projective_orientations(field):
    """Enumerate every seed direction up to a nonzero common field scalar."""
    table,_,_,inv = field
    meter = paired.meter()
    geom = rotated.SeedGeometry(previous.prior.six.field_tables(meter),meter)
    counts = Counter()
    for pivot in range(4):
        for suffix in product(range(64),repeat=3-pivot):
            vector = (0,)*pivot+(1,)+suffix
            x,t,y,z = vector
            norm = table[x][t]^table[y][z]
            w = rotated.pack(vector)
            images = []
            for operation in geom.candidates(w):
                image = geom.rotation(w,operation)
                row = [(image >> (6*i)) & 63 for i in range(4)]
                assert table[row[0]][row[1]]^table[row[2]][row[3]]==norm
                images.append(row)
            assert previous.previous.field_rank(images,table,inv)==4
            counts[2 if norm else 1] += 1
    assert counts=={1:65**2,2:64*(64**2-1)}
    return dict(nonsplit_matrix_parameter=geom.a,checked_lines_by_matrix_rank=counts,
                nonzero_directions=sum(counts.values()),checks_per_direction=4)


def sharp_orientations(field):
    meter = paired.meter()
    tables = previous.prior.six.field_tables(meter)
    geom = rotated.SeedGeometry(tables,meter)
    clean = prior.trace_word(23,1,field)
    seed = prior.cubic.products.minimum_products(clean,6,tables,meter)
    seed_points = paired.codes.binary_sums(seed.slope_basis)
    # Interpolate both packed coefficients using the independent multiplication table.
    def column(e):
        entries = [0]*4
        for t,point in enumerate(seed_points[1:],1):
            for i,c in enumerate(entries):
                entries[i] = c^field[0][(point >> (6*i)) & 63][field[1][field[3][t]][e]]
        return entries
    b8,b16 = column(8),column(16)
    rows = []
    for mu in (0,1):
        w = rotated.pack(c^field[0][mu][d] for c,d in zip(b8,b16))
        operations = geom.candidates(w)
        images = [geom.rotation(w,op) for op in operations]
        assert bool(geom.norm(w))==bool(mu)
        for wanted in range(4):
            eta = dual_vector(images,wanted,field)
            pairings = [geom.polar(rotated.pack(eta),v) for v in images]
            assert pairings==[int(i==wanted) for i in range(4)]
            matrix = [[0,field[0][mu][c],c,0] for c in eta]
            values = prior.prior.mixed_values(SUPPORT,matrix,field)
            phase = clean^prior.prior.product_signs(values,field)
            fit = supplied_lift(phase,values,field,(5,0))
            assert fit['rotations']==wanted+1
            rows.append(dict(mu=mu,combined=w,operations=operations,images=images,syndrome_column=eta,
                             only_transverse=wanted,pairings=pairings,phase=phase,original_fit=fit))
    return rows


def partition(field):
    q = 64
    lines = (q**4-1)*q
    volume = q**3
    projected = {0:(volume-1)*(volume-q)+2*(volume-1),1:(volume-1)*(q-1),6:1}
    zero,first,second = (0,0,0),(1,0,0),(0,1,0)
    pairs = [(zero,zero,1),(first,zero,volume-1),(zero,first,volume-1),
             (first,second,(volume-1)*(volume-q))]
    pairs.extend((first,(lam,0,0),volume-1) for lam in range(1,64))
    checked = Counter()
    for a,z,weight in pairs:
        kernel = [x for x in range(64) if all(field[0][l][x]==field[0][r][field[1][x][32]]
                                               for l,r in zip(a,z))]
        h = len(kernel).bit_length()-1
        assert len(kernel)==1 << h
        checked[h] += weight
    assert checked==projected
    dependent = {h:n*q**2*lines for h,n in projected.items()}
    independent = (q**4-1)*(q**4-q)*q**8
    assert sum(dependent.values())+independent==(q**4-1)*q**12
    return dict(dependent_middle_choices=lines,checked_projection_orbits=len(pairs),projection_counts=projected,
                dependent_profiles_by_h=dependent,previous_independent_middle=independent,
                all_nonzero_d18=(q**4-1)*q**12,zero_d18=q**12)


def retention_states(field,*,middle=(18,)):
    """Common future additions distinguish the whole gate-relevant record."""
    rng = Random(95905)
    eta_mask = (1 << (24*len(middle)))-1
    forbidden = tuple(e for e in prior.prior.EXPONENTS if e not in SUPPORT)
    assert len(forbidden)==6
    rows = []
    for extras in ((),forbidden):
        exponents = middle+extras
        bits = 24*len(exponents)
        mask = (1 << bits)-1
        for blocks in (1,2,4,8,16):
            def accepts(state):
                return any(0<((state >> (bits*i)) & mask)<=eta_mask for i in range(blocks))
            same = 0
            for trial in range(64):
                a = rng.getrandbits(bits*blocks)
                b = rng.getrandbits(bits*blocks) if trial%3==0 else a^(1 << (bits*(blocks-1)+trial%bits))
                diff = a^b
                assert diff
                block = ((diff & -diff).bit_length()-1)//bits
                shift = block*bits
                aj,bj = (v >> shift & mask for v in (a,b))
                chosen = bj^1 if (aj^bj) & ~eta_mask else ((bj & ~eta_mask) | (aj & eta_mask))
                update = (a & ~(mask << shift)) | (chosen << shift)
                same += accepts(a)==accepts(b)
                assert not accepts(a^update) and accepts(b^update)
            # Reconstruct the final pair of prefixes from their field evaluations.
            # Unrecorded allowed columns have fresh coefficients on every block.
            for state in (a^update,b^update):
                memberships = []
                for i in range(blocks):
                    word = (state >> (bits*i)) & mask
                    matrix = [[(word >> (24*j+6*k)) & 63 for j in range(len(exponents))]
                              +[rng.randrange(64) for e in SUPPORT if e not in middle] for k in range(4)]
                    data = prior.prior.mixed_values(exponents+tuple(e for e in SUPPORT if e not in middle),matrix,field)
                    run = paired.meter()
                    cert = previous.low.certificate(data,(0,2),previous.prior.six.field_tables(run),run,
                                                    classify_support=True)
                    memberships.append(bool(set(middle).intersection(cert['intrinsic_support'])) and
                                       set(cert['intrinsic_support'])<=set(SUPPORT))
                assert any(memberships)==accepts(state)
            rows.append(dict(blocks=blocks,tracked_exponents=exponents,necessary_and_sufficient_bits=bits*blocks,
                             distinguishable_states_power_of_two=bits*blocks,comparisons=64,same_before=same,
                             example=dict(a=hex(a),b=hex(b),continuation=hex(update))))
    return rows


def rotate_excluded_seed(control,values,field):
    """Start with the exact rank-41 seed and build single-axis columns by physical evaluation."""
    table,powers,_,_ = field
    meter = paired.meter()
    geom = rotated.SeedGeometry(previous.prior.six.field_tables(meter),meter)
    seed = prior.cubic.products.ProductFit(1,0,tuple(powers[1 << j][8] for j in range(6)),0)
    _,d10,eta,z = zip(*control['mixing'])
    slopes,w = geom.orient(seed,d10,eta,z)
    origin = [v^u for v,u in zip(values,paired.codes.binary_sums(slopes))]
    signs = prior.prior.product_signs(origin,field)
    def columns(e):
        words = []
        for i in range(4):
            for j in range(6):
                moved = [v^(table[1 << j][row[e]] << (6*i)) for v,row in zip(origin,powers)]
                words.append(signs^prior.prior.product_signs(moved,field))
        return words
    low,high = columns(2),columns(4)
    rank = len(prior.cubic.column_basis(low+high,meter,allow_quadratic=True))
    assert rank==42
    delta = geom.finish(control['phase']^signs,origin,low,high,0,eta,w,
                        prior.cubic.column_basis,prior.cubic.complete_cubic_quotient)
    final = [a^b for a,b in zip(slopes,delta)]
    points = [v^u for v,u in zip(values,paired.codes.binary_sums(final))]
    selector = control['phase']^prior.prior.product_signs(points,field)
    anf = [(selector >> t)&1 for t in range(64)]
    for bit in (1,2,4,8,16,32):
        for t in range(64):
            if t & bit:
                anf[t] ^= anf[t^bit]
    assert all(not c or t.bit_count()<=2 for t,c in enumerate(anf))
    return dict(supplied_seed=seed.slope_basis,rotated_seed=slopes,combined=w,rank_with_selectors=rank,
                rotation_vectors_tested=meter.counts['test_cubic_seed_rotation']//480,
                phase=control['phase'],slope_basis=final,selector=selector)


def boundaries(field):
    powers = field[1]
    old = prior.middle_dependency_seed_control(field)
    values = prior.prior.mixed_values(SUPPORT,old['mixing'],field)
    fit = compare(old['phase'],values,2,field)
    sparse = prior.boundary(field)
    data = prior.prior.mixed_values(sparse['exponents'],sparse['mixing'],field)
    spare = compare(sparse['phase'],data,2,field)
    assert spare['spare_axis_added'] and not spare['missed_labels']

    bit_matrix = [[1,0,0,1],[0,0,0,0],[0,0,1,0],[0,0,0,0]]
    bit_values = prior.prior.mixed_values(SUPPORT,bit_matrix,field)
    bit_phase = prior.prior.product_signs(bit_values,field)^prior.trace_word(7,field[2].index(1),field)
    bit_fit = compare(bit_phase,bit_values,2,field)
    assert bit_fit['binary_polar_tests'] and not bit_fit['missed_labels']

    # With d18 zero, short syndrome 21 can force a nonzero t^16 even when the
    # prescribed clean high layer vanishes. Check a physical one-axis witness.
    matrix = [[0,0,0,0],[1,0,0,0],[0,1,0,0],[0,0,0,1]]
    data = prior.prior.mixed_values(SUPPORT,matrix,field)
    phase = prior.prior.product_signs(data,field)^prior.trace_word(21,1,field)
    added = [r[16] for r in powers]
    assert prior.prior.product_signs([v^w for v,w in zip(data,added)],field)==phase
    allowed = sorted({e+j-1 for e in (6,10,34) for j in (2,4)}|{3,5,7})
    assert all(not prior.coefficient(prior.trace_word(e,b,field),21,field)
               for e in allowed for b in (1,2,4,8,16,32))
    excluded = paired.native(phase,data,2,field,strategy='rotated_row')
    assert excluded.get('method')!='rotated_row'
    return dict(saved_rank_three=dict(previous_seed_images=old['seeds'],
                                     rotated_bad_seed=rotate_excluded_seed(old,values,field),fit=fit),
                sparse_zero_seed=dict(missing_orbit=11,fit=spare),
                missing_binary_pair=dict(matrix=bit_matrix,fit=bit_fit),
                zero_d18=dict(matrix=matrix,phase=phase,zero_seed_2_4_exponents=allowed,
                              power16_witness=[added[1 << j] for j in range(6)],selector=0,fallback=excluded))


def physical_replay(matrix,mode,seed,field,*,strategy='rotated_row',baseline='cubic_quotient',extra_bits=0):
    copies = len(matrix)//2
    values = prior.prior.mixed_values(SUPPORT,matrix,field)
    _,distance = previous.original_distance(values,prior.trace_word(21,1,field),copies,field)
    terms = set()
    for axis,row in enumerate(matrix):
        for e,c in zip(SUPPORT,row):
            if c:
                terms.symmetric_difference_update(previous.prior.prior.refinement_terms(copies,e,c,axis))
    options = dict(extra_terms=terms,expected_misses=distance,extra_bits=extra_bits)
    case = previous.prior.prior.physical(copies,21,mode,seed,compare=True,joint_slopes=strategy,**options)
    old = previous.prior.prior.physical(copies,21,mode,seed,joint_slopes=baseline,**options)
    return dict(matrix=matrix,**case,previous=old['field'])


def physical_cases(field):
    rng = Random(95903)
    rows = []
    for h,mode in ((0,'permutation'),(0,'linear'),(1,'linear'),(6,'linear')):
        item = physical_replay(fixture(h,5,rng,field),mode,95903,field)
        assert item['field']['status']=='checked' and item['field']['prescribed_method']=='rotated_row'
        rows.append(dict(h=h,**item))
    return rows


def wider_sources(field):
    rows = []
    for copies in (3,4,5,6):
        seed = 95920+copies
        rng = Random(seed)
        matrix = [[rng.randrange(64) for _ in SUPPORT] for _ in range(2*copies)]
        for row in matrix:
            row[1] = field[0][5][row[2]]
        for mode in ('linear','permutation'):
            item = physical_replay(matrix,mode,seed,field)
            if mode=='permutation' or copies<=4:
                assert item['field']['status']=='checked'
            else:
                assert (item['field']['status'],item['field']['stage'])==('budget','recover_selectors')
            rows.append(item)
    return rows


def dependent_middle_triple(row,field):
    a,eta,z = row
    return [a,field[0][5][eta],eta,z]


def joined_cases(field,*,expand=dependent_middle_triple,score=compare,seed_base=95904,
                 selected_width=3,cancel_columns=()):
    # The default chart stores three arbitrary K-vectors and reconstructs d10 = 5 eta.
    # All other coefficients and the phase can vary independently on each leaf.
    rows = []
    for copies in (2,8,32):
        rng = Random(seed_base+copies)
        count = 4*selected_width+(2*copies-4)*10
        width = 64+6*count
        leaves = [rng.getrandbits(width) for _ in range(127)]
        if cancel_columns:
            # Construct a fixture with unrestricted leaves and named columns zero at its root.
            mask = sum(63 << (64+6*(axis*selected_width+i)) for axis in range(4) for i in cancel_columns)
            middle = 0
            for leaf in leaves:
                middle ^= leaf & mask
            leaves[-1] ^= middle
        def fold(lo,hi,balanced):
            if hi-lo==1:
                return leaves[lo],0,1
            mid = (lo+hi)//2 if balanced else hi-1
            a,da,pa = fold(lo,mid,balanced)
            b,db,pb = fold(mid,hi,balanced)
            return a^b,1+max(da,db),max(pa,1+pb,2)
        roots = [fold(0,len(leaves),shape) for shape in (True,False)]
        root = roots[0][0]
        assert roots[1][0]==root
        offset,sides = 64,[]
        for axis in range(2*copies):
            size = selected_width if axis<4 else 10
            row = [(root >> (offset+6*i)) & 63 for i in range(size)]
            offset += 6*size
            if axis<4:
                row = expand(row,field)
            sides.append(paired.prev.field_values(SUPPORT if axis<4 else prior.prior.EXPONENTS,row,field))
        assert offset==width
        values = [sum(v[t] << (6*i) for i,v in enumerate(sides)) for t in range(64)]
        fit = score(root & ((1 << 64)-1),values,copies,field)
        words = (width+63)//64
        expanded = count+4*(4-selected_width)
        decode = 64**2*6*8+count*(18+words)+expanded*64*12+4*32+64*(8+2*copies*(8+words))
        live = (127+3)*words+2*64**2+3*64+144*copies+2*expanded+128*(1+(12*copies+63)//64)+1024
        trees = []
        for _,depth,peak in roots:
            work = decode+126*(words+12)+127*6
            join_peak = (127+peak)*words+8*(depth+1)
            trees.append(dict(depth=depth,additions=126,join_peak_words=join_peak,total_work=work+fit['work'],
                              previous_work=work+fit['previous']['work'],peak_words_upper=max(join_peak,live+fit['peak_words'])))
        rows.append(dict(pairs=copies,seed=seed_base+copies,payload_bits=width,root_expansion_work=decode,trees=trees,fit=fit))
    return rows


def measure():
    field = previous.prior.field_arithmetic()
    return dict(partition=partition(field),retention_states=retention_states(field),
                projective_orientations=projective_orientations(field),sharp_orientations=sharp_orientations(field),
                mixed_trials=mixed_trials(field),
                syndrome_sweep=syndrome_sweep(field),unshifted_panel=unshifted_panel(field),
                boundaries=boundaries(field),physical=physical_cases(field),wider_sources=wider_sources(field),
                joined=joined_cases(field))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run the certificate with assertions enabled.')
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    path = parser.parse_args().destination
    result = measure()
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
