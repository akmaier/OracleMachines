"""Lift reachable six-selector sign targets with a bounded number of physical field pairs."""
from fractions import Fraction

from . import cnf_palette_cubic_six_selector_field as six
from . import cnf_palette_low_field_characters as low_characters
from . import cnf_palette_cubic_row_field as cubic_row


def polar_character_counts(q):
    """Field ranks 0 through 4 of the dual clean trace-product matrices at six selectors."""
    return (1,q**3,(q**3-1)*(q**2+1),q**3*(q**3-1),(q**3-1)*(q**3-q**2))


def failure_bound(copies, syndrome_rank=5):
    return sum(Fraction(count << syndrome_rank,64**(copies*rank))
               for rank,count in enumerate(polar_character_counts(64)) if rank)


def free_slopes(phase, fixed_values, slots, tables, meter, extra_columns=()):
    """Solve the selector quadratic and every partner slope for fixed field values."""
    logs,powers,trace = tables
    rows,definitions = {},[]
    def add(word,definition):
        remainder,used = six.reduce_word(word,rows,meter)
        if remainder:
            rows[remainder.bit_length()-1] = remainder,used^(1 << len(definitions))
            definitions.append(definition)
    for mask in range(1,64):
        if mask.bit_count()<=2:
            add(six.truth((mask,)),('selector',mask))
    for word,slope in extra_columns:
        add(word,('extra',slope))
    coordinates = [six.truth((1 << j,)) for j in range(6)]
    meter.visit('build_paired_selector_columns',27*64*8)
    for slot,values in zip(slots,fixed_values):
        quotient = [0]+[powers[(logs[v]-logs[t])%63] if v else 0 for t,v in enumerate(values[1:],1)]
        for u in range(6):
            word = sum(trace[powers[(logs[v]+u)%63]] << t for t,v in enumerate(quotient) if v)
            for j,coordinate in enumerate(coordinates):
                add(word & coordinate,(j,(1 << u) << (6*slot)))
        meter.visit('build_paired_field_columns',64*(6*20+18)+36*12)
    constant = ((1 << 64)-1) if phase & 1 else 0
    remainder,choice = six.reduce_word(phase^constant,rows,meter)
    if remainder:
        return None
    terms,slopes = [],[0]*6
    for bit in six.core.set_bits(choice):
        j,value = definitions[bit.bit_length()-1]
        if j=='selector':
            terms.append(value)
        elif j=='extra':
            slopes = [a^b for a,b in zip(slopes,value)]
        else:
            slopes[j] ^= value
    meter.visit('decode_paired_field_solution',64*(8+len(terms)*8)+24*len(definitions))
    return six.truth(terms)^constant,slopes


def select_slots(defects,copies,meter,*,allow_two=False,prefer_three=False):
    """Return oriented physical slots and the occupied-coordinate mask for accounting."""
    packed_words = (12*copies+63)//64
    meter.visit('locate_field_fiber_slots',(64+copies)*(12+2*packed_words))
    occupied = 0
    for point in defects:
        occupied |= point
    single,double = [],[]
    for i in range(copies):
        x,y = (occupied >> (12*i)) & 63,(occupied >> (12*i+6)) & 63
        if x and y:
            if len(double)<4:
                double.append(2*i)
        else:
            single.append(2*i+int(bool(y)))
            if len(single)==3:
                return single,occupied
    available = copies>=3 or (allow_two and copies==2)
    count = 3 if prefer_three else 4
    return ((single+double)[:count] if available else []),occupied


