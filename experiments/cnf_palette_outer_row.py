"""Complete two-pair cubic rows supported on the two outer powers, 6 and 34."""
from . import cnf_palette_field_products as products
from . import cnf_palette_trace_seed as seed
from .cnf_palette_rotated_row import pack


def outside_plane(w, first, second, g):
    """Detect a vector outside the plane after eliminating the independent field pivots in order."""
    return bool(g.eliminate(g.eliminate(w,first),g.eliminate(second,first)))


def stabilizing_reflection(v,u,g,width=6):
    """Find an anisotropic w perpendicular to v with <u,w> nonzero, outside span(v,u)."""
    axes = [1 << (width*i) for i in range(4)]
    mate = next(e for e in axes if g.polar(v,e))
    reciprocal = g.inverse(g.polar(v,mate))
    kernel = [e^g.scale(mate,g.mul(g.polar(v,e),reciprocal)) for e in axes if e!=mate]
    x = next(k for k in kernel if g.polar(u,k))
    y = next(k for k in kernel if outside_plane(k,v,u,g))
    d = x
    if not outside_plane(x,v,u,g):
        d = y if g.polar(u,y) else x^y
    # A three-dimensional hyperplane cannot be totally singular.
    directions = kernel+[p^q for i,p in enumerate(kernel) for q in kernel[:i]]
    n = next(k for k in directions if g.norm(k))
    # Two norm roots, one polar root and at most one plane intersection.
    for a in range(5):
        w = d^g.scale(n,a)
        if g.norm(w) and g.polar(u,w) and outside_plane(w,v,u,g):
            return w
    raise AssertionError('five points on the reflection line were excluded')


def orient(clean,columns,short,g):
    """Place V=B16 and, when needed, move U=B8 while keeping V fixed."""
    a,z = columns
    slopes,v = seed.orient(clean,a,z,short,g)
    z = pack(z)
    u = 0
    points = [0]
    for c in slopes:
        points += [p^c for p in points]
    for t,p in enumerate(points[1:],1):
        u ^= g.scale(p,g.powers[-8*g.logs[t]%63])
    g.meter.visit('read_outer_power_eight',64*124)
    g.meter.visit('test_outer_high_plane',480)
    if not g.eliminate(u,v) or outside_plane(u,v,z,g):
        return slopes
    w = stabilizing_reflection(v,u,g)
    inverse_norm = g.inverse(g.norm(w))
    g.meter.visit('construct_outer_reflection',5800)
    return [c^g.scale(w,g.mul(g.polar(c,w),inverse_norm)) for c in slopes]


def line_slopes(normalized,short,a,z,tables,g):
    """Lift collinear outer columns with a top-only or a Pfaffian-zero factor."""
    if not (a or z):
        fit = products.minimum_products(normalized,6,tables,g.meter)
        if fit is None or fit.pairs>2:
            raise AssertionError('a compatible zero-column target needs at most two pairs')
        return fit.slope_basis

    logs,powers,trace = tables
    anchor = a or z
    left,right = seed.frame(seed.unpack_matrix(anchor),g.mul,g.inverse)
    inverse_frame = seed.adjugate(left),seed.adjugate(right)
    shift = 6*((anchor.bit_length()-1)//6)
    ratio = g.mul(z >> shift,g.inverse(anchor >> shift))
    norm = g.norm(anchor)
    root_norm = powers[32*logs[norm]%63] if norm else 0
    values = [0]+[(powers[6*logs[t]%63] if a else 0)^g.mul(ratio,powers[34*logs[t]%63])
                  for t in range(1,64)]
    def cross(c,e):
        return sum(trace[powers[(logs[f]+logs[c]+(e-1)*logs[t])%63]] << t
                   for t,f in enumerate(values) if f and c)
    # Pulling the canonical one-axis problem back through the shear adds this
    # known term. The sqrt(norm)*sqrt(t) shift cancels Tr(norm*x(t)^2/t).
    target = normalized^cross(root_norm,32)
    prescribed = [0]*6
    if short:
        if not a:
            raise AssertionError('a pure power-34 line has zero short syndrome')
        prescribed[4] = short
        target ^= cross(short,16)
        c11 = 0
        for t in range(1,64):
            if (target >> t)&1:
                c11 ^= powers[-11*logs[t]%63]
        prescribed[5] = powers[32*logs[c11]%63] if c11 else 0
    else:
        prescribed[5] = 1
    target ^= cross(prescribed[5],32)
    fit = products.minimum_products(target,6,tables,g.meter,fixed_right=prescribed)
    if fit is None or fit.pairs>2:
        raise AssertionError('the one-axis Pfaffian should vanish')
    out = []
    for j,c in enumerate(fit.slope_basis):
        x,y,z0,t = seed.unpack_matrix(c)
        t ^= g.mul(norm,x)^g.mul(root_norm,powers[32*j%63])
        out.append(seed.pack_matrix(seed.apply((x,y,z0,t),inverse_frame,g.mul)))
    g.meter.visit('reduce_outer_line',64*280+6*340)
    return out
