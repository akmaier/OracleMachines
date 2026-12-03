"""Align eight quadratic slices, count the optimal fits and decode one by index."""
from dataclasses import dataclass

from . import cnf_palette_cubic_pencils as pencils

core = pencils.core
sums = pencils.sums


def first_optimum(slices, meter):
    """For a certified three-selector pencil, at most four mixed slopes suffice."""
    if slices.selector_bits != 3:
        raise ValueError('three selectors required')
    d = slices.data_bits
    limbs = (d + 63)//64
    with sums.workspace(meter):
        meter.reserve((12*d + 32)*(3 + limbs))
        for probe, masks in enumerate(((0, 0, 0), (1, 0, 0)), 1):
            fit = slices.try_lift(0, masks, meter)
            if fit is not None:
                return fit, probe
        # The mixed polar on slope groups 0 and 1 is A_3^-1 + A_7^-1.
        # It is invertible, so its first column gives a nonzero second direction.
        axes = tuple(1 << i for i in range(d))
        column = 0
        for t in (3, 7):
            polar = pencils.xor_rows(slices.polars[0], slices.polars[t], meter, limbs)
            column ^= sums.dual_forms(polar, axes, meter, limbs)[0]
        if not column:
            raise AssertionError('certified inverse differences must be nonsingular')
        pivot = column & -column
        for probe, masks in enumerate(((0, pivot, 0), (1, pivot, 0)), 3):
            fit = slices.try_lift(0, masks, meter)
            if fit is not None:
                return fit, probe
    raise AssertionError('a quadratic with this mixed coefficient must have a zero')


def alignment_equation(slices, meter, *, labels=None):
    """Interpolate a weighted slice-sign parity as a quadratic in mixed slopes."""
    width = slices.selector_bits
    if width not in (3, 4, 6):
        raise ValueError('three, four or six selectors required')
    label_count = len(slices.polars)
    if labels is None:
        labels = (1 << label_count) - 1
    if labels < 0 or labels.bit_length() > label_count:
        raise ValueError('invalid label weights')
    d = slices.data_bits
    limbs = (width*d + 63)//64
    axes = tuple(1 << i for i in range(d))
    with sums.workspace(meter):
        meter.reserve(((12+2*width)*d + 32)*(3 + limbs))
        rows = [0] * (width*d)
        slope = 0
        offset = slices.offsets[0] if labels & 1 else 0
        for t in range(1, label_count):
            if not labels & (1 << t):
                continue
            polar = pencils.xor_rows(slices.polars[0], slices.polars[t], meter, limbs)
            linear = slices.slopes[0] ^ slices.slopes[t]
            offset ^= pencils.quadratic_sum(polar, linear, slices.offsets[t], meter) < 0
            inverse = sums.dual_forms(polar, axes, meter, limbs)
            form = core.Quadratic(polar)
            dual_slope = sum((form.edge_parity(z, meter) ^ core.parity(linear & z)) << i
                             for i, z in enumerate(inverse))
            groups = tuple(bit.bit_length()-1 for bit in core.set_bits(t))
            for j in groups:
                slope ^= dual_slope << (d*j)
            for i, row in enumerate(inverse):
                expanded = sum(row << (d*j) for j in groups)
                for j in groups:
                    rows[d*j+i] ^= expanded
            meter.visit('compose_dual_slice', (d+3)*(4+len(groups)*(5+4*limbs)))
        return sums.minima.LiftedQuadratic(core.Quadratic(tuple(rows)), slope, int(offset))


def pair_count(pairs, parity):
    """Number of settings of independent binary products with the specified parity."""
    return ((1 << (2*pairs)) + ((-1 if parity else 1) << pairs)) // 2