def lift(word, base, slots, tables, checks, meter, *, draw_bits=None, free_low=False, syndrome_rank=5,
         four_columns=False, classified_only=False, cubic_quotient=False, rotated_row=False, trace_seed=False, outer_row=False):
    """Return delta slopes from a feasible syndrome assignment; word has zero syndrome.

    Three one-sided pairs use the core plane. For mixed quadratic defects,
    free_low enables joint low slopes on three pairs or a certified two-pair
    chart. Four pairs support arbitrary defects. Uniform draw_bits(d) selects
    independent candidates; the default replays a permutation.
    """
    logs,powers,trace = tables
    n = len(slots)
    if n not in (3,4) and not (free_low and n==2):
        raise ValueError('expected two to four selected pairs')
    meter.reserve(2600+100*n+12*(1+max(slots)//10))
    left = [[(point >> (6*s)) & 63 for point in base] for s in slots]
    right = [[(point >> (6*(s^1))) & 63 for point in base] for s in slots]
    def mul(a,b):
        return powers[(logs[a]+logs[b])%63] if a and b else 0
    def project(signs):
        result = 0
        for bit in six.core.set_bits(signs):
            result ^= checks[bit.bit_length()-1]
        meter.visit('project_fiber_generator',8+12*signs.bit_count())
        return result
    def trace_product(a,b):
        meter.visit('evaluate_fiber_signs',64*24)
        return sum(trace[powers[(logs[x]+logs[y]-logs[t])%63]] << t
                   for t,(x,y) in enumerate(zip(a,b)) if x and y)
    def project_partner(values,j):
        quotient = [None if not v else (logs[v]+((1 << j)-1)*logs[t])%63 for t,v in enumerate(values)]
        meter.visit('build_fiber_syndromes',64*(16+6*16))
        return [project(sum(trace[powers[(e+u)%63]] << t for t,e in enumerate(quotient) if e is not None))
                for u in range(6)]
    def insert(rows,sy,mask):
        sy,used = six.reduce_word(sy,rows,meter)
        mask ^= used
        if sy:
            rows[sy.bit_length()-1] = sy,mask
        return sy,mask
    extra_columns = []
    probe_only = False
    independent = False
    if free_low:
        meter.reserve(800+n*100+12*(1+max(slots)//10))
        classify = n==2 and (four_columns or cubic_quotient or rotated_row or trace_seed or outer_row)
        proof = low_characters.certificate(base,slots,tables,meter,syndrome_rank=syndrome_rank,
                                           classify_support=classify,include_rotation=(rotated_row or trace_seed) and n==2,
                                           include_trace=trace_seed and n==2,include_outer=outer_row and n==2)
        if proof is None:
            return None
        if classify:
            if set(proof['intrinsic_support'])<={6,10,18,34}:
                missing = 18-proof['cubic_rank']
                if not missing or ((cubic_quotient or rotated_row or trace_seed) and proof['rank_without_diagonal']==12):
                    return cubic_row.lift(word,base,slots,tables,checks,meter,missing=missing,
                                          syndrome_column=proof['exponent_18_column'])
                if 'outer_columns' in proof:
                    return cubic_row.lift(word,base,slots,tables,checks,meter,outer_columns=proof['outer_columns'])
                if 'trace_columns' in proof:
                    return cubic_row.lift(word,base,slots,tables,checks,meter,missing=12-proof['cubic_rank'],
                                          trace_columns=proof['trace_columns'])
                if 'rotation_columns' in proof:
                    return cubic_row.lift(word,base,slots,tables,checks,meter,missing=12-proof['cubic_rank'],
                                          syndrome_column=proof['exponent_18_column'],
                                          rotation_columns=proof['rotation_columns'])
            independent = proof['four_independent']
            if classified_only and not independent:
                return None
        probe_only = n==2 and not independent and proof['joint_bias_bound']>=1
        slots = list(slots)
        for i in range(n):
            if (proof['slot_flips'] >> i)&1:
                slots[i] ^= 1
                left[i],right[i] = right[i],left[i]
        # A low right increment c*t^2 times a free left slope divided by t
        # is a selector quadratic. Restore this cross term after linearization.
        for i,s in enumerate(slots):
            for u in range(6):
                values = [powers[(u+2*logs[t])%63] if t else 0 for t in range(64)]
                packed = tuple(values[1 << j] << (6*(s^1)) for j in range(6))
                extra_columns.append((trace_product(left[i],values),packed))
        meter.visit('build_free_low_right_slopes',len(extra_columns)*64*20)
    def realize(coefficients,absolute):
        rhs = word
        packed = [0]*6
        fixed_values = []
        for i,s in enumerate(slots):
            vals = []
            for axis in (1,2,4,8,16,32):
                v = 0
                for j,c in enumerate(coefficients[i]):
                    if c:
                        v ^= powers[(logs[c]+(1 << j)*logs[axis])%63]
                vals.append(v)
            full = [0]
            for v in vals:
                full.extend([w^v for w in full])
            delta = [v^w for v,w in zip(full,right[i])] if absolute else full
            fixed_values.append(full if absolute else [v^w for v,w in zip(full,right[i])])
            rhs ^= trace_product(left[i],delta)
            for j in range(6):
                packed[j] |= delta[1 << j] << (6*(s^1))
        meter.visit('build_fiber_slope_values',n*(64*14+36*20))
        fit = free_slopes(rhs,fixed_values,slots,tables,meter,extra_columns)
        if fit is None:
            return None
        selector,partners = fit
        if extra_columns:
            points = [0]
            for col in partners:
                points.extend([v^col for v in points])
            for s in slots:
                a = [(v >> (6*s)) & 63 for v in points]
                b = [(v >> (6*(s^1))) & 63 for v in points]
                selector ^= trace_product(a,b)
            meter.visit('restore_low_cross_quadratic',64*(12+16*n))
        return selector,tuple(a^b for a,b in zip(packed,partners))

    if n==3 and not free_low:
        target = word
        for a,b in zip(left,right):
            target ^= trace_product(a,b)
        wanted = project(target)
        generators = [[project_partner(v,j) for j in range(6)] for v in left]
        # At most 31 nonzero dual syndrome functionals can exclude a core plane.
        for z in range(32):
            rows,sy_columns = {},[]
            for i in range(3):
                for j in (0,1,2,4,5):
                    for u,sy in enumerate(generators[i][j]):
                        if j==2:
                            coeff = mul(z,1 << u)
                            for bit in six.core.set_bits(coeff):
                                sy ^= generators[i][3][bit.bit_length()-1]
                        insert(rows,sy,1 << len(sy_columns))
                        sy_columns.append(sy)
            remainder,choice = six.reduce_word(wanted,rows,meter)
            if not remainder:
                break
        else:
            raise AssertionError('no core plane preserved the reachable syndrome')
        coeffs = [[0]*6 for _ in slots]
        free = (0,1,2,4,5)
        for bit in six.core.set_bits(choice):
            index,u = divmod(bit.bit_length()-1,6)
            i,j = divmod(index,5)
            coeffs[i][free[j]] ^= 1 << u
        # The three columns at 4,16,32 must be independent over the field.
        # A nonzero scalar along a fresh physical axis can preserve all five bits.
        span = {}
        def reduce_field(column):
            v = list(column)
            for i,row in sorted(span.items()):
                c = v[i]
                if c:
                    v = [a^mul(c,b) for a,b in zip(v,row)]
            meter.visit('reduce_fiber_field_column',180)
            return v
        for j in (2,4,5):
            residual = reduce_field([row[j] for row in coeffs])
            if not any(residual):
                i = next(i for i in range(3) if i not in span)
                null = {}
                start = 6*(5*i+free.index(j))
                for u,sy in enumerate(sy_columns[start:start+6]):
                    rem,change = insert(null,sy,1 << u)
                    if not rem:
                        break
                else:
                    raise AssertionError('six field bits inject into five syndrome bits')
                coeffs[i][j] ^= change
                residual = reduce_field([row[j] for row in coeffs])
            pivot = next(i for i,v in enumerate(residual) if v)
            inverse = powers[-logs[residual[pivot]]%63]
            span[pivot] = [mul(inverse,v) for v in residual]
        for row in coeffs:
            row[3] = mul(z,row[2])
        fit = realize(coeffs,True)
        if fit is None:
            raise AssertionError('independent columns on the core plane failed to span the clean code')
        return fit[0],fit[1],'core_plane',z+1

    # Keep the established solution on every other pair. A right perturbation
    # only has to preserve its syndrome modulo the free left syndrome image.
    left_image = {}
    for signs,_ in extra_columns:
        insert(left_image,project(signs),0)
    for v in right:
        for j in range(6):
            for sy in project_partner(v,j):
                insert(left_image,sy,0)
    pivots,kernel = {},[]
    for i,v in enumerate(left):
        for j in range(2,6):
            for u,sy in enumerate(project_partner(v,j)):
                reduced,_ = six.reduce_word(sy,left_image,meter)
                index = 6*(4*i+j-2)+u
                rem,comb = insert(pivots,reduced,1 << index)
                if not rem:
                    kernel.append(comb)
    dimension = len(kernel)
    if dimension<24*n-5:
        raise AssertionError('fiber lost more than five binary dimensions')
    mask = (1 << dimension)-1
    # An odd stride visits each binary index once. Uniform independent draws
    # have a separate expected-trial bound; the replay order is deterministic.
    stride = 0x9E3779B97F4A7C15D1B54A33
    attempt = 0
    while draw_bits is not None or attempt<=mask:
        key = draw_bits(dimension) if draw_bits is not None else (attempt*stride)&mask
        encoded = 0
        for bit in six.core.set_bits(key):
            encoded ^= kernel[bit.bit_length()-1]
        coeffs = [[0,0]+[(encoded >> (6*(4*i+j))) & 63 for j in range(4)] for i in range(n)]
        meter.visit('specialize_fiber_kernel',180+12*dimension)
        fit = realize(coeffs,False)
        attempt += 1
        if fit is not None:
            method = 'low_fiber_probe' if probe_only else ('low_fiber' if free_low else 'mixed_fiber')
            return fit[0],fit[1],'four_column_fiber' if independent else method,attempt
        # Keep a bounded replay on unproved two-pair profiles. The mixed
        # (6,10,18,34) historical regression reaches its optimum on trial five.
        # A larger chart also has a fallback when a two-pair shortcut is slow.
        if (probe_only or classified_only) and attempt==8:
            return None
    raise AssertionError('exhausted a fiber with positive certified density')
