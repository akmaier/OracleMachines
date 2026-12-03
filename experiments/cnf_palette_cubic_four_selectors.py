"""Count, index and physically lift best quadratic fits on sixteen slices."""
from dataclasses import dataclass

from . import cnf_palette_cubic_three_selectors as three

pencils, core, sums = three.pencils, three.core, three.sums


@dataclass(frozen=True)
class PrefixSums:
    """Signed sums on every low-coordinate prefix, after fixing the other bits."""
    rows: tuple
    slope: int
    initial: tuple
    columns: tuple
    left_columns: tuple
    radicals: tuple
    exponents: tuple

    @property
    def words(self):
        n = len(self.rows)
        return (5*n+15)*(2+(n+63)//64)

    def bias(self, free, state):
        linear, left, offset = state
        if linear & self.radicals[free]:
            return 0
        pairs = left & linear & ((1 << free)-1)
        negative = offset ^ core.parity(pairs)
        return (-1 if negative else 1) << self.exponents[free]

    def set_high_bit(self, state, bit, high):
        linear, left, offset = state
        offset ^= ((self.slope >> bit) & 1) ^ core.parity(self.rows[bit] & high)
        return linear ^ self.columns[bit], left ^ self.left_columns[bit], offset


def prefix_sums(equation, meter):
    """Choose one symplectic basis preserving all nested coordinate prefixes."""
    rows = equation.edges.neighbors
    n = len(rows)
    limbs = (n+63)//64
    with sums.workspace(meter):
        meter.reserve((12*n+32)*(3+limbs))
        vectors = [1 << i for i in range(n)]
        images = list(rows)
        radical, pairs = [], []
        for i in range(n):
            v, image = vectors[i], images[i]
            for a, b in pairs:
                use_a = core.parity(image & vectors[b])
                use_b = core.parity(image & vectors[a])
                if use_a:
                    v ^= vectors[a]
                    image ^= images[a]
                if use_b:
                    v ^= vectors[b]
                    image ^= images[b]
            vectors[i], images[i] = v, image
            # The earliest paired radical may be added to later vectors
            # without changing the span of any earlier coordinate prefix.
            pivot = None
            for a in radical:
                if core.parity(image & vectors[a]):
                    if pivot is None:
                        pivot = a
                    else:
                        vectors[a] ^= vectors[pivot]
                        images[a] ^= images[pivot]
            meter.visit('extend_prefix_basis', (len(pairs)+len(radical)+1)*(18+7*limbs))
            if pivot is None:
                radical.append(i)
            else:
                pairs.append((pivot,i))
                radical.remove(pivot)

        mates = dict(pairs)
        closing = {b:a for a,b in pairs}
        columns, left_columns = [0]*n, [0]*n
        linear = left = open_mask = completed = 0
        radicals, exponents = [0], [0]
        for i, v in enumerate(vectors):
            bit = 1 << i
            right = 1 << mates[i] if i in mates else 0
            q = equation.edges.edge_parity(v,meter) ^ core.parity(equation.slope & v)
            if q:
                linear |= bit
                left |= right
            for physical in core.set_bits(images[i]):
                j = physical.bit_length()-1
                columns[j] |= bit
                left_columns[j] |= right
            if i in closing:
                open_mask ^= 1 << closing[i]
                completed += 1
            else:
                open_mask |= bit
            radicals.append(open_mask)
            exponents.append(i+1-completed)
            meter.visit('pack_prefix_signs', (images[i].bit_count()+3)*(8+4*limbs))
        return PrefixSums(rows, equation.slope, (linear,left,equation.constant), tuple(columns),
                          tuple(left_columns), tuple(radicals), tuple(exponents))


def completion_count(forms, states, free, meter):
    n = len(forms[0].rows)
    meter.visit('count_conditioned_alignments', (len(forms)+1)*(12+6*((n+63)//64)))
    signed = (1 << free) + sum(form.bias(free,state) for form,state in zip(forms,states))
    count, remainder = divmod(signed,len(forms)+1)
    if remainder or count < 0:
        raise AssertionError('invalid signed count of simultaneous zeros')
    return count


@dataclass(frozen=True)
class SimultaneousZeros:
    forms: tuple
    count: int

    @property
    def words(self):
        return 6 + sum(form.words+2 for form in self.forms)

    def decode(self, index, meter):
        if not 0 <= index < self.count:
            raise ValueError('alignment solution index out of range')
        n = len(self.forms[0].rows)
        limbs = (n+63)//64
        high = 0
        with sums.workspace(meter):
            meter.reserve((len(self.forms)+1)*(12+6*limbs))
            states = [form.initial for form in self.forms]
            for bit in reversed(range(n)):
                zero_count = completion_count(self.forms, states, bit, meter)
                if index >= zero_count:
                    index -= zero_count
                    states = [form.set_high_bit(state,bit,high) for form,state in zip(self.forms,states)]
                    meter.visit('set_conditioned_slope_bit', len(states)*(12+6*limbs))
                    high |= 1 << bit
            return high


def simultaneous_zeros(equations, meter):
    """Fourier expansion of the conjunction of quadratic equations over GF(2)."""
    if not equations:
        raise ValueError('expected at least one sign equation')
    n = len(equations[0].edges.neighbors)
    if any(len(eq.edges.neighbors) != n for eq in equations):
        raise ValueError('incompatible equation dimensions')
    limbs = (n+63)//64
    with sums.workspace(meter):
        meter.reserve((2*n+12)*(3+limbs))
        rows = (0,)*n
        slope = offset = 0
        forms = []
        # In Gray order the next character differs by one input equation.
        for step in range(1,1 << len(equations)):
            eq = equations[(step & -step).bit_length()-1]
            rows = pencils.xor_rows(rows,eq.edges.neighbors,meter,limbs)
            slope ^= eq.slope
            offset ^= eq.constant
            form = prefix_sums(sums.minima.LiftedQuadratic(core.Quadratic(rows),slope,offset),meter)
            meter.reserve(form.words+2)
            forms.append(form)
        count = completion_count(forms,[form.initial for form in forms],n,meter)
        return SimultaneousZeros(tuple(forms),count)


def sign_equations(slices, meter):
    if slices.selector_bits != 4:
        raise ValueError('four selectors required')
    weights = [65535] + [sum(1 << t for t in range(16) if t & (1 << j)) for j in range(4)]
    with sums.workspace(meter):
        equations = []
        for labels in weights:
            eq = three.alignment_equation(slices,meter,labels=labels)
            meter.reserve(eq.edges.words+6)
            equations.append(eq)
        return tuple(equations)


@dataclass(frozen=True)
class FourSelectorOptima:
    slices: pencils.SelectorSlices
    aligned: SimultaneousZeros

    @property
    def count(self):
        return 16*self.aligned.count

    @property
    def words(self):
        return self.slices.words + self.aligned.words + 8

    def lift(self, index, meter):
        if not 0 <= index < self.count:
            raise ValueError('four-selector quadratic index out of range')
        return three.lift_from_zero(self.slices,index & 15,self.aligned.decode(index >> 4,meter),meter)


def compile_family(slices, meter):
    with sums.workspace(meter):
        eqs = sign_equations(slices,meter)
        meter.reserve(sum(eq.edges.words+6 for eq in eqs))
        aligned = simultaneous_zeros(eqs,meter)
        if aligned.count == 0:
            raise AssertionError('four-selector rank and parity bounds force a positive count')
        return FourSelectorOptima(slices,aligned)


def recover(poly, meter, *, slope=0, constant=0):
    with sums.workspace(meter):
        law = core.factor(poly,meter)
        meter.reserve(law.words)
        slices = pencils.recover_slices(law,4,meter,slope=slope,constant=constant)
        if slices is None:
            return None
        meter.reserve(slices.words)
        return compile_family(slices,meter)
