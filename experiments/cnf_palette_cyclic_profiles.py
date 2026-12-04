"""Certify arbitrary binary-coefficient Frobenius profiles through cyclic orbit quotients."""
from math import comb
from random import Random

from . import cnf_palette_cubic_profiles as cubic
from .cnf_palette_binomial_profiles import trace_coordinates


def remainder(a, b):
    if not b:
        raise ZeroDivisionError('zero polynomial divisor')
    while a and a.bit_length() >= b.bit_length():
        a ^= b << (a.bit_length()-b.bit_length())
    return a


def quotient(a, b):
    if not b:
        raise ZeroDivisionError('zero polynomial divisor')
    result = 0
    while a and a.bit_length() >= b.bit_length():
        shift = a.bit_length()-b.bit_length()
        a ^= b << shift
        result |= 1 << shift
    if a:
        raise ValueError('inexact polynomial division')
    return result


def gcd(a, b):
    while b:
        a, b = b, remainder(a, b)
    return a


def inverse(a, modulus):
    u, v, x, y = a, modulus, 1, 0
    while u != 1:
        if not u:
            raise ValueError('noninvertible polynomial')
        shift = u.bit_length()-v.bit_length()
        if shift < 0:
            u, v, x, y = v, u, y, x
            shift = -shift
        u ^= v << shift
        x ^= y << shift
    return remainder(x, modulus)


def rotation_factors(s):
    """Berlekamp factorization of the square-free part of z^s+1 over F2."""
    if s < 1:
        raise ValueError('width must be positive')
    odd = s // (s & -s)
    poly = (1 << odd) | 1
    pivots = {}
    factors = [poly]
    for j in range(odd):
        v = remainder(1 << (2*j), poly) ^ (1 << j)
        tag = 1 << j
        while v:
            pos = v.bit_length()-1
            if pos not in pivots:
                pivots[pos] = v, tag
                break
            u, t = pivots[pos]
            v ^= u
            tag ^= t
        else:
            split = []
            for f in factors:
                left = gcd(f, tag)
                if left not in (1, f):
                    split.extend((left, quotient(f, left)))
                else:
                    split.append(f)
            factors = split
    return sorted(factors)


def product(a, b):
    """Polynomial multiplication over F2 in the bit representation."""
    value = 0
    while b:
        bit = b & -b
        value ^= a << (bit.bit_length()-1)
        b ^= bit
    return value


def primary_projector(s, factor):
    # The irreducible primary power is the Frobenius power of the polynomial.
    repeat = s & -s
    primary = sum(1 << (i*repeat) for i in range(factor.bit_length()) if factor & (1 << i))
    complement = quotient((1 << s)|1, primary)
    return product(complement, inverse(remainder(complement, primary), primary))


def conjugate_values(value, count, mul):
    values = [value]
    for _ in range(1, count):
        values.append(mul(values[-1], values[-1]))
    return values


def apply_polynomial(polynomial, values):
    result = 0
    while polynomial:
        bit = polynomial & -polynomial
        result ^= values[bit.bit_length()-1]
        polynomial ^= bit
    return result


class OrbitLayout:
    def __init__(self, s, *, include_clean=False):
        self.s = s
        self.include_clean = include_clean
        self.orbits = [row for row in cubic.orbit_partition(s, ()) if include_clean or not row[3]]
        by_pair = {(a, b): (i, p) for i, (a, b, p, _) in enumerate(self.orbits)}
        self.indices = range(1, s) if include_clean else range(2, s-1)
        self.at = [[None]*s for _ in range(s)]
        for d in self.indices:
            for j in self.indices:
                if d == j:
                    continue
                a, b = sorted((d, j))
                pair, shift = min((((a, b), 0), ((b-a, s-a), a), ((s-b, s+a-b), b)))
                if pair in by_pair:
                    i, period = by_pair[pair]
                    self.at[d][j] = i, -shift % period

    def validate_supports(self, supports):
        for support in supports:
            if len(set(support)) != len(support) or any(d < 0 or d >= self.s for d in support):
                raise ValueError('expected distinct Frobenius indices in the supplied width')

    def columns(self, supports):
        for support in supports:
            for j in self.indices:
                yield [self.at[d][j] for d in support if self.at[d][j] is not None]


