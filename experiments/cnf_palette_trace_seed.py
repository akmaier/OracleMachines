"""Place a two-pair high coefficient on a prescribed relative-trace fiber."""
from . import cnf_palette_rotated_row as rotated


def multiply_matrix(a,b,mul):
    x,y,z,t = a
    u,v,w,s = b
    return (mul(x,u)^mul(y,w),mul(x,v)^mul(y,s),mul(z,u)^mul(t,w),mul(z,v)^mul(t,s))


def adjugate(a):
    x,y,z,t = a
    return t,y,z,x


def frame(a,mul,inverse):
    """Return determinant-one L,R with L a R = diag(1,det(a)) for a nonzero matrix."""
    x,y,z,t = a
    swap_rows = not (x or y)
    if swap_rows:
        x,y,z,t = z,t,x,y
    swap_cols = not x
    if swap_cols:
        x,y,z,t = y,x,t,z
    u = inverse(x)
    left = (0,u,x,z) if swap_rows else (u,0,z,x)
    shear = mul(u,y)
    right = (0,1,1,shear) if swap_cols else (1,shear,0,1)
    return left,right


def apply(a,transform,mul):
    left,right = transform
    return multiply_matrix(multiply_matrix(left,a,mul),right,mul)


def prescribe(source,anchor,avoid,value,mul,inverse):
    """Return one isometry preserving det, prescribing the polar, and avoiding K*avoid."""
    left,right = frame(anchor,mul,inverse)
    _,y,_,t = apply(avoid,(left,right),mul)
    # In the normalized frame the target is [[0,b],[det(source)/b,value]].
    # Its second column already excludes proportionality if b/value != y/t.
    b = 2 if t and mul(value,y)==t else 1
    x,y,z,t = source
    norm = mul(x,t)^mul(y,z)
    target = apply((0,b,mul(norm,inverse(b)),value),(adjugate(left),adjugate(right)),mul)
    return transport(source,target,mul,inverse)


def transport(source,target,mul,inverse):
    """Transport a nonzero vector to another of the same determinant."""
    src_left,src_right = frame(source,mul,inverse)
    dst_left,dst_right = frame(target,mul,inverse)
    return (multiply_matrix(adjugate(dst_left),src_left,mul),
            multiply_matrix(src_right,adjugate(dst_right),mul))


def relative_trace(a,width,mul):
    total = a
    for _ in range(1,width//2):
        square = mul(a,a)
        a = mul(square,square)
        total ^= a
    return total


def trace_lift(target,width,mul,inverse):
    """A nonzero representative in a polynomial basis over F2, even width >= 4."""
    if not target:
        square = mul(2,2)
        return 2^mul(square,square)
    if (width//2)%2:
        return target
    for i in range(width):
        basis = 1 << i
        c = relative_trace(basis,width,mul)
        if c:
            return mul(basis,mul(target,inverse(c)))
    raise AssertionError('the relative trace vanished on a field basis')


def unpack_matrix(v):
    x,t,y,z = ((v >> (6*i)) & 63 for i in range(4))
    return x,y,z,t


def pack_matrix(a):
    x,y,z,t = a
    return rotated.pack((x,t,y,z))


def orient(seed,d6,d10,short,geometry):
    """Fix orbit 21 and make the power-4 orbit-19 map onto the field."""
    g = geometry
    cols = list(seed.slope_basis)
    values = [0]
    for c in cols:
        values += [v^c for v in values]
    source = 0
    for t,v in enumerate(values[1:],1):
        source ^= g.scale(v,g.powers[-16*g.logs[t]%63])
    g.meter.visit('read_cubic_power_sixteen',64*124)
    if not source:
        if seed.pairs>1:
            raise AssertionError('zero power-16 coefficient consumed the spare pair')
        source = 1 << (12*seed.pairs)
        cols = [c^g.scale(source,g.powers[16*j%63]) for j,c in enumerate(cols)]
        g.meter.visit('add_spare_power_sixteen',6*100)
    anchor = rotated.pack(d6)
    avoid = rotated.pack(d10)
    if not anchor and short:
        raise AssertionError('zero short-syndrome image received an incompatible target')
    value = trace_lift(short,6,g.mul,g.inverse) if anchor else 1
    transform = prescribe(unpack_matrix(source),unpack_matrix(anchor or avoid),unpack_matrix(avoid),
                          value,g.mul,g.inverse)
    g.meter.visit('generate_trace_seed_isometry',2400)
    def move(v):
        return pack_matrix(apply(unpack_matrix(v),transform,g.mul))
    g.meter.visit('apply_trace_seed_isometry',7*340)
    return [move(c) for c in cols],move(source)
