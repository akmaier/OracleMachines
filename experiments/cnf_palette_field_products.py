"""Minimum field pairs realizing a clean sign word up to a binary selector quadratic."""
from dataclasses import dataclass

from .cnf_cell_continuation import workspace


@dataclass(frozen=True)
class ProductFit:
    pairs: int
    polar_rank: int
    slope_basis: tuple
    selector_truth: int


def minimum_products(word, width, tables, meter):
    """Factor a truth table on GF(2^width), returning None outside the clean code.

    The caller supplies verified discrete log, primitive power and absolute trace
    tables in a binary polynomial basis. Each returned column packs the two
    field coefficients per pair on a single binary input axis.
    """
    if width < 4:
        raise ValueError('at least four field selector bits are required')
    size = 1 << width
    logs, powers, trace = tables
    if (word < 0 or word.bit_length() > size or len(powers) != size-1
            or len(logs) != size or len(trace) != size):
        raise ValueError('incompatible field width, tables or selector word')
    with workspace(meter):
        return _factor(word, width, logs, powers, trace, meter)


def _factor(word, width, logs, powers, trace, meter):
    size = 1 << width
    order = size-1
    core_degrees = [1 << i for i in range(2, width-1)]
    n = len(core_degrees)
    limbs = (size+63)//64
    meter.reserve((size+8*n*n+40)*(4+(2*width*(n//2+1)+63)//64))
    positive = word ^ ((1 << size)-1) if word & 1 else word
    support = [t for t in range(1, size) if (positive >> t) & 1]
    meter.visit('read_field_product_table', size*(8+limbs))

    def coefficient(exponent):
        value = 0
        for t in support:
            value ^= powers[-exponent*logs[t] % order]
        meter.visit('interpolate_product_coefficient', 16*len(support)+8)
        return value

    def multiply(a, b):
        return powers[(logs[a]+logs[b]) % order] if a and b else 0

    polar = [[0]*n for _ in range(n)]
    diagonal = [coefficient(2*e-1) for e in core_degrees]
    parity = coefficient(order)
    for i in range(n):
        for j in range(i):
            polar[i][j] = polar[j][i] = coefficient(core_degrees[i]+core_degrees[j]-1)

    factors = []
    pivots = []
    while True:
        pivot = next(((a,b) for a in range(n) for b in range(a) if polar[a][b]), None)
        meter.visit('choose_field_polar_pivot', 8*(n*n+1))
        if pivot is None:
            break
        a, b = pivot
        inverse = powers[-logs[polar[a][b]] % order]
        left = [multiply(x,inverse) for x in polar[b]]
        right = polar[a].copy()
        factors.append((left,right))
        pivots.append((a,b,inverse))
        for i in range(n):
            diagonal[i] ^= multiply(left[i], right[i])
            for j in range(i):
                polar[i][j] ^= multiply(left[i],right[j]) ^ multiply(left[j],right[i])
                polar[j][i] = polar[i][j]
        meter.visit('split_field_polar_pair', 40*(n*n+n+1))

    rank = 2*len(factors)
    remainder = [powers[(size//2)*logs[v] % order] if v else 0 for v in diagonal]
    for (left,right),(a,b,inverse) in zip(factors,pivots):
        # The top coefficients must reproduce this square on the pivot axes.
        left_top, right_top = multiply(remainder[b],inverse), remainder[a]
        for i in range(n):
            remainder[i] ^= multiply(left_top,right[i]) ^ multiply(right_top,left[i])
        left.append(left_top)
        right.append(right_top)
        parity ^= trace[multiply(left_top,right_top)]
        meter.visit('solve_field_square_correction', 48*n+32)
    if any(remainder) or parity:
        factors.append(([0]*n+[1], remainder+[trace.index(1) if parity else 0]))

    degrees = core_degrees+[size//2]
    def evaluate(coefficients, t):
        value = 0
        for exponent,c in zip(degrees,coefficients):
            if c:
                value ^= powers[(logs[c]+exponent*logs[t]) % order]
        return value

    slope_basis = []
    for j in range(width):
        point = 0
        for i,(left,right) in enumerate(factors):
            pair = evaluate(left,1 << j) | (evaluate(right,1 << j) << width)
            point |= pair << (2*i*width)
        slope_basis.append(point)
    points = [0]
    for column in slope_basis:
        points += [v ^ column for v in points]

    selector = word
    for t,point in enumerate(points[1:],1):
        value = 0
        for _ in factors:
            value ^= multiply(point & order, (point >> width) & order)
            point >>= 2*width
        if value and trace[powers[(logs[value]-logs[t]) % order]]:
            selector ^= 1 << t
    meter.visit('recover_field_selector_residual',
                size*(32+(16+4*limbs)*len(factors))+width*(n+1)*len(factors)*32)
    # Check every remaining coefficient by a Boolean Moebius transform.
    anf = [(selector >> t) & 1 for t in range(size)]
    for j in range(width):
        bit = 1 << j
        for t in range(size):
            if t & bit:
                anf[t] ^= anf[t^bit]
    meter.visit('check_field_selector_residual', size*(width*6+4*limbs))
    if any(value and mask.bit_count()>2 for mask,value in enumerate(anf)):
        return None
    return ProductFit(len(factors),rank,tuple(slope_basis),selector)