class ResidueSystem:
    """Packed field columns. A pivot stores its x-power multiples for row reduction."""

    def __init__(self, layout, supports, factor, *, witness=False):
        s = layout.s
        self.degree = degree = factor.bit_length()-1
        self.mask = (1 << degree)-1
        self.pivots = {}
        self.reductions = 0
        self.tried = 0
        self.endpoint_words = 0
        self.factor = factor
        self.active = [i for i, (_, _, p, _) in enumerate(layout.orbits) if not remainder((1 << p)|1, factor)]
        self.rows = len(self.active)
        self.inputs = len(supports)*len(layout.indices)
        self.tag_bits = degree*self.inputs if witness else 0
        lanes = self.rows + (self.inputs if witness else 0)
        self.high_bits = (((1 << (degree*lanes))-1)//self.mask) << (degree-1)
        offsets = {i: degree*j+self.tag_bits for j, i in enumerate(self.active)}
        powers = [remainder(1 << j, factor) for j in range(s)]
        if degree == 1 and not witness:
            self._binary_rank(layout, supports, offsets)
            self.missing = self.rows-len(self.pivots)
            return
        for index, terms in enumerate(layout.columns(supports)):
            if len(self.pivots) == self.rows:
                break
            self.tried += 1
            v = (1 << (index*degree)) if witness else 0
            for i, shift in terms:
                if i in offsets:
                    v ^= powers[shift] << offsets[i]
            while v.bit_length() > self.tag_bits:
                pos = (v.bit_length()-1)//degree
                scalar = (v >> (pos*degree)) & self.mask
                pivot = self.pivots.get(pos)
                if pivot is None:
                    if scalar != 1:
                        v = self._combine(self._multiples(v), inverse(scalar, factor))
                    self.pivots[pos] = self._multiples(v)
                    break
                v ^= self._combine(pivot, scalar)
                self.reductions += 1
        self.missing = self.rows-len(self.pivots)
        if witness:
            # Scalar multiples accelerate construction. Solves need only the normalized pivot.
            self.pivots = {pos: values[0] for pos, values in self.pivots.items()}

    def _binary_rank(self, layout, supports, offsets):
        # Every rotation specializes to one. Avoid field-lane extraction on
        # the large packed binary columns used for the dyadic rank census.
        bits = [1 << offsets[i] if i in offsets else 0 for i in range(len(layout.orbits))]
        self.endpoint_words = sum((v.bit_length()+63)//64 for v in bits)
        for terms in layout.columns(supports):
            if len(self.pivots) == self.rows:
                break
            self.tried += 1
            v = 0
            for i, _ in terms:
                v ^= bits[i]
            while v:
                pos = v.bit_length()-1
                pivot = self.pivots.get(pos)
                if pivot is None:
                    self.pivots[pos] = v
                    break
                v ^= pivot
                self.reductions += 1

    def pivot_words(self):
        words = 0
        for pivot in self.pivots.values():
            values = (pivot,) if isinstance(pivot, int) else pivot
            words += sum((v.bit_length()+63)//64 for v in values)
        return words

    def _multiples(self, v):
        out = [v]
        tail = self.factor ^ (1 << self.degree)
        for _ in range(1, self.degree):
            high = v & self.high_bits
            v = ((v^high) << 1) ^ ((high >> (self.degree-1))*tail)
            out.append(v)
        return out

    @staticmethod
    def _combine(pivot, scalar):
        if scalar == 1:
            return pivot[0]
        value = 0
        while scalar:
            bit = scalar & -scalar
            value ^= pivot[bit.bit_length()-1]
            scalar ^= bit
        return value

    def binary_right_inverse(self, rhs):
        """Apply the z=1 right inverse to a vector of arbitrary field values."""
        if self.factor != 3 or self.missing or not self.tag_bits:
            raise ValueError('a full binary residue system with witness tags is required')
        vals = list(rhs)
        result = [0]*self.inputs
        tagmask = (1 << self.tag_bits)-1
        for row in reversed(range(self.rows)):
            value = vals[row]
            if not value:
                continue
            pivot = self.pivots[row+self.tag_bits]
            lower = (pivot >> self.tag_bits) ^ (1 << row)
            while lower:
                bit = lower & -lower
                vals[bit.bit_length()-1] ^= value
                lower ^= bit
            inputs = pivot & tagmask
            while inputs:
                bit = inputs & -inputs
                result[bit.bit_length()-1] ^= value
                inputs ^= bit
        return result

    def right_inverse(self, rhs, mul):
        """Lift a triangular inverse modulo f, interpreting its scalars as Frobenius polynomials."""
        if self.degree == 1:
            return self.binary_right_inverse(rhs)
        vals = list(rhs)
        result = [0]*self.inputs
        for row in reversed(range(self.rows)):
            if not vals[row]:
                continue
            powers = conjugate_values(vals[row], self.degree, mul)
            pos = self.inputs+row
            packed = self.pivots[pos] ^ (1 << (pos*self.degree))
            while packed:
                lane = ((packed & -packed).bit_length()-1)//self.degree
                offset = lane*self.degree
                polynomial = (packed >> offset) & self.mask
                value = apply_polynomial(polynomial, powers)
                if lane < self.inputs:
                    result[lane] ^= value
                else:
                    vals[lane-self.inputs] ^= value
                packed ^= polynomial << offset
        return result


def cyclic_certificate(s, supports, *, layout=None):
    """Full coverage iff all residue tests pass. Residue losses give a binary lower bound."""
    layout = layout or OrbitLayout(s)
    if layout.s != s:
        raise ValueError('orbit layout belongs to a different width')
    supports = tuple(tuple(row) for row in supports)
    layout.validate_supports(supports)
    tested = supports+((1,),) if layout.include_clean else supports
    factors = []
    for f in rotation_factors(s):
        system = ResidueSystem(layout, tested, f)
        factors.append(dict(factor=hex(f), degree=system.degree, rows=system.rows,
                            missing=system.missing, reductions=system.reductions,
                            tried_columns=system.tried, pivot_words=system.pivot_words(),
                            endpoint_words=system.endpoint_words))
        del system
    loss = sum(row['degree']*row['missing'] for row in factors)
    return dict(width=s, marks=len(supports), full=not loss, missing_lower_bound=loss,
                repeat=s & -s, orbit_rows=len(layout.orbits), factors=factors)


def generated_supports(s, trial=0):
    """A fixed binary seed gives candidate coefficients at the arbitrary-mark lower bound."""
    rng = Random(99100+s+1000*trial)
    return [tuple(j for j in range(2, s-1) if rng.getrandbits(1)) for _ in range(cubic.mark_lower_bound(s))]


def lower_bound_library(s, *, trials=16, observe=None):
    """Return a certified minimum unit library, or None when this trial budget is exhausted."""
    layout = OrbitLayout(s)
    for trial in range(trials):
        supports = generated_supports(s, trial)
        certificate = cyclic_certificate(s, supports, layout=layout)
        if observe is not None:
            observe(trial, supports, certificate)
        if certificate['full']:
            return supports
    return None


class IncompleteLibrary(ValueError):
    """At least one cyclic residue failed to span its active rows."""


class CyclicChart:
    """Lift primary right inverses to physical witnesses at arbitrary widths."""

    def __init__(self, s, supports, mul, *, coordinates=None):
        self.s = s
        self.mul = mul
        self.supports = tuple(tuple(row) for row in supports)
        self.layout = OrbitLayout(s, include_clean=True)
        all_supports = self.supports+((1,),)
        self.layout.validate_supports(all_supports)
        self.systems = []
        for factor in rotation_factors(s):
            system = ResidueSystem(self.layout, all_supports, factor, witness=True)
            if system.missing:
                raise IncompleteLibrary('the supplied profile library is not universal')
            self.systems.append((primary_projector(s, factor), system))
        self.columns = list(self.layout.columns(all_supports))
        if coordinates is None:
            unit = cubic.field_unit(s, mul)
            self.bases = cubic.frobenius_basis(s, mul)
            self.trace_mask, self.conjugates = trace_coordinates(s, mul, unit)
        else:
            self.bases, self.trace_mask, self.conjugates = coordinates
        maps = []
        for support in all_supports:
            images = [0]*s
            for d in support:
                for i, v in enumerate(self.bases[d]):
                    images[i] ^= v
            maps.append(tuple(images))
        self.factors = tuple(maps)
        self.profiles = self.factors[:-1]
        self.rank = sum(comb(s, d) for d in range(4))
        self.codimension = 0

    def solve(self, terms, *, with_stats=False):
        rhs, low = cubic.cubic_spectrum(terms, self.s, self.mul, self.conjugates, self.layout.orbits)
        slopes = [0]*len(self.columns)
        steps = 0
        for projector, system in self.systems:
            # On this primary component each short-orbit trace is either the
            # identity (active row) or zero. Errors in a residue lift acquire
            # another factor of f at each correction and vanish after repeat steps.
            residual = [apply_polynomial(projector, conjugate_values(rhs[i], projector.bit_length(), self.mul))
                        for i in system.active]
            positions = {global_row: local for local, global_row in enumerate(system.active)}
            for step in range(1, (self.s & -self.s)+1):
                if not any(residual):
                    break
                steps = max(steps, step)
                update = system.right_inverse(residual, self.mul)
                for k, (value, column) in enumerate(zip(update, self.columns)):
                    slopes[k] ^= value
                    if value and column:
                        powers = conjugate_values(value, 1+max(shift for _, shift in column), self.mul)
                        for i, shift in column:
                            if i in positions:
                                residual[positions[i]] ^= powers[shift]
            if any(residual):
                raise AssertionError('nilpotent Frobenius correction did not terminate')
        rows = []
        for slot in range(len(self.factors)):
            images = [0]*self.s
            for n, j in enumerate(self.layout.indices):
                c = slopes[slot*len(self.layout.indices)+n]
                if c:
                    for i, v in enumerate(self.bases[j]):
                        images[i] ^= self.mul(c, v)
            rows.append(images)
        selector = cubic.match_selector(low, self.bases[0], self.factors, rows, self.trace_mask, self.mul)
        fit = dict(selector_terms=selector, right_slopes=rows)
        if with_stats:
            fit['lift_steps'] = steps
        return fit
