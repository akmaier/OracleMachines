"""Certified extrema of limiting quartic densities for a pair-marked word."""
from dataclasses import dataclass

from .cnf_cubic_fivefold_quartic import LOWER, UPPER, child, child_blocks, run_matrix, trace_rows, word_runs


@dataclass(frozen=True)
class DensityExtrema:
    minimum: tuple
    maximum: tuple
    denominator: int
    startup_states: int
    child_products: int


def density_bounds(matrix, pairs, work):
    """Integer enclosure before division by 2*D*4**(pairs-1)*5**levels."""
    score = 0
    for prefix in (UPPER, LOWER):
        constant, second, fourth = trace_rows(prefix, matrix, work)
        score += 2*constant*fourth-second**2
    determinant = 1 << (2*(pairs-1))
    denominator = 2*constant**2
    # The general run-majorant bound is valid for every word with at least five pairs.
    radius = 40*(10*pairs)**4*denominator
    work.charge(20)
    center = score*determinant
    return center-radius, center+radius


def limiting_extrema(word, levels, work):
    """Enclose both extrema over all infinite paths. Two startup levels suffice at every size."""
    pairs = len(word)+1
    if pairs < 2 or type(levels) is not int or levels < 0 or (pairs < 5 and levels == 0):
        raise ValueError('a root with at least two pairs and a final circumference of at least five are required')
    states = [run_matrix(word_runs(word, work), work)]
    start = products = 0
    while start < levels and (pairs < 16 or any(f[1][0] == f[1][1] for f in states)):
        children = []
        for matrix in states:
            blocks = child_blocks(matrix, work)
            children.extend(child(matrix, blocks, sign, work) for sign in (1, -1))
        products += len(children)
        states = children
        pairs *= 5
        start += 1
    minima, maxima = [], []
    for matrix in states:
        if start == levels:
            interval = density_bounds(matrix, pairs, work)
            minima.append(interval)
            maxima.append(interval)
            continue
        f, g = matrix[1]
        lower_sign = 1 if f > g else -1
        low = high = matrix
        size = pairs
        for step in range(start, levels):
            low_blocks = child_blocks(low, work)
            high_blocks = low_blocks if step == start else child_blocks(high, work)
            low = child(low, low_blocks, lower_sign, work)
            high = child(high, high_blocks, -lower_sign, work)
            size *= 5
            products += 2
        minima.append(density_bounds(low, size, work))
        maxima.append(density_bounds(high, size, work))
    copies = 5**levels
    size = (len(word)+1)*copies
    denominator = 4*((1 << (2*size))+1)**2*(1 << (2*(size-1)))*copies
    work.charge(8*len(states)+10)
    return DensityExtrema((min(a for a, _ in minima), min(b for _, b in minima)),
                          (max(a for a, _ in maxima), max(b for _, b in maxima)),
                          denominator, len(states), products)


def certify_limiting_order(left_word, right_word, levels, work):
    """For roots on one band, give a guaranteed finite-depth tail or an inconclusive result."""
    if len(left_word) != len(right_word):
        raise ValueError('root circumferences differ')
    a, b = [limiting_extrema(word, levels, work) for word in (left_word, right_word)]
    if b.minimum[0] > a.maximum[1]:
        relation, gap = 'right_above', b.minimum[0]-a.maximum[1]
    elif a.minimum[0] > b.maximum[1]:
        relation, gap = 'left_above', a.minimum[0]-b.maximum[1]
    else:
        relation = 'interleaved'
        gap = min(a.maximum[0]-b.minimum[1], b.maximum[0]-a.minimum[1])
    if gap <= 0:
        return 'inconclusive', None
    copies = 5**levels
    size = (len(left_word)+1)*copies
    denominator = 2*((1 << (2*size))+1)**2
    # Uniformly over every unseen prefix, |Y_d-limit| <= 2*eta + B/5**(d-levels).
    margin = gap-160*(10*size)**4*denominator
    work.charge(20)
    if margin <= 0:
        return relation, None  # Limit extrema certified; refine for a numerical depth bound.
    numerator = 24*(2*size)**4*(a.denominator//copies)
    needed = numerator//margin+1
    count, depth = 5, levels+1
    while count < needed:
        count *= 5
        depth += 1
        work.charge(2)
    return relation, depth
