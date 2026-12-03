"""Recover Boolean polynomials on anonymous four-symbol shores and restrict their monomials."""
from dataclasses import dataclass

from . import cnf_palette_count_layer as single

indexed = single.indexed


def cancel_terms(terms, limbs, meter):
    """Combine equal square-free monomials over GF(2), with deterministic sorting cost."""
    count = len(terms)
    meter.visit('cancel_anf_duplicates', (limbs+2)*count*(count.bit_length()+3)+2)
    terms.sort()
    normalized = []
    for term in terms:
        if normalized and normalized[-1] == term:
            normalized.pop()
        else:
            normalized.append(term)
    return tuple(normalized)


class ParityPlane:
    """Common color domains for the upper parity plane and a low-bit correction."""

    def has_scope(self, masks, meter):
        """Does one color admit at least one forbidden tuple on these shores?"""
        n = self.arity
        if len(masks) != n:
            raise ValueError('expected one symbol mask per shore')
        limbs = (n+63)//64
        with indexed.workspace(meter):
            meter.reserve(24*limbs + 18)
            forced = free = slope = offset = flexible_zero = flexible_one = 0
            for i,mask in enumerate(masks):
                meter.visit('read_quadratic_domain', 14 + 8*limbs)
                if mask < 0 or mask > 15:
                    raise ValueError('symbol masks must use only the four shore symbols')
                if not mask:
                    return False
                zero, one = mask & 3, mask >> 2
                bit = 1 << i
                if not zero:
                    forced |= bit
                elif one:
                    free |= bit
                # Pick low zero when available. Alternatives are recorded separately.
                offset ^= int(zero == 2)
                if (zero == 2) != (one == 2):
                    slope |= bit
                if zero == 3:
                    flexible_zero |= bit
                if one == 3:
                    flexible_one |= bit

            meter.visit('restrict_upper_parity', 8 + 14*limbs)
            pivot = free & -free
            base = forced
            if base.bit_count()%2:
                if not pivot:
                    return False
                base |= pivot
            rest = free ^ pivot
            if (flexible_zero & ~base) or (flexible_one & base):
                return True
            if rest and free & (flexible_zero | flexible_one):
                return True
            return self._restricted(base, pivot, rest, slope, offset, meter)

    def point(self, colors, meter):
        n = self.arity
        if len(colors) != 4*n:
            raise ValueError('expected four symbols per shore')
        with indexed.workspace(meter):
            meter.reserve(3*n + 12)
            # The last shore often rules out colors. Process only colors present there.
            for color in indexed.DIGITS:
                meter.visit('read_quadratic_output', 4)
                if color not in colors[-4:]:
                    continue
                masks = []
                for i in range(0,4*n,4):
                    meter.visit('collect_quadratic_color', 12)
                    mask = sum((c == color) << j for j,c in enumerate(colors[i:i+4]))
                    if not mask:
                        break
                    masks.append(mask)
                else:
                    if self.has_scope(masks,meter):
                        return False
        return True


