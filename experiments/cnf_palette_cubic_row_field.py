"""Construct two field-pair corrections when all intrinsic terms are t² times a linear map."""
from . import cnf_palette_cubic_six_selector_field as six
from . import cnf_palette_field_products as products
from . import cnf_palette_rotated_row as rotated
from . import cnf_palette_trace_seed as trace_seed
from . import cnf_palette_outer_row as outer_row


def column_basis(columns,meter,*,allow_quadratic=False):
    """Eliminate sign words with tags on the slope columns only."""
    rows = {}
    def insert(value,tag):
        value,used = six.reduce_word(value,rows,meter)
        if value:
            rows[value.bit_length()-1] = value,used^tag
    if allow_quadratic:
        for mask in range(64):
            if mask.bit_count()<=2:
                insert(six.truth((mask,)),0)
        meter.visit('build_cubic_row_selector_columns',22*64*8)
    for i,col in enumerate(columns):
        insert(col,1 << i)
    return rows


def plane_scalar(product_cols,right_cols,missing,tables,meter):
    """Select a field multiplier making the second plane direction span the quotient."""
    logs,powers,_ = tables
    product_rows = column_basis(product_cols,meter)
    if len(product_rows)!=missing:
        raise AssertionError('exponent seven failed to span the cubic quotient')
    if missing==1:
        # Either the original nonzero functional works, or H(1*b) supplies it.
        meter.visit('select_one_cubic_bit',20)
        return 0 if any(right_cols) else 1
    if missing!=6:
        raise AssertionError('unexpected kernel dimension for x and its Frobenius conjugate')
    # Here H is an isomorphism. In field coordinates the map on b is L(b)+a*b.
    images = []
    for col in right_cols:
        remainder,value = six.reduce_word(col,product_rows,meter)
        if remainder:
            raise AssertionError('plane direction escaped the clean cubic quotient')
        images.append(value)
    def mul(a,b):
        return powers[(logs[a]+logs[b])%63] if a and b else 0
    # Recognize the frequent case L(b)=k*b²+c*b on a full binary basis.
    # L(2)+2L(1)=(4+2)k. For k nonzero choose c and Frobenius is bijective.
    k = mul(images[1]^mul(2,images[0]),powers[-logs[4^2]%63])
    c = images[0]^k
    meter.visit('recognize_cubic_plane_square',6*64)
    if all(value==(mul(k,powers[2*j%63])^mul(c,1 << j)) for j,value in enumerate(images)):
        meter.visit('select_cubic_plane_square',12)
        return c if k else (c^1)
    # Every nonzero b can forbid exactly L(b)/b. Multiplication by any
    # of the other field scalars gives an injective, hence onto, sum.
    values = [0]
    for v in images:
        values += [w^v for w in values]
    forbidden = 0
    for b,value in enumerate(values[1:],1):
        a = powers[(logs[value]-logs[b])%63] if value else 0
        forbidden |= 1 << a
    available = ((1 << 64)-1)^forbidden
    meter.visit('exclude_cubic_plane_scalars',63*36+64*8)
    return (available & -available).bit_length()-1


