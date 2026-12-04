"""Contract the two ends of a signed mismatch interval in path-exchange coordinates."""
from collections import Counter

from .cnf_cubic_cross_components import _nonzero


def _boundary(left, right, x, y, z, plus, work):
    # Channels 0, +, 2, - store the empty amplitude, the symmetric single,
    # the double and the antisymmetric single. For a single the left-selected
    # amplitude is (+) + (-) and the right-selected amplitude is (+) - (-).
    vertex, other = left[0], right[0]
    u = x if vertex & 2 else y
    s, t = 1-2*(vertex & 1), 1-2*(other & 1)
    boundary = [{0: 2*s*t}, {}, {2*u+z: 2}, {}]
    boundary[1 if s == t else 3][u+plus] = t
    work.charge(10)
    peak = sum(map(len, boundary))
    for vertex, other in zip(left[1:], right[1:]):
        u = x if vertex & 2 else y
        s, t = 1-2*(vertex & 1), 1-2*(other & 1)
        even, odd = (1, 3) if s == t else (3, 1)
        transitions = (
            ((0, 0, s*t), (even, u, t), (2, 2*u, 1)),
            ((0, 0, 2*s*t), (even, u+plus, t), (2, 2*u+z, 2)),
            ((0, 0, s*t), (even, u+z, t), (2, 2*(u+z), 1)),
            ((odd, u+1, t),),
        )
        work.charge(15)
        following = [Counter() for _ in boundary]
        for poly, moves in zip(boundary, transitions):
            for dest, shift, scale in moves:
                work.charge(3*len(poly))
                out = following[dest]
                for key, weight in poly.items():
                    out[key+shift] += scale*weight
        boundary = [_nonzero(out, work) for out in following]
        peak = max(peak, sum(map(len, boundary)))
    return boundary, peak


def _contract(left, right, z, plus, bounds, overflow, work):
    # The boundary-edge matrix in the same four channels. Off-block entries vanish.
    edges = (
        ((0, 0, 1), (1, 0, 2), (2, 0, 1)),
        ((0, 0, 2), (1, plus, 2), (2, z, 2)),
        ((0, 0, 1), (1, z, 2), (2, 2*z, 1)),
        ((3, 1, 2),),
    )
    out = Counter()
    probes = products = 0
    for poly, moves in zip(left, edges):
        for dest, shift, scale in moves:
            other = right[dest]
            if not other:
                continue
            for key, value in poly.items():
                work.charge(2+3*len(other))
                probes += len(other)
                shifted, factor = key+shift, scale*value
                for other_key, other_value in other.items():
                    slot = shifted+other_key
                    # The high bit of each shore digit tests its independent cap.
                    if (slot+bounds) & overflow:
                        continue
                    work.charge(2)
                    products += 1
                    out[slot] += factor*other_value
    return _nonzero(out, work), probes, products


def _coefficients(a, b, stop, work):
    """Low coefficients of (1+z)^a (z-1)^b from its logarithmic derivative."""
    work.charge(3+6*stop)
    difference, lag = a-b, -2-a-b
    prev, current = 0, (-1)**b
    values = [current]
    for order in range(1, stop+1):
        prev, current = current, (difference*current+(order+lag)*prev)//order
        values.append(current)
    return values


def split_correction(result, left, right, width, radix, work, clip, stats=None):
    """Subtract the interval correction with a cut between two nonempty interior paths."""
    h, p = len(left), len(left)-width+1
    work.charge(2*h+17)
    sites, others = left[p:-1], right[p:-1]
    cut = (len(sites)+1)//2
    # Five carry-free exponent digits represent x, y, z, (1+z), (z-1).
    base = radix
    x, y, z, plus = base**4, base**3, base**2, base
    boundary_left, left_peak = _boundary(sites[:cut], others[:cut], x, y, z, plus, work)
    boundary_right, right_peak = _boundary(sites[cut:][::-1], others[cut:][::-1], x, y, z, plus, work)
    # Both divergent endpoints supply a forced shore variable.
    fixed = (*left[:p], left[-1])
    fixed_x = sum(bool(t & 2) for t in fixed)
    fixed_y = len(fixed)-fixed_x
    sign = (-1)**sum(t & 1 for t in fixed)
    high = base//2
    bounds = (high-1-h//2+fixed_x)*x+(high-1-h//2+fixed_y)*y if clip else 0
    overflow = high*(x+y) if clip else 0
    terms, probes, products = _contract(boundary_left, boundary_right, z, plus, bounds, overflow, work)
    if stats is not None:
        stats.split_probes += probes
        stats.split_products += products
        stats.boundary_terms = max(stats.boundary_terms, left_peak, sum(map(len, boundary_left))+right_peak)
    # Several retained rows can use the same univariate binomial product.
    cache = {}
    for packed, value in terms.items():
        shore, factors = divmod(packed, y)
        a, b = divmod(shore, base)
        shift, factors = divmod(factors, z)
        pos, neg = divmod(factors, plus)
        a, b, neg = a+fixed_x, b+fixed_y, neg+p
        stop = pos+neg
        if clip and 2*a == h:
            stop = min(stop, b-shift)
        if clip and 2*b == h:
            stop = min(stop, a-shift)
        work.charge(11)
        if stop < 0:
            continue
        slot = a*radix**3+b*radix**2+2*(a+b)*radix+shift
        coeff = cache.get((pos, neg))
        if coeff is None or len(coeff) <= stop:
            coeff = cache[pos, neg] = _coefficients(pos, neg, stop, work)
        factor = sign*value
        work.charge(2+3*(stop+1))
        for j in range(stop+1):
            result[slot+j] = result.get(slot+j, 0)-factor*coeff[j]
    if stats is not None:
        stats.coefficient_slots = max(stats.coefficient_slots, sum(map(len, cache.values())))
    return len(terms)
