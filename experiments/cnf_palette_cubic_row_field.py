"""Construct two field-pair corrections when all intrinsic terms are t² times a linear map."""
from . import cnf_palette_cubic_six_selector_field as six
from . import cnf_palette_field_products as products


def lift(word, base, slots, tables, checks, meter):
    """The caller has checked support in {6,10,18,34} and full binary cubic rank 18."""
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
    delta = [a^b for a,b in zip(linear,seed.slope_basis)]
    def current_points():
        return [a^b for a,b in zip(data,expand(delta))]
    def syndrome(v):
        value = 0
        for bit in six.core.set_bits(v):
            value ^= checks[bit.bit_length()-1]
        meter.visit('project_cubic_row_syndrome',12+12*v.bit_count())
        return value

    # Against one coordinate change c*t^e, only its paired coordinate
    # contributes. Columns on different coordinates can be added modulo
    # selector quadratics when e=2.
    for exponent in (4,2):
        points = current_points()
        before = word^origin^signs(points)
        def changes(axis):
            partner_shift = 6*(axis^1)
            entries = []
            for t,point in enumerate(points[1:],1):
                v = (point >> partner_shift) & 63
                if v:
                    entries.append((t,logs[v]+(exponent-1)*logs[t]))
            meter.visit('build_cubic_row_changes',64*(16+6*16))
            return [sum(trace[powers[(k+u)%63]] << t for t,k in entries) for u in range(6)]
        if exponent==4:
            wanted = syndrome(before)
            if not wanted:
                continue
            # Any axis with nonzero opposite d_18 sweeps the entire F4
            # syndrome. Keeping to one axis makes this correction linear.
            for axis in range(4):
                image = [syndrome(v) for v in changes(axis)]
                if any(image):
                    selected = [(axis,u) for u in solve_linear(wanted,image)]
                    break
            else:
                raise AssertionError('full cubic rank had no exponent-21 correction')
        else:
            generators = [v for axis in range(4) for v in changes(axis)]
            selected = [divmod(k,6) for k in solve_linear(before,generators,allow_quadratic=True)]
        for axis,u in selected:
            for j in range(6):
                delta[j] ^= powers[(u+j*exponent)%63] << (6*axis)
    selector = word^origin^signs(current_points())
    # Cross terms between low changes are selector quadratics. Recover and
    # check the actual selector after applying all the changes together.
    solve_linear(selector,(),allow_quadratic=True)
    return selector,tuple(physical(c) for c in delta),'cubic_row',1