def complete_cubic_quotient(before,points,generators,missing,syndrome_column,tables,meter,*,plane=None):
    """Use a symplectic field plane inside the t^4 syndrome kernel to finish the low fit."""
    logs,powers,trace = tables
    meter.reserve(1850)
    def mul(a,b):
        return powers[(logs[a]+logs[b])%63] if a and b else 0
    def scale(v,c):
        return sum(mul((v >> (6*i)) & 63,c) << (6*i) for i in range(4))
    def polar(v,w):
        value = 0
        for i in range(4):
            value ^= mul((v >> (6*i)) & 63,(w >> (6*(i^1))) & 63)
        return value

    # The t^4 syndrome is the relative trace of <d_18,v>. Its field
    # hyperplane contains a nondegenerate plane for the physical polar form.
    if plane is None:
        linear_form = [syndrome_column[i^1] for i in range(4)]
        pivot = next(i for i,c in enumerate(linear_form) if c)
        inverse = powers[-logs[linear_form[pivot]]%63]
        kernel = [(1 << (6*i)) ^ (mul(c,inverse) << (6*pivot)) for i,c in enumerate(linear_form) if i!=pivot]
        left,right = next((v,w) for i,v in enumerate(kernel) for w in kernel[:i] if polar(v,w))
        right = scale(right,powers[-logs[polar(left,right)]%63])
        meter.visit('construct_syndrome_kernel_plane',1100)
    else:
        left,right = plane

    def direction_words(v,scalars):
        # The square term is linear over F2. Under the absolute trace,
        # Tr(c*b²)=Tr(sqrt(c)*b), so all six b columns share the same pass.
        norm = mul(v & 63,(v >> 6) & 63)^mul((v >> 12) & 63,v >> 18)
        entries = []
        for t,point in enumerate(points[1:],1):
            lt = logs[t]
            value = mul(polar(point,v),powers[3*lt%63])
            if norm:
                value ^= powers[(32*(logs[norm]+7*lt))%63]
            if value:
                entries.append((t,logs[value]))
        meter.visit('evaluate_cubic_plane_direction',64*(150+16*len(scalars)))
        return [sum(trace[powers[(k+logs[b])%63]] << t for t,k in entries) for b in scalars]

    low = column_basis(generators,meter,allow_quadratic=True)
    def project(word):
        return six.reduce_word(word,low,meter)[0]
    def combination(cols,bits):
        word = 0
        for bit in six.core.set_bits(bits):
            word ^= cols[bit.bit_length()-1]
        return word
    basis = (1,2,4,8,16,32)
    right_words = direction_words(right,basis)
    product_words = [sum(trace[powers[(i+7*logs[t])%63]] << t for t in range(1,64)) for i in range(6)]
    right_cols = [project(w) for w in right_words]
    product_cols = [project(w) for w in product_words]
    meter.visit('build_cubic_plane_products',6*64*24)
    a = plane_scalar(product_cols,right_cols,missing,tables,meter)
    cols = [col^combination(product_cols,mul(a,c)) for col,c in zip(right_cols,basis)]
    rows = column_basis(cols,meter)
    meter.visit('specialize_cubic_plane',6*96+90)
    left_word = direction_words(left,(a,))[0] if a else 0
    rest,b = six.reduce_word(project(before^left_word),rows,meter)
    if len(rows)!=missing or rest:
        raise AssertionError('selected scalar did not span the cubic quotient')
    v = scale(left,a)^scale(right,b)
    actual_change = left_word^combination(right_words,b)^combination(product_words,mul(a,b))
    rest,chosen = six.reduce_word(before^actual_change,low,meter)
    if rest:
        raise AssertionError('physical power-four change missed its projected target')
    return [scale(v,powers[4*j%63]) for j in range(6)],chosen


