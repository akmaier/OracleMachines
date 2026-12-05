"""Quartic carry congruences for self-reverse-complement separator words."""
from math import gcd, isqrt

from .cnf_cubic_quartic_inverse import _word_from_code, band_parameters


# The entries are the coefficients through z². Products discard only higher degrees.
def _add(a, b):
    return (a[0]+b[0], a[1]+b[1], a[2]+b[2])


def _sub(a, b):
    return (a[0]-b[0], a[1]-b[1], a[2]-b[2])


def _scale(k, a):
    return (k*a[0], k*a[1], k*a[2])


def _mul(a, b):
    return (a[0]*b[0], a[0]*b[1]+a[1]*b[0], a[0]*b[2]+a[1]*b[1]+a[2]*b[0])


def _probe(D, t1, s, f, lower, separator, work):
    """Twice the lifted quartic with the three parent quartics set to zero."""
    x, c = D//4, D+1
    r = t1-2*s-1
    p = (c, r+3*(s-f), 0)
    q = (c, r+3*f, 0)
    t = (c, t1, 0)
    ell = (8*x, -2*x, 0)
    correction = (-8*x, 9*x, 0)
    pq = _mul(p, q)
    v = _add(pq, correction)
    delta = (0, 3*x*(1-D), 3*x*(2*lower-r-4*s-3))
    # Double the traces of Z times I, A, B and AB, respectively.
    i = _scale(2, t)
    a = _scale(2, _sub(_mul(t, p), ell))
    b = _scale(2, _sub(_mul(t, q), ell))
    ab = _add(_sub(_mul(t, _add(pq, v)), _mul(ell, _add(p, q))), delta)
    work.charge(125)
    for bit in separator:
        if bit:
            ba = _sub(_add(_mul(correction, i), _add(_mul(q, a), _mul(p, b))), ab)
            bab = _add(_mul(v, b), _scale(D, _sub(a, _mul(p, i))))
            i, a, b, ab = b, ba, _sub(_mul(q, b), _scale(D, i)), bab
            work.charge(107)
        else:
            i, a, b, ab = a, _sub(_mul(p, a), _scale(D, i)), ab, _sub(_mul(p, ab), _scale(D, b))
            work.charge(42)
    return i[2]


def carry_equation(D, t1, s, separator, work):
    """Return offset, carry multiplier and modulus for twice the exact child scalar."""
    y = (D//4*(t1-2*s-1)) % (D-1)
    lower = (4*y-(t1-2*s-1))//(D-1)
    zero = _probe(D, t1, s, 0, lower, separator, work)
    minus_one = _probe(D, t1, s, -1, lower, separator, work)
    # At f=-1 the product fg is -(s+1). The probe is affine in fg and lower.
    beta = (zero-minus_one)//(s+1)
    shift = _probe(D, t1, s, 0, lower+4, separator, work)-zero
    phi = (D**(len(separator)+1)-1)//(D-1)
    work.charge(31+2*(len(separator)+1).bit_length())
    return zero+beta*y, beta*(D-1)+shift, phi


def carry_candidates(skew, crossings, value, separator, work):
    """Return admissible carries as a range and the parent-code sum and product residue."""
    m = len(skew)
    D = 1 << (2*m)
    t1, s = band_parameters(skew, crossings, work)
    if not 0 <= s <= 2*(D//4-1):
        return range(0), 0, 0
    y = (D//4*(t1-2*s-1)) % (D-1)
    offset, multiplier, phi = carry_equation(D, t1, s, separator, work)
    divisor = gcd(phi, multiplier)
    target, remainder = divmod(2*value-offset, divisor)
    # Euclid (and modular inversion) take at most twice the input bit length
    # in divisions each. Charge before iterating any compatible carries.
    work.charge(12*phi.bit_length()+20)
    if remainder:
        return range(0), s, y
    period = phi//divisor
    first = (target*pow(multiplier//divisor, -1, period)) % period
    return range(first, D//16, period), s, y


def parent_from_carry(m, carry, s, y, work):
    D = 1 << (2*m)
    delta = s*s-4*(y+(D-1)*carry)
    work.charge(13)
    if delta < 0:
        return None
    root = isqrt(delta)
    code, parity = divmod(s+root, 2)
    work.charge(8+delta.bit_length().bit_length())
    if root*root != delta or parity or not 0 <= s-code <= code < D//4:
        return None
    return _word_from_code(code, m, work)