@dataclass(frozen=True)
class Polynomial(ParityPlane):
    arity: int
    # Supports of nonlinear square-free monomials. Affine terms live in the binding.
    terms: tuple

    @property
    def words(self):
        return 6 + len(self.terms)*(1+(self.arity+63)//64)

    def value(self, ones, meter):
        limbs = (self.arity+63)//64
        meter.visit('evaluate_anf_monomials', 3 + len(self.terms)*(3+2*limbs))
        return sum((term & ones) == term for term in self.terms)%2

    def restricted_terms(self, base, pivot, rest, slope, offset, meter):
        """Return the exact restricted ANF in the unshifted free upper coordinates."""
        limbs = (self.arity+63)//64
        with indexed.workspace(meter):
            meter.reserve(16*limbs+16)
            meter.visit('partition_anf_free_bits', 3+2*limbs)
            free = pivot | rest
            forced_zero = ~(base | free)
            linear = slope & rest
            if slope & pivot:
                linear ^= rest
            expanded = []
            affine_count = linear.bit_count()+1
            meter.reserve(affine_count*(limbs+4))
            meter.visit('restrict_anf_low_parity', (affine_count+1)*(5+4*limbs))
            if offset ^ ((base & slope).bit_count()%2):
                expanded.append(0)
            while linear:
                bit = linear & -linear
                expanded.append(bit)
                linear ^= bit
            for term in self.terms:
                meter.visit('restrict_anf_source_term', 9+5*limbs)
                if term & forced_zero:
                    continue
                support = term & rest
                if not term & pivot:
                    meter.reserve(limbs+4)
                    expanded.append(support)
                    continue
                # z_p = base_p XOR parity(rest). Boolean powers satisfy z_i^2=z_i.
                extensions = rest ^ support
                copies = extensions.bit_count()+1
                meter.reserve(copies*(limbs+4))
                meter.visit('expand_anf_parity_pivot', copies*(7+5*limbs))
                if bool(base & pivot) ^ (support.bit_count()%2):
                    expanded.append(support)
                while extensions:
                    bit = extensions & -extensions
                    expanded.append(support | bit)
                    extensions ^= bit

            return cancel_terms(expanded,limbs,meter)

    def choose_pivot(self, base, pivot, rest, slope, offset, meter):
        """Use the absent output, or minimize the number of terms before cancellation."""
        free = pivot | rest
        output = 1 << (self.arity-1)
        if free & output:
            return output
        limbs = (self.arity+63)//64
        with indexed.workspace(meter):
            meter.reserve(self.arity + 12*limbs + 12)
            meter.visit('score_anf_pivots', self.arity + 8*limbs+9)
            scores = [0]*self.arity
            q = free.bit_count()
            parity = bool(base & pivot)
            forced_zero = ~(base | free)
            for term in self.terms:
                meter.visit('score_anf_pivots', 8+4*limbs)
                if term & forced_zero:
                    continue
                members = term & free
                u = members.bit_count()
                extra = q-u + (parity ^ ((u-1)%2))-1
                while members:
                    meter.visit('score_anf_pivots', 6+3*limbs)
                    bit = members & -members
                    members ^= bit
                    scores[bit.bit_length()-1] += extra
            slope_size = (slope & free).bit_count()
            constant = offset ^ ((base & ~pivot & slope).bit_count()%2)
            best = None
            selected = pivot
            while free:
                meter.visit('score_anf_pivots', 9+4*limbs)
                bit = free & -free
                free ^= bit
                score = scores[bit.bit_length()-1]
                if slope & bit:
                    score += q-slope_size + (constant ^ parity)
                else:
                    score += slope_size + constant
                if best is None or score < best:
                    best,selected = score,bit
            return selected

    def _restricted(self, base, pivot, rest, slope, offset, meter):
        # A nonconstant multilinear polynomial assumes both values on the Boolean cube.
        meter.visit('check_anf_base', 4+2*((self.arity+63)//64))
        if self.value(base,meter) ^ ((base & slope).bit_count()%2) ^ offset == 0:
            return True
        if not rest:
            return False
        # Prefer eliminating the temporary output. It occurs in no stored monomial.
        free = pivot | rest
        new_pivot = self.choose_pivot(base,pivot,rest,slope,offset,meter)
        meter.visit('choose_anf_parity_pivot', 6+6*((self.arity+63)//64))
        if base & pivot:
            base = (base ^ pivot) | new_pivot
        return self.restricted_terms(base,new_pivot,free ^ new_pivot,slope,offset,meter) != (0,)


def descriptions(table, k, meter, *, max_degree=3):
    """Boolean Möbius transform, followed by exact degree admission and affine binding."""
    n = 1 << k
    if len(table) != n or max_degree < 0:
        raise ValueError('expected a k-bit table and a nonnegative degree cap')
    limbs = (k+64)//64
    chunks = (n+63)//64
    byte_count = (n+7)//8
    with indexed.workspace(meter):
        meter.reserve(2*byte_count + 10*chunks + 12*limbs + 32)
        meter.visit('pack_anf_truth', 8*n + 3*chunks)
        packed = bytearray(byte_count)
        for x,value in enumerate(table):
            packed[x//8] |= value << (x%8)
        coefficients = int.from_bytes(packed,'little')
        for i in range(k):
            step = 1 << i
            width = 2*step
            meter.visit('build_anf_butterfly', 4+3*((width+63)//64))
            lower = (1 << step)-1
            while width < n:
                width *= 2
                meter.visit('build_anf_butterfly', 4+3*((width+63)//64))
                lower |= lower << (width//2)
            meter.visit('transform_anf_axis', 5*chunks+4)
            coefficients ^= (coefficients & lower) << step

        meter.visit('read_anf_coefficients', 4*byte_count+3*chunks)
        constant = coefficients & 1
        slope = 0
        terms = []
        for i,byte in enumerate(coefficients.to_bytes(byte_count,'little')):
            while byte:
                bit = byte & -byte
                byte ^= bit
                support = 8*i+bit.bit_length()-1
                degree = support.bit_count()
                meter.visit('classify_anf_monomial', 9+4*limbs)
                if degree > max_degree:
                    return
                if degree == 1:
                    slope |= support
                elif degree > 1:
                    meter.reserve(limbs+3)
                    terms.append(support)
        yield k,0,Polynomial(k+1,tuple(terms)),slope,constant


def recover(scopes, arity, meter):
    return single.recover_count_rule(scopes,arity,meter,descriptions)
