"""Recognize two hidden selector bits and generate every nearest quadratic."""
from dataclasses import dataclass
from itertools import combinations
from math import prod

from . import cnf_palette_cubic_sums as sums

core = sums.core


def rank(rows, meter, limbs):
    basis = {}
    for row in rows:
        core.insert_row(basis, row, meter, limbs)
    return len(basis)


def xor_rows(left, right, meter, limbs):
    meter.visit('add_polar_rows', len(left) * (4 + limbs))
    return tuple(a ^ b for a, b in zip(left, right))


def quadratic_sum(rows, slope, constant, meter):
    """Signed sum of a quadratic. Eliminate a pair using sum (-1)^(xy+Ax+By)."""
    rows = list(rows)
    dimension = len(rows)
    limbs = (dimension + 63) // 64
    pairs = 0
    for i, neighbors in enumerate(rows):
        if not neighbors:
            continue
        x = 1 << i
        y = neighbors & -neighbors
        j = y.bit_length() - 1
        left, right = neighbors ^ y, rows[j] ^ x
        a, b = bool(slope & x), bool(slope & y)
        meter.visit('eliminate_quadratic_pair', (dimension + 3) * (5 + 2 * limbs))
        for k in range(dimension):
            rows[k] &= ~(x | y)
        rows[i] = rows[j] = 0
        slope &= ~(x | y)
        slope ^= core.add_product(rows, left, right, meter, limbs)
        if a:
            slope ^= right
        if b:
            slope ^= left
        constant ^= a & b
        pairs += 1
    # Eliminated vertices contribute two per pair; all remaining bits are free.
    meter.visit('finish_quadratic_sum', (dimension + 3) * (4 + limbs))
    return 0 if slope else (-1 if constant else 1) << (dimension - pairs)


