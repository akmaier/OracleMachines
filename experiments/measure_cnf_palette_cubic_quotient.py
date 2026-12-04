"""Replay two-pair cubic quotient completion, its scalar catalog and its boundary."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from random import Random

from . import cnf_palette_cubic_row_field as cubic
from . import measure_cnf_palette_four_independent_field as prior

prev = prior.prev
SUPPORT = (6,10,18,34)


def trace_word(e,c,field):
    table,powers,trace,_ = field
    return sum(trace[table[c][r[e]]] << t for t,r in enumerate(powers))


def coefficient(word,e,field):
    _,powers,_,inverse = field
    normalized = word^((1 << 64)-1) if word&1 else word
    value = 0
    for t in range(1,64):
        if (normalized >> t)&1:
            value ^= powers[inverse[t]][e]
    return value


def compare(phase,values,copies,field):
    g,distance = prev.original_distance(values,phase,copies,field)
    old = prev.paired.native(phase,values,copies,field,strategy='four_columns')
    fit = prev.paired.native(phase,values,copies,field,strategy='cubic_quotient')
    if old['status']=='checked':
        assert len(old['missed_labels'])==distance
    assert fit['method']=='cubic_quotient' and fit['attempts']==1 and len(fit['missed_labels'])==distance
    return dict(phase=phase,syndrome_rank=g,minimum_misses=distance,fit=fit,
                previous={k:v for k,v in old.items() if k not in ('slope_basis','selector')})


def translated(values,rng,field):
    data = list(values)
    changes = []
    for axis in range(4):
        a,b = ([rng.randrange(64) for _ in range(6)] for _ in range(2))
        changes.append((a,b))
        linear,section = map(prev.paired.codes.binary_sums,(a,b))
        for t in range(64):
            data[t] ^= (linear[t]^field[0][t][section[t]]) << (6*axis)
    return data,changes


def scalar_relations(field):
    """Both values of the missing bit for all 63 scalars, under fresh physical field mixes."""
    table,_,trace,_ = field
    rng = Random(95801)
    rows = []
    for lam in range(1,64):
        matrix = prior.full_matrix(rng,field)
        for row in matrix:
            row[3] = table[lam][row[0]]
        values,changes = translated(prior.mixed_values(SUPPORT,matrix,field),rng,field)
        phase = rng.getrandbits(64)
        gamma = next(v for v in range(1,64) if trace[table[table[lam][lam]][v]])
        flip = trace_word(7,gamma,field)
        assert coefficient(flip,7,field)==gamma
        assert prev.get_certificate(values,2,2)['cubic_rank']==17
        tests = [compare(w,values,2,field) for w in (phase,phase^flip)]
        assert tests[0]['minimum_misses']==tests[1]['minimum_misses']
        rows.append(dict(scalar=lam,matrix=matrix,linear_and_section=changes,
                         missing_bit_character=table[lam][lam],toggle=gamma,tests=tests))
    return rows


def general_profiles(field):
    rng = Random(95802)
    table=field[0]
    rows = []
    for index in range(96):
        matrix = prior.full_matrix(rng,field)
        coefficients = [rng.randrange(64) for _ in range(4)]
        lam = rng.randrange(1,64)
        for row in matrix:
            if index%2:
                row[3] = table[lam][row[0]]^table[coefficients[2]][row[1]]^table[coefficients[3]][row[2]]
            else:
                row[0] = table[coefficients[0]][row[1]]^table[coefficients[1]][row[2]]
                row[3] = table[coefficients[2]][row[1]]^table[coefficients[3]][row[2]]
        values,changes = translated(prior.mixed_values(SUPPORT,matrix,field),rng,field)
        rank = prev.get_certificate(values,2,2)['cubic_rank']
        assert rank==(17 if index%2 else 12)
        rows.append(dict(mixing=matrix,linear_and_section=changes,low_rank=rank,
                         **compare(rng.getrandbits(64),values,2,field)))
    return rows


def partition(field):
    table,powers,_,_ = field
    q = 64
    lines = (q**4-1)*(q**4-q)
    lifts = q**4
    projected = {0:(q*q-1)*(q*q-q)+2*(q*q-1),1:(q*q-1)*(q-1),6:1}
    totals = {h:n*lifts*lines for h,n in projected.items()}
    assert sum(totals.values())==lines*q**8
    # Replay every ordered-pair orbit in the two-dimensional quotient.
    zero,first,second = (0,0),(1,0),(0,1)
    pairs = [(zero,zero,1),(first,zero,q*q-1),(zero,first,q*q-1),
             (first,second,(q*q-1)*(q*q-q))]
    pairs.extend((first,(lam,0),q*q-1) for lam in range(1,64))
    observed = Counter()
    orbits = []
    for left,right,weight in pairs:
        kernel = [x for x in range(64) if all(table[a][x]==table[b][powers[x][32]]
                                               for a,b in zip(left,right))]
        missing = len(kernel).bit_length()-1
        assert len(kernel)==1 << missing
        observed[missing] += weight
        orbits.append(dict(outer_columns=(left,right),ordered_pairs=weight,missing=missing,kernel=kernel))
    assert observed==projected
    return dict(independent_middle_columns=lines,projection_lifts=lifts,checked_orbits=orbits,
                ordered_projection_counts=projected,ordered_field_profiles_by_missing_bits=totals,
                total=sum(totals.values()))


def recognition_states(field):
    """Distinguish named two-column rank predicates under common future field additions."""
    rng = Random(95805)
    mask = (1 << 48)-1
    def unpack(state):
        return [[(state >> (6*(2*i+j))) & 63 for j in range(2)] for i in range(4)]
    def recognized(state,blocks):
        return any(prev.previous.field_rank(unpack(state >> (48*i)),field[0],field[3])==2 for i in range(blocks))
    rows = []
    for blocks in (1,2,4,8,16):
        same = 0
        for trial in range(64):
            a = rng.getrandbits(48*blocks)
            if trial%2:
                b = a^(rng.randrange(1,64) << (48*(blocks-1)+6*(trial//2%8)))
            else:
                b = rng.getrandbits(48*blocks)
            diff = a^b
            entry = ((diff & -diff).bit_length()-1)//6
            block,pos = divmod(entry,8)
            pivot,col = divmod(pos,2)
            delta = unpack(diff >> (48*block))
            # The other column is a unit vector outside the nonzero pivot row.
            target = sum(delta[i][col] << (6*(2*i+col)) for i in range(4))
            target |= 1 << (6*(2*((pivot+1)%4)+1-col))
            shift = 48*block
            update = (a & ~(mask << shift)) | ((((b >> shift) & mask)^target) << shift)
            same += recognized(a,blocks)==recognized(b,blocks)
            assert not recognized(a^update,blocks) and recognized(b^update,blocks)
        rows.append(dict(blocks=blocks,necessary_and_sufficient_bits=48*blocks,
                         distinguishable_states_power_of_two=48*blocks,tested=64,same_before=same,
                         example=dict(first=hex(a),second=hex(b),continuation=hex(update))))
    return rows


def syndrome_sweep(field):
    """Sweep all 32 absolute syndromes using five independent label perturbations at each codimension."""
    rng = Random(95806)
    powers,inverse = field[1],field[3]
    checks = []
    labels = []
    for t in range(1,64):
        syndrome = powers[inverse[t]][21] | (powers[inverse[t]][27] << 6)
        if prev.low.binary_rank(checks+[syndrome])>len(checks):
            checks.append(syndrome)
            labels.append(1 << t)
    assert len(labels)==5
    output = []
    for h in (1,6):
        matrix = prior.full_matrix(rng,field)
        for row in matrix:
            if h==6:
                row[0] = row[1]^row[2]
            row[3] = field[0][31][row[0]]^row[1]
        values,changes = translated(prior.mixed_values(SUPPORT,matrix,field),rng,field)
        fixed = prior.product_signs(values,field)^trace_word(23,47,field)^trace_word(31,29,field)
        tests = [compare(fixed^error,values,2,field) for error in prev.paired.codes.binary_sums(labels)]
        assert Counter(t['minimum_misses'] for t in tests)=={0:4,1:28}
        output.append(dict(missing=h,matrix=matrix,linear_and_section=changes,
                           syndrome_basis_labels=[m.bit_length()-1 for m in labels],tests=tests))
    return output


def sharp_catalog(field):
    """Every scalar is the sole full-rank completion on some input of the canonical plane."""
    table,powers,_,inverse = field
    tables = prev.prior.six.field_tables(prev.paired.meter())
    rows = []
    for wanted in range(64):
        alpha = inverse[wanted] if wanted else 1
        matrix = [[0,1],[0,1],[1,0],[0,alpha]]
        values = prior.mixed_values((10,18),matrix,field)
        phase = prior.product_signs(values,field)^(trace_word(21,1,field) if wanted else 0)
        # Directly interpolate the physical changes on each binary basis input b
        # for every a. This replay never uses the production plane or its gradients.
        def signs(a,b):
            qb = table[inverse[alpha]][b]
            v = ((1 if wanted else 0)^table[alpha][a]^qb,qb,a,0)
            changed = [point^sum(table[c][powers[t][4]] << (6*i) for i,c in enumerate(v))
                       for t,point in enumerate(values)]
            return prior.product_signs(changed,field)
        good = []
        ranks = Counter()
        for a in range(64):
            base = signs(a,0)
            cols = [coefficient(base^signs(a,b),7,field) for b in (1,2,4,8,16,32)]
            rank = prev.low.binary_rank(cols)
            ranks[rank] += 1
            if rank==6:
                good.append(a)
            if a==0:
                selected = cubic.plane_scalar((1,2,4,8,16,32),cols,6,tables,prev.paired.meter())
        assert good==[wanted] and selected==wanted and ranks=={5:63,6:1}
        row = compare(phase,values,2,field)
        rows.append(dict(required_scalar=wanted,parameter_alpha=alpha,mixing=matrix,
                         physical_rank_histogram=dict(ranks),full_rank_scalars=good,
                         ascending_full_rank_specializations=wanted+1,**row))
    return rows


def boundary(field):
    # With d_10=d_34=0, zero high seed and zero affine offset, the t^2
    # and t^4 changes can never generate orbit 11. An unrestricted fit can.
    matrix = [[1,0],[0,0],[0,1],[0,0]]
    values = prior.mixed_values((6,18),matrix,field)
    phase = trace_word(11,1,field)
    assert coefficient(phase,11,field)==1
    # Exhaust every interaction monomial's six field basis coefficients.
    exponents = sorted({e+j-1 for e in (6,18) for j in (2,4)}|{i+j-1 for i in (2,4) for j in (2,4)})
    assert all(not coefficient(trace_word(e,b,field),11,field)
               for e in exponents for b in (1,2,4,8,16,32))
    g,distance = prev.original_distance(values,phase,2,field)
    fit = prev.paired.native(phase,values,2,field,strategy='cubic_quotient')
    assert fit['status']=='checked' and len(fit['missed_labels'])==distance==0
    return dict(mixing=matrix,exponents=(6,18),phase=phase,syndrome_rank=g,minimum_misses=distance,
                fixed_seed_generated_exponents=exponents,missing_coefficient=1,unrestricted_fit=fit)


def middle_dependency_seed_control(field):
    """Two high seeds on one rank-three four-column input have different attainable cubic images."""
    table,powers,trace,_ = field
    matrix = [[0,0,0,1],[1,0,0,0],[0,1,1,0],[0,0,0,0]]
    values = prior.mixed_values(SUPPORT,matrix,field)
    zero = [0]*64
    bad_seed = [r[8] for r in powers]  # t^8 on axis zero
    gamma = next(c for c in range(64) if trace[c])
    def add(a,b):
        return [v^w for v,w in zip(a,b)]
    phase = prior.product_signs(add(values,bad_seed),field)^trace_word(11,gamma,field)
    assert prev.original_distance(values,phase,2,field)==(2,0)
    run = prev.paired.meter()
    def slopes(exponent):
        return [[table[c][r[exponent]] << (6*i) for r in powers] for i in range(4) for c in (1,2,4,8,16,32)]
    low,high = slopes(2),slopes(4)
    rows = []
    for name,seed in (('axis_zero_t8',bad_seed),('zero',zero)):
        points = add(values,seed)
        origin = prior.product_signs(points,field)
        def changes(start,columns):
            base = prior.product_signs(start,field)
            return [base^prior.product_signs(add(start,v),field) for v in columns]
        low_words = changes(points,low)
        low_rows = cubic.column_basis(low_words,run,allow_quadratic=True)
        # All nonlinear interactions among power-2 and power-4 changes
        # can be corrected by the low system (t^7) or by selectors (t^3,t^5).
        assert all(not prev.prior.six.reduce_word(trace_word(e,b,field),low_rows,run)[0]
                   for e in (3,5,7) for b in (1,2,4,8,16,32))
        full = cubic.column_basis(low_words+changes(points,high),run,allow_quadratic=True)
        remainder,choice = prev.prior.six.reduce_word(phase^origin,full,run)
        row = dict(seed=name,full_binary_rank=len(full),reachable=not remainder)
        if not remainder:
            added = list(seed)
            for i,column in enumerate(high):
                if (choice >> (24+i))&1:
                    added = add(added,column)
            points = add(values,added)
            low_rows = cubic.column_basis(changes(points,low),run,allow_quadratic=True)
            rest,chosen = prev.prior.six.reduce_word(phase^prior.product_signs(points,field),low_rows,run)
            assert not rest
            for i,column in enumerate(low):
                if (chosen >> i)&1:
                    added = add(added,column)
            selector = phase^prior.product_signs(add(values,added),field)
            assert not prev.prior.six.reduce_word(selector,cubic.column_basis((),run,allow_quadratic=True),run)[0]
            slope_basis = [added[1 << j] for j in range(6)]
            assert list(prev.paired.codes.binary_sums(slope_basis))==added
            row.update(selector=selector,slope_basis=slope_basis)
        rows.append(row)
    assert [(r['full_binary_rank'],r['reachable']) for r in rows]==[(41,False),(42,True)]
    return dict(mixing=matrix,support=SUPPORT,phase=phase,trace_one_toggle=gamma,seeds=rows)


def physical_cases(field):
    rows = []
    rng = Random(95803)
    for missing,mode in ((1,'permutation'),(1,'linear'),(6,'linear')):
        matrix = prior.full_matrix(rng,field)
        for row in matrix:
            if missing==6:
                row[0]=row[1]^row[2]
            row[3] = field[0][5][row[0]]^row[1]
        values = prior.mixed_values(SUPPORT,matrix,field)
        phase = trace_word(21,1,field)
        _,distance = prev.original_distance(values,phase,2,field)
        terms = set()
        for axis,row in enumerate(matrix):
            for e,c in zip(SUPPORT,row):
                if c:
                    terms.symmetric_difference_update(prev.prior.prior.refinement_terms(2,e,c,axis))
        options = dict(extra_terms=terms,expected_misses=distance)
        item = prev.prior.prior.physical(2,21,mode,95803,**options,compare=True,joint_slopes='cubic_quotient')
        old = prev.prior.prior.physical(2,21,mode,95803,**options,joint_slopes='four_columns')
        assert item['field']['status']=='checked' and item['field']['prescribed_method']=='cubic_quotient'
        rows.append(dict(missing=missing,matrix=matrix,**item,previous=old['field']))
    return rows


def joined_cases(field):
    """Keep the original named additive interface and omit redundant column coefficients."""
    rows = []
    for copies in (2,8,32):
        for missing in (1,6):
            rng = Random(95804+copies+missing)
            marked = 3 if missing==1 else 2
            count = 4*marked+(2*copies-4)*10
            width = 64+6*count
            leaves = [rng.getrandbits(width) for _ in range(127)]
            def join(lo,hi,balanced):
                if hi-lo==1:
                    return leaves[lo],0,1
                cut = (lo+hi)//2 if balanced else hi-1
                a,da,pa = join(lo,cut,balanced)
                b,db,pb = join(cut,hi,balanced)
                return a^b,1+max(da,db),max(pa,1+pb,2)
            roots = [join(0,len(leaves),b) for b in (True,False)]
            root = roots[0][0]
            assert roots[1][0]==root
            phase = root & ((1 << 64)-1)
            offset = 64
            sides = []
            for axis in range(2*copies):
                size = marked if axis<4 else 10
                row = [(root >> (offset+6*i)) & 63 for i in range(size)]
                offset += 6*size
                if axis<4:
                    if missing==6:
                        row.insert(0,row[0]^row[1])
                    row.append(field[0][5][row[0]])
                    support = SUPPORT
                else:
                    support = prior.EXPONENTS
                sides.append(prev.paired.prev.field_values(support,row,field))
            assert offset==width
            values = [sum(v[t] << (6*i) for i,v in enumerate(sides)) for t in range(64)]
            assert prev.get_certificate([v & ((1 << 24)-1) for v in values],2,2)['cubic_rank']==18-missing
            run = compare(phase,values,copies,field)
            words = (width+63)//64
            expanded = count+4*(4-marked)
            decode = 64**2*6*8 + count*(18+words)+expanded*64*12+4*32+64*(8+2*copies*(8+words))
            live = (127+3)*words+2*64**2+3*64+144*copies+2*expanded+128*(1+(12*copies+63)//64)+1024
            trees = []
            for _,depth,peak in roots:
                work = decode+126*(words+12)+127*6
                join_peak=(127+peak)*words+8*(depth+1)
                trees.append(dict(depth=depth,additions=126,join_peak_words=join_peak,
                                  total_work=work+run['fit']['work'],previous_work=work+run['previous']['work'],
                                  peak_words_upper=max(join_peak,live+run['fit']['peak_words'])))
            rows.append(dict(pairs=copies,selected_pairs=2,seed=95804+copies+missing,missing=missing,
                             retained_bits=width,root_expansion_work=decode,trees=trees,**run))
    return rows


def measure():
    field = prev.prior.field_arithmetic()
    control = prior.dependent_control(field)
    values = prior.mixed_values(SUPPORT,control['mixing'],field)
    return dict(partition=partition(field),recognition_states=recognition_states(field),
                syndrome_sweep=syndrome_sweep(field),saved_decline=compare(control['phase'],values,2,field),
                scalar_relations=scalar_relations(field),general_profiles=general_profiles(field),
                sharp_catalog=sharp_catalog(field),fixed_seed_boundary=boundary(field),
                middle_dependency_seed_control=middle_dependency_seed_control(field),
                physical=physical_cases(field),joined=joined_cases(field))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run the certificate with assertions enabled.')
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    path = parser.parse_args().destination
    result = measure()
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
