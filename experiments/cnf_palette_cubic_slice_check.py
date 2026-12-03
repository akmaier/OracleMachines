"""Verify physical slice sums by six binary shears of the original cubic polynomial."""
from itertools import combinations

from . import measure_cnf_palette_cubic_pencils as prior

core, sums = prior.core, prior.pencils.sums


def check_source(poly, affine, constant, fit, selectors, meter):
    k = poly.arity-1
    width = len(selectors)
    if (fit.edges.arity != poly.arity or not 1 <= width <= k or
            fit.edges.neighbors[-1] or fit.slope < 0 or fit.slope.bit_length()>k or
            any(row < 0 or row.bit_length()>k for row in fit.edges.neighbors) or
            affine < 0 or affine.bit_length()>k or constant not in (0,1) or fit.constant not in (0,1)
            or any(t <= 0 or t.bit_length()>k for t in selectors)):
        raise ValueError('incompatible selector coordinates or fit')
    limbs = (k+63)//64
    with sums.workspace(meter):
        meter.reserve((k*k+20*k+6*(1 << width)+40)*(3+limbs))
        cubic = [[0]*k for _ in range(k)]
        edges = list(fit.edges.neighbors[:k])
        slope = fit.slope ^ affine
        offset = fit.constant ^ constant
        for term in poly.terms:
            if term <= 0 or term.bit_length()>k:
                raise ValueError('invalid physical monomial')
            bits = tuple(core.set_bits(term))
            ids = [b.bit_length()-1 for b in bits]
            if len(bits)==2:
                a,b = ids
                edges[a] ^= bits[1]
                edges[b] ^= bits[0]
            elif len(bits)==3:
                for i,j in ((0,1),(0,2),(1,2)):
                    a,b = ids[i],ids[j]
                    cubic[a][b] ^= bits[3-i-j]
                    cubic[b][a] ^= bits[3-i-j]
            else:
                raise ValueError('expected cubic or quadratic source terms')
        meter.visit('index_physical_error_tensor', k*k+len(poly.terms)*(22+9*limbs))
        images = [sum(bool(t & (1 << i)) << j for j,t in enumerate(selectors)) for i in range(k)]
        section = {0:0}
        pivots = []
        for i,image in enumerate(images):
            if image not in section:
                pivots.append(i)
                section.update({v ^ image:p ^ (1 << i) for v,p in section.items()})
        if len(pivots)!=width:
            raise ValueError('dependent selectors')
        free = [i for i in range(k) if i not in pivots]
        free_mask = sum(1 << i for i in free)
        for p in pivots:
            pivot = 1 << p
            linear = sum(1 << i for i in free if section[images[i]] & pivot)
            if not linear:
                continue
            # Substitution x_p <- x_p + linear adds linear times D_p(error).
            derivative, neighbor = cubic[p],edges[p]
            slope ^= (neighbor & linear) ^ (linear if slope & pivot else 0)
            for i in range(k):
                bit = 1 << i
                contains = bool(linear & bit)
                edges[i] ^= derivative[i] & (~linear if contains else linear)
                edges[i] ^= (neighbor if contains else 0) ^ (linear if neighbor & bit else 0)
                for j in range(i):
                    change = derivative[j] if contains else 0
                    if linear & (1 << j):
                        change ^= derivative[i]
                    if derivative[i] & (1 << j):
                        change ^= linear
                    cubic[j][i] ^= change
                    cubic[i][j] = cubic[j][i]
            meter.visit('shear_physical_cubic', k*k*(12+6*limbs))
        if any(cubic[i][j] & free_mask for i,j in combinations(free,2)):
            raise ValueError('source is not quadratic on the declared cosets')
        pivot_bits = [1 << p for p in reversed(pivots)]
        def compact(mask):
            for bit in pivot_bits:
                below = bit-1
                mask = (mask & below) | ((mask >> 1) & ~below)
            return mask
        scores = []
        for label in range(1 << width):
            fixed = section[label]
            active = [p for p in pivots if fixed & (1 << p)]
            value = offset ^ core.parity(fixed & slope)
            linear = slope
            for p in active:
                linear ^= edges[p]
                value ^= core.parity(edges[p] & fixed & ((1 << p)-1))
            for p,q in combinations(active,2):
                linear ^= cubic[p][q]
                value ^= core.parity(cubic[p][q] & fixed & ((1 << p)-1))
            rows = []
            for i in free:
                row = edges[i]
                for p in active:
                    row ^= cubic[p][i]
                rows.append(compact(row))
            meter.visit('specialize_sheared_slice', (k+5)*(12+8*width+6*limbs))
            scores.append(prior.gram_sum(rows,compact(linear),value,meter))
        return scores