@dataclass(frozen=True)
class SelectorSlices:
    background: sums.minima.LiftedQuadratic
    forms: tuple
    polars: tuple
    slopes: tuple
    offsets: tuple

    @property
    def selector_bits(self):
        return len(self.polars).bit_length() - 1

    @property
    def data_bits(self):
        return len(self.forms) - self.selector_bits

    @property
    def correlation_bound(self):
        d = self.data_bits
        score = (1 << d) + ((len(self.polars) - 1) << (d // 2))
        return score << (self.background.edges.arity - 1 - len(self.forms))

    @property
    def correlation(self):
        if self.selector_bits > 4:
            raise ValueError('attainment of the slice bound requires a separate certificate')
        return self.correlation_bound

    @property
    def distance(self):
        return ((1 << (self.background.edges.arity - 1)) - self.correlation) // 2

    @property
    def words(self):
        limbs = (self.background.edges.arity + 63) // 64
        labels = len(self.polars)
        return self.background.edges.words + ((labels+1)*self.data_bits + 4*labels)*(2+limbs) + 20

    def try_lift(self, side, masks, meter):
        """Orient the slice signs if they have a quadratic truth table on the selectors."""
        d = self.data_bits
        if not 0 <= side < len(self.polars) or len(masks) != self.selector_bits or any(
                mask < 0 or mask.bit_length() > d for mask in masks):
            raise ValueError('invalid selector slice or mixed slope')
        mixed = [0]
        for mask in masks:
            mixed += [v ^ mask for v in mixed]
        linear = self.slopes[side] ^ mixed[side]
        limbs = (self.background.edges.arity + 63) // 64
        with sums.workspace(meter):
            meter.reserve((self.background.edges.arity + 4*d + 8*len(mixed)) * (limbs + 3))
            signs = []
            for t, polar in enumerate(self.polars):
                residual = xor_rows(polar, self.polars[side], meter, limbs)
                score = quadratic_sum(residual, self.slopes[t] ^ linear ^ mixed[t],
                                      self.offsets[t], meter)
                if abs(score) != 1 << (d if t == side else d // 2):
                    raise AssertionError('unexpected signed sum on a certified slice')
                signs.append(int(score < 0))
            if self.selector_bits == 3 and sum(signs) % 2:
                return None
            if self.selector_bits == 4:
                # The dual of quadratic truth tables on four bits is the affine code.
                syndrome = 0
                for label, negative in enumerate(signs):
                    if negative:
                        syndrome ^= 16 | label
                meter.visit('check_five_sign_parities', 5*len(signs))
                if syndrome:
                    return None
            if self.selector_bits > 4:
                coefficients = list(signs)
                for i in range(self.selector_bits):
                    bit = 1 << i
                    for t in range(len(signs)):
                        if t & bit:
                            coefficients[t] ^= coefficients[t ^ bit]
                meter.visit('interpolate_selector_signs', self.selector_bits*len(signs)*6)
                if any(c and t.bit_count()>2 for t,c in enumerate(coefficients)):
                    return None
            return self.lift_coefficients(side,linear,masks,signs,meter)

    def lift_coefficients(self, side, linear, masks, signs, meter):
        """Pull a chart quadratic with a known quadratic selector truth table back to the source."""
        d = self.data_bits
        limbs = (self.background.edges.arity + 63) // 64
        rows = list(self.background.edges.neighbors)
        slope = self.background.slope ^ sums.combine(self.forms, linear, meter, limbs)
        for i, row in enumerate(self.polars[side]):
            earlier = row & ((1 << i) - 1)
            other = sums.combine(self.forms, earlier, meter, limbs)
            slope ^= core.add_product(rows, self.forms[i], other, meter, limbs)
        for j, mask in enumerate(masks):
            other = sums.combine(self.forms, mask, meter, limbs)
            slope ^= core.add_product(rows, self.forms[d + j], other, meter, limbs)
            if signs[1 << j] ^ signs[0]:
                slope ^= self.forms[d + j]
        for i, j in combinations(range(len(masks)), 2):
            a, b = 1 << i, 1 << j
            if signs[0] ^ signs[a] ^ signs[b] ^ signs[a | b]:
                slope ^= core.add_product(rows, self.forms[d + i], self.forms[d + j], meter, limbs)
        meter.visit('restore_selector_quadratic', (self.background.edges.arity + 12) * (limbs + 4))
        return sums.minima.LiftedQuadratic(core.Quadratic(tuple(rows)), slope, signs[0] ^ self.background.constant)


class TwoSelectors(SelectorSlices):
    @property
    def count(self):
        return 1 << (2 + 2 * self.data_bits)

    def lift(self, index, meter):
        """Decode a flat slice and two data slopes, then restore physical coordinates."""
        if not 0 <= index < self.count:
            raise ValueError('quadratic index outside the two-selector family')
        d = self.data_bits
        return self.try_lift(index & 3, ((index >> 2) & ((1 << d)-1), index >> (2+d)), meter)


def recover(law, meter, *, slope=0, constant=0):
    """Recover a full-rank two-selector pencil from an essential core of dimension >=8."""
    return recover_slices(law, 2, meter, slope=slope, constant=constant)


def recover_slices(law, width, meter, *, slope=0, constant=0):
    """Certify the common data space and all pairwise full-rank differences."""
    if width not in (2, 3, 4, 6):
        raise ValueError('supported selector widths are two, three, four and six')
    if slope < 0 or slope.bit_length() >= law.arity or constant not in (0, 1):
        raise ValueError('invalid physical affine binding')
    r = len(law.forms)
    d = r - width
    if d < 2*(2*width-1) or d % 2:
        return None
    limbs = (law.arity + 63) // 64
    with sums.workspace(meter):
        meter.reserve((2 * r * r + (12 + 4*(1 << width)) * r + 64) * (3 + limbs))
        tensor = sums.transport.contraction_rows(law, meter)
        meter.visit('index_wide_polar_rows', 6*len(law.triples)*(limbs-1))
        # On the promise, data contractions have rank at most twice the
        # selector width. Every other contraction has rank at least d.
        cosets = [(0, (0,) * r)]
        data, selectors = [], []
        for i, rows in enumerate(tensor):
            for point, contraction in cosets:
                if rank(xor_rows(rows, contraction, meter, limbs), meter, limbs) <= 2*width:
                    data.append((1 << i) ^ point)
                    break
            else:
                if len(selectors) == width:
                    return None
                selectors.append(1 << i)
                cosets += [(point ^ (1 << i), xor_rows(rows, c, meter, limbs)) for point, c in cosets]
        if len(data) != d:
            return None
        # Verify the full tensor conditions even on an unpromised input.
        for i, direction in enumerate(data):
            for j, other in enumerate(data[:i]):
                contraction = 0
                for bit in core.set_bits(direction):
                    contraction ^= sums.combine(tensor[bit.bit_length()-1], other, meter, limbs)
                meter.visit('verify_data_triples', (j + 1) * (4 + limbs))
                if any(core.parity(contraction & z) for z in data[:j]):
                    return None
        changes = []
        for _, contraction in cosets:
            rows = []
            for u in data:
                row = sums.combine(contraction, u, meter, limbs)
                meter.visit('restrict_slice_polar', d * (4 + limbs))
                rows.append(sum(core.parity(row & v) << j for j, v in enumerate(data)))
            if changes and rank(rows, meter, limbs) != d:
                return None
            changes.append(rows)
        # Every sample uses at most two data axes plus the selector pivots. The previously acquired tensor indexes its terms.
        def value(point):
            bits = tuple(core.set_bits(point))
            meter.visit('evaluate_sparse_section', 6 + (len(bits) + 1)**3 * (2 + limbs))
            return sum(bool(tensor[a.bit_length()-1][b.bit_length()-1] & c)
                       for a, b, c in combinations(bits, 3)) % 2

        offsets, slopes = [], []
        for origin, _ in cosets:
            offset = value(origin)
            offsets.append(offset)
            slopes.append(sum((value(origin ^ u) ^ offset) << i for i, u in enumerate(data)))
        base = [0] * d
        for i, j in combinations(range(d), 2):
            pair = (1 << i) | (1 << j)
            if value(data[i] ^ data[j]) ^ core.parity(slopes[0] & pair):
                base[i] |= 1 << j
                base[j] |= 1 << i
        polars = tuple(xor_rows(base, change, meter, limbs) for change in changes)
        forms = sums.dual_forms(data + selectors, law.forms, meter, limbs)
        meter.visit('retain_selector_slices', (r * r + 10 * r + 16) * (3 + limbs))
        edges = law.background or core.Quadratic((0,) * law.arity)
        background = sums.minima.LiftedQuadratic(edges, law.linear ^ slope, constant)
        descriptor = TwoSelectors if width == 2 else SelectorSlices
        return descriptor(background, forms, polars, tuple(slopes), tuple(offsets))


def polynomial_remainder(a, b, meter, limbs):
    while a and a.bit_length() >= b.bit_length():
        meter.visit('divide_field_polynomial', 8 + 4*limbs)
        a ^= b << (a.bit_length() - b.bit_length())
    return a


def irreducible(modulus, meter, limbs):
    """Exclude every possible irreducible factor of degree <= half the degree."""
    m = modulus.bit_length() - 1
    if modulus <= 0 or m < 2 or not modulus & 1:
        return False
    power = 2  # X
    for _ in range(m // 2):
        meter.visit('square_field_polynomial', (m + 2) * (4 + 3*limbs))
        square = sum(1 << (2*(bit.bit_length()-1)) for bit in core.set_bits(power))
        power = polynomial_remainder(square, modulus, meter, limbs)
        a, b = modulus, power ^ 2
        while b:
            meter.visit('check_field_gcd', 6 + 3*limbs)
            a, b = b, polynomial_remainder(a, b, meter, limbs)
        if a != 1:
            return False
    return True


def certify_field(poly, selectors, modulus, meter, *, slope=0, constant=0):
    """Verify a field pencil in supplied coordinates and return one physical optimum."""
    m = modulus.bit_length() - 1
    k = poly.arity - 1
    if (m < 2 or not 1 <= selectors <= (m+1)//2 or k != 2*m + selectors
            or slope < 0 or slope.bit_length() > k or constant not in (0, 1)):
        return None
    limbs = (k + 64)//64
    with sums.workspace(meter):
        meter.reserve((len(poly.terms) + 3*k + 32) * (limbs + 5))
        if not irreducible(modulus, meter, limbs):
            return None
        edges = [0] * poly.arity
        cubics = set()
        for term in poly.terms:
            meter.visit('read_field_source', 12 + 5*limbs)
            if term <= 0 or term.bit_length() > k:
                return None
            if term.bit_count() == 3:
                cubics.symmetric_difference_update((term,))
            elif term.bit_count() == 2:
                a = term & -term
                b = term ^ a
                edges[a.bit_length()-1] ^= b
                edges[b.bit_length()-1] ^= a
            else:
                return None
        # The h-th selector multiplies the field element by X^h. Each
        # predicted term is unique, so checking and consuming the source
        # verifies the full cubic without storing an additional tensor.
        for h in range(selectors):
            for j in range(m):
                column = polynomial_remainder(1 << (h+j), modulus, meter, limbs)
                meter.visit('check_multiplication_column', (1 + column.bit_count()) * (8 + 5*limbs))
                prefix = (1 << (2*m+h)) | (1 << (m+j))
                for bit in core.set_bits(column):
                    term = prefix | bit
                    if term not in cubics:
                        return None
                    cubics.remove(term)
        if cubics:
            return None
        score = (1 << (2*m)) + (((1 << selectors) - 1) << m)
        meter.visit('return_field_optimum', (k + 10) * (3 + limbs))
        return score, sums.minima.LiftedQuadratic(core.Quadratic(tuple(edges)), slope, constant)


@dataclass(frozen=True)
class IndependentPencils:
    background: sums.minima.LiftedQuadratic
    blocks: tuple  # Physical support and a fitted pencil on those physical axes.

    @property
    def words(self):
        return self.background.edges.words + sum(f.words + 5 for _, f in self.blocks) + 10

    @property
    def count(self):
        return prod(fit.count for _, fit in self.blocks)

    @property
    def correlation(self):
        k = self.background.edges.arity - 1
        score = 1 << (k - sum(s.bit_count() for s, _ in self.blocks))
        for support, fit in self.blocks:
            score *= fit.correlation >> (k - support.bit_count())
        return score

    def lift(self, index, meter):
        if not 0 <= index < self.count:
            raise ValueError('quadratic index outside the product family')
        q = self.background
        limbs = (q.edges.arity + 63) // 64
        with sums.workspace(meter):
            meter.reserve((4*q.edges.arity + 24) * (3+limbs))
            rows = q.edges.neighbors
            slope, offset = q.slope, q.constant
            for _, fit in self.blocks:
                radix = fit.count
                digits = radix.bit_length()-1
                words = (index.bit_length()+digits+63)//64
                if radix & (radix-1):
                    meter.visit('decode_product_alignment_index', 10+6*words*words)
                    index, digit = divmod(index, radix)
                else:
                    meter.visit('decode_local_pencil_index', 8+4*words)
                    digit = index & (radix-1)
                    index >>= digits
                local = fit.lift(digit, meter)
                rows = xor_rows(rows, local.edges.neighbors, meter, limbs)
                slope ^= local.slope
                offset ^= local.constant
            return sums.minima.LiftedQuadratic(core.Quadratic(rows), slope, offset)


def recover_independent(poly, meter, *, slope=0, constant=0):
    """Split the cubic supports into physical components; arbitrary quadratic edges are free."""
    k = poly.arity - 1
    if slope < 0 or slope.bit_length() > k or constant not in (0, 1):
        raise ValueError('invalid physical affine binding')
    limbs = (k + 64)//64
    with sums.workspace(meter):
        meter.reserve((2*len(poly.terms) + 12*k + 32) * (5+limbs))
        top = set()
        edges, neighbors = [0] * (k+1), [0] * k
        for term in poly.terms:
            meter.visit('read_product_source', 14 + 5*limbs)
            if term <= 0 or term.bit_length() > k:
                return None
            if term.bit_count() == 3:
                top.symmetric_difference_update((term,))
            elif term.bit_count() == 2:
                a = term & -term
                b = term ^ a
                edges[a.bit_length()-1] ^= b
                edges[b.bit_length()-1] ^= a
            else:
                return None
        remaining = 0
        for term in top:
            remaining |= term
            for bit in core.set_bits(term):
                neighbors[bit.bit_length()-1] |= term
        if not remaining:
            return None
        partitions = []
        binding = {}
        while remaining:
            pending = remaining & -remaining
            support = pending
            while pending:
                bit = pending & -pending
                new = neighbors[bit.bit_length()-1] & ~support
                pending = (pending ^ bit) | new
                support |= new
            remaining ^= support
            axes = tuple(core.set_bits(support))
            local = []
            for j, bit in enumerate(axes):
                binding[bit] = (local, 1 << j)
            partitions.append((support, axes, local))
        for term in top:
            a, b, c = core.set_bits(term)
            local, first = binding[a]
            local.append(first | binding[b][1] | binding[c][1])
        meter.visit('separate_cubic_supports', (k + 2*len(top)) * (16 + 6*limbs))
        blocks = []
        for support, axes, terms in partitions:
            law = core.CubicCore(k+1, axes, tuple(terms), None, 0)
            if len(axes) % 2:
                from .cnf_palette_cubic_three_selectors import compile_family
                with sums.workspace(meter):
                    slices = recover_slices(law, 3, meter)
                    if slices is None:
                        return None
                    meter.reserve(slices.words)
                    fit = compile_family(slices, meter)
            else:
                fit = recover(law, meter)
            if fit is None:
                return None
            meter.reserve(fit.words + 5)
            blocks.append((support, fit))
        background = sums.minima.LiftedQuadratic(core.Quadratic(tuple(edges)), slope, constant)
        return IndependentPencils(background, tuple(blocks))