def lift(word, base, slots, tables, checks, meter, *, missing=0, syndrome_column=(), rotation_columns=None, trace_columns=None, outer_columns=None):
    """The caller has classified the intrinsic columns on the selected two pairs."""
    logs,powers,trace = tables
    axes = tuple(s for slot in slots for s in (slot,slot^1))
    # Work in four consecutive local coordinates, in the chosen physical pairing.
    def local(point):
        return sum(((point >> (6*s)) & 63) << (6*i) for i,s in enumerate(axes))
    def physical(point):
        return sum(((point >> (6*i)) & 63) << (6*s) for i,s in enumerate(axes))
    def expand(columns):
        values = [0]
        for c in columns:
            values += [v^c for v in values]
        return values
    def mul(a,b):
        return powers[(logs[a]+logs[b])%63] if a and b else 0
    def signs(points):
        word = 0
        for t,point in enumerate(points[1:],1):
            v = mul(point & 63,(point >> 6) & 63) ^ mul((point >> 12) & 63,point >> 18)
            if v:
                word |= trace[powers[(logs[v]-logs[t])%63]] << t
        meter.visit('evaluate_cubic_row_products',64*72)
        return word
    def solve_linear(target,columns,*,allow_quadratic=False):
        rows = column_basis(columns,meter,allow_quadratic=allow_quadratic)
        remainder,choice = six.reduce_word(target,rows,meter)
        if remainder:
            raise AssertionError('reachable cubic-row target was outside its linear image')
        return [i for i in range(len(columns)) if (choice >> i)&1]

    meter.reserve(2400+len(axes)*160)
    data = [local(v) for v in base]
    # Remove the six linearized Fourier terms. The remaining harmless section
    # t*M(t) contributes a selector quadratic against every adjustable slope.
    linear = [0]*6
    for i in range(4):
        for e in (1,2,4,8,16,32):
            coefficient = 0
            for t,point in enumerate(data[1:],1):
                v = (point >> (6*i)) & 63
                if v:
                    coefficient ^= powers[(logs[v]-e*logs[t])%63]
            if coefficient:
                for j in range(6):
                    linear[j] ^= powers[(logs[coefficient]+j*e)%63] << (6*i)
    meter.visit('normalize_cubic_row_slopes',4*6*(64*24+6*16))
    stripped = [a^b for a,b in zip(data,expand(linear))]
    origin = signs(data)
    normalized = word^origin^signs(stripped)
    if normalized & 1:
        normalized ^= (1 << 64)-1
    def syndrome(v):
        value = 0
        for bit in six.core.set_bits(v):
            value ^= checks[bit.bit_length()-1]
        meter.visit('project_cubic_row_syndrome',12+12*v.bit_count())
        return value

    if outer_columns is not None:
        geometry = rotated.SeedGeometry(tables,meter)
        a,z = map(rotated.pack,outer_columns)
        short = syndrome(normalized) & 63
        meter.visit('classify_outer_span',240)
        if not a or not z or not geometry.eliminate(z,a):
            slopes = outer_row.line_slopes(normalized,short,a,z,tables,geometry)
            delta = [v^w for v,w in zip(linear,slopes)]
            selector = word^origin^signs([v^w for v,w in zip(data,expand(delta))])
            solve_linear(selector,(),allow_quadratic=True)
            return selector,tuple(physical(c) for c in delta),'outer_row',1

    # Fix the high layer (orbits 15, 31, 23 and parity) in one clean factorization.
    bottom = ((1 << 64)-2) if normalized.bit_count()%2 else 0
    for e in (15,31,23):
        coefficient = 0
        for bit in six.core.set_bits(normalized):
            coefficient ^= powers[(-e*logs[bit.bit_length()-1])%63]
        if coefficient:
            bottom ^= sum(trace[powers[(logs[coefficient]+e*logs[t])%63]] << t for t in range(1,64))
    meter.visit('extract_cubic_row_high_layer',3*64*36)
    seed = products.minimum_products(bottom,6,tables,meter)
    if seed is None or seed.pairs>2:
        raise AssertionError('clean high layer required more than two pairs')
    seed_columns = seed.slope_basis
    oriented_rank = 0
    plane_column = syndrome_column
    if trace_columns is not None or rotation_columns is not None:
        geometry = rotated.SeedGeometry(tables,meter)
    if outer_columns is not None:
        seed_columns = outer_row.orient(seed,outer_columns,short,geometry)
        method,oriented_rank,combined = 'outer_row',12,0
    elif trace_columns is not None:
        short = syndrome(normalized) & 63
        seed_columns,combined = trace_seed.orient(seed,*trace_columns,short,geometry)
        method,oriented_rank,plane_column = 'trace_seed',6,trace_columns[1]
    elif rotation_columns is not None:
        seed_columns,combined = geometry.orient(seed,*rotation_columns)
        method,oriented_rank = 'rotated_row',8
    delta = [a^b for a,b in zip(linear,seed_columns)]
    def current_points():
        return [a^b for a,b in zip(data,expand(delta))]

    def changes(points,exponent,axis):
        partner_shift = 6*(axis^1)
        entries = []
        for t,point in enumerate(points[1:],1):
            v = (point >> partner_shift) & 63
            if v:
                entries.append((t,logs[v]+(exponent-1)*logs[t]))
        meter.visit('build_cubic_row_changes',64*(16+6*16))
        return [sum(trace[powers[(k+u)%63]] << t for t,k in entries) for u in range(6)]

    # Against one coordinate change c*t^e, only its paired coordinate
    # contributes. Columns on different coordinates can be added modulo
    # selector quadratics when e=2.
    if oriented_rank:
        points = current_points()
        low,high = ([w for axis in range(4) for w in changes(points,e,axis)] for e in (2,4))
        extra = geometry.finish(word^origin^signs(points),points,low,high,missing,
                                plane_column,combined,column_basis,complete_cubic_quotient,
                                expected_rank=oriented_rank)
        delta = [a^b for a,b in zip(delta,extra)]
    else:
        method = 'cubic_quotient' if missing else 'cubic_row'
        for exponent in (4,2):
            points = current_points()
            before = word^origin^signs(points)
            if exponent==4:
                wanted = syndrome(before)
                if not wanted:
                    continue
                # Any axis with nonzero opposite d_18 sweeps the entire F4
                # syndrome. Keeping to one axis makes this correction linear.
                for axis in range(4):
                    image = [syndrome(v) for v in changes(points,exponent,axis)]
                    if any(image):
                        selected = [(axis,u) for u in solve_linear(wanted,image)]
                        break
                else:
                    raise AssertionError('full cubic rank had no exponent-21 correction')
            else:
                generators = [v for axis in range(4) for v in changes(points,exponent,axis)]
                if missing:
                    extra,chosen = complete_cubic_quotient(before,points,generators,missing,syndrome_column,tables,meter)
                    delta = [a^b for a,b in zip(delta,extra)]
                    selected = [divmod(k,6) for k in range(24) if (chosen >> k)&1]
                else:
                    selected = [divmod(k,6) for k in solve_linear(before,generators,allow_quadratic=True)]
            for axis,u in selected:
                for j in range(6):
                    delta[j] ^= powers[(u+j*exponent)%63] << (6*axis)
    selector = word^origin^signs(current_points())
    # Cross terms between low changes are selector quadratics. Recover and
    # check the actual selector after applying all the changes together.
    solve_linear(selector,(),allow_quadratic=True)
    return selector,tuple(physical(c) for c in delta),method,1