@dataclass(frozen=True)
class QuadraticZeros:
    origin: int
    pairs: tuple
    radical: tuple
    linear: int  # Linear coefficients on the radical basis.
    offset: int

    @property
    def dimension(self):
        return 2*len(self.pairs) + len(self.radical)

    @property
    def words(self):
        return (self.dimension + len(self.pairs) + 8)*(3+(self.dimension+63)//64)

    @property
    def count(self):
        if self.linear:
            return 1 << (self.dimension - 1)
        return pair_count(len(self.pairs), self.offset) << len(self.radical)

    def decode(self, index, meter):
        """Unrank zeros of the quadratic in the original coordinates."""
        if not 0 <= index < self.count:
            raise ValueError('alignment solution index out of range')
        points = self.origin
        remaining = self.offset
        n = len(self.radical)
        limbs = (self.dimension + 63)//64
        if self.linear:
            pivot = self.linear & -self.linear
            free_bits = n-1
            small = index & ((1 << free_bits)-1)
            z = (small & (pivot-1)) | ((small & ~(pivot-1)) << 1)
            remaining ^= core.parity(z & self.linear)
            index >>= free_bits
        else:
            z = index & ((1 << n)-1)
            index >>= n
        for i, (a, b) in enumerate(self.pairs):
            meter.visit('unrank_hyperbolic_pair', 32+15*limbs)
            if self.linear:
                digit = index & 3
                index >>= 2
            else:
                each = pair_count(len(self.pairs)-1-i, remaining)
                digit = 0
                while digit < 3 and index >= each:
                    index -= each
                    digit += 1
            if digit & 1:
                points ^= a
            if digit & 2:
                points ^= b
            remaining ^= digit == 3
        if self.linear and remaining:
            z |= pivot
        return points ^ sums.combine(self.radical, z, meter, limbs)


def zero_family(equation, meter):
    """Put the mixed-slope quadratic in symplectic normal form, keeping a physical basis."""
    rows = equation.edges.neighbors
    n = len(rows)
    limbs = (n + 63)//64
    with sums.workspace(meter):
        meter.reserve((10*n + 32)*(limbs+3))
        basis = [(1 << i, row) for i, row in enumerate(rows)]
        pairs, radical = [], []
        origin = linear = 0
        offset = equation.constant
        while basis:
            a, pa = basis.pop()
            alpha = equation.edges.edge_parity(a, meter) ^ core.parity(equation.slope & a)
            meter.visit('find_alignment_pair', (len(basis)+1)*(5+limbs))
            partner = next((i for i, (v, _) in enumerate(basis) if core.parity(v & pa)), None)
            if partner is None:
                linear |= alpha << len(radical)
                radical.append(a)
                continue
            b, pb = basis.pop(partner)
            beta = equation.edges.edge_parity(b, meter) ^ core.parity(equation.slope & b)
            if alpha:
                origin ^= b
            if beta:
                origin ^= a
            offset ^= alpha & beta
            pairs.append((a, b))
            for i, (v, pv) in enumerate(basis):
                use_a, use_b = core.parity(v & pb), core.parity(v & pa)
                if use_a:
                    v, pv = v ^ a, pv ^ pa
                if use_b:
                    v, pv = v ^ b, pv ^ pb
                basis[i] = v, pv
            meter.visit('orthogonalize_alignment', (len(basis)+1)*(14+7*limbs))
        return QuadraticZeros(origin, tuple(pairs), tuple(radical), linear, offset)


@dataclass(frozen=True)
class ThreeSelectorOptima:
    slices: pencils.SelectorSlices
    aligned: QuadraticZeros

    @property
    def count(self):
        return 8*self.aligned.count

    @property
    def words(self):
        return self.slices.words + self.aligned.words + 8

    @property
    def correlation(self):
        return self.slices.correlation

    @property
    def distance(self):
        return self.slices.distance

    def lift(self, index, meter):
        if not 0 <= index < self.count:
            raise ValueError('three-selector quadratic index out of range')
        packed = self.aligned.decode(index >> 3, meter)
        return lift_from_zero(self.slices, index & 7, packed, meter)


def lift_from_zero(slices, side, packed, meter):
    """Translate a certified label-zero fit to another flat slice."""
    d = slices.data_bits
    slopes = slices.slopes
    masks = []
    for j in range(slices.selector_bits):
        change = slopes[0] ^ slopes[side] ^ slopes[1 << j] ^ slopes[side ^ (1 << j)]
        masks.append(change ^ ((packed >> (d*j)) & ((1 << d)-1)))
    meter.visit('translate_alignment_slice', slices.selector_bits*(6+4*((d+63)//64)))
    fit = slices.try_lift(side, masks, meter)
    if fit is None:
        raise AssertionError('decoded mixed slopes outside the alignment conditions')
    return fit


def compile_family(slices, meter):
    with sums.workspace(meter):
        equation = alignment_equation(slices, meter)
        meter.reserve(equation.edges.words + 8)
        return ThreeSelectorOptima(slices, zero_family(equation, meter))


def recover(poly, meter, *, slope=0, constant=0):
    """Cold entry from a coefficient list, with the data, labels and field basis withheld."""
    with sums.workspace(meter):
        law = core.factor(poly, meter)
        meter.reserve(law.words)
        slices = pencils.recover_slices(law, 3, meter, slope=slope, constant=constant)
        if slices is None:
            return None
        meter.reserve(slices.words)
        return compile_family(slices, meter)
