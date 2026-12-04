"""Recognize rank-one directions in a fixed mark space and charge their exact cubic gain."""
from math import comb

from . import cnf_palette_cyclic_profiles as cyclic
from .cnf_palette_cyclic_minor import binary_basis


def gain(s):
    """Cubic dimensions added by one field-scaled binary functional beyond the clean pair."""
    if s < 4:
        raise ValueError('at least four selectors are required')
    if s >= 9:
        return (s*s-5*s+2)//2
    # Small independence complexes may have nontrivial first cohomology.
    from itertools import combinations
    triples = [t for t in combinations(range(s), 3) if all((t[(i+1)%3]-t[i])%s > 1 for i in range(3))]
    return len(binary_basis(sum(1 << j for j, t in enumerate(triples) if a in t and b in t)
                            for a, b in combinations(range(s), 2)))


def unit_obstruction(s, supports):
    """Find all b for which the quotient mark space contains Tr(b t), via polynomial gcd."""
    layout = cyclic.OrbitLayout(s)
    supports = tuple(tuple(row) for row in supports)
    layout.validate_supports(supports)
    allowed = sum(1 << d for d in layout.indices)
    coefficients = [sum(1 << d for d in row) & allowed for row in supports]
    pivots = {p: v for p, (v, _) in binary_basis(coefficients).items()}
    for p in sorted(pivots):
        for j in pivots:
            if j > p and pivots[j] & (1 << p):
                pivots[j] ^= pivots[p]
    divisor = (1 << s)|1
    for j in layout.indices:
        if j not in pivots:
            constraint = (1 << j) | sum(1 << p for p, row in pivots.items() if row & (1 << j))
            divisor = cyclic.gcd(divisor, constraint)
    k = len(pivots)
    raw = s*(s-3+k*(s-4)-k*(k-1)//2)
    if divisor != 1:
        raw -= s*(s-4)-gain(s)
    return dict(independent_marks=k, trace_parameter_bits=divisor.bit_length()-1, gcd=hex(divisor),
                rank_one_gain=gain(s), missing_lower_bound=max(0, comb(s, 3)-raw))


def physical_parameters(s, maps, mul):
    """Recover a basis of all trace parameters b from K-weighted physical maps."""
    from . import cnf_palette_binomial_profiles as sparse
    from . import cnf_palette_cubic_profiles as cubic
    unit = cubic.field_unit(s, mul)
    bases = cubic.frobenius_basis(s, mul)
    _, conjugates = sparse.trace_coordinates(s, mul, unit)
    coefficients = [sparse.linearized_coefficients(row, conjugates, mul) for row in maps]
    reduced = sparse.reduced_mark_basis(coefficients, s, mul, unit)
    free = [j for j in range(2, s-1) if j not in reduced]
    pivots, parameters = {}, []
    for axis in range(s):
        word = 0
        for bit, j in enumerate(free):
            value = bases[j][axis]
            for p, (row, _) in reduced.items():
                if j in row:
                    value ^= mul(row[j], bases[p][axis])
            word |= value << (bit*s)
        tag = 1 << axis
        while word:
            h = word.bit_length()-1
            if h not in pivots:
                pivots[h] = word, tag
                break
            v, w = pivots[h]
            word ^= v
            tag ^= w
        else:
            parameters.append(tag)
    return parameters


def low_rank_gain_bound(s, rank):
    """Bound the extra cubic dimensions contributed by a supplied map of binary rank r."""
    if s < 5 or not 0 <= rank <= s:
        raise ValueError('expected a width of at least five and a valid binary rank')
    return min(s*(s-4), comb(s,3)-comb(s-rank,3)-s*min(rank,s-4))
