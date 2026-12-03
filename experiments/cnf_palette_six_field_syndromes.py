"""Fit arbitrary six-selector field refinements using two missing trace coefficients."""
from dataclasses import dataclass
from itertools import combinations

from . import cnf_palette_cubic_six_selector_field as six


def field_dot(a, b):
    value = 0
    while a and b:
        value ^= six.multiply(a & 63,b & 63)
        a >>= 6
        b >>= 6
    return value


def pair_product(point):
    value = 0
    while point:
        value ^= six.multiply(point & 63,(point >> 6) & 63)
        point >>= 12
    return value


def binary_sums(columns):
    values = [0]
    for column in columns:
        values.extend([point ^ column for point in values])
    return tuple(values)


@dataclass(frozen=True)
class NativeSolution:
    selector_truth: int
    slope_basis: tuple
    missed_labels: tuple
    obstruction_rank: int
    clean_pairs_used: int


def from_pure(terms, copies, meter):
    fit = six.nearest(terms,copies,meter)
    slopes = []
    for j in range(6):
        pairs = six.coordinates(fit,1 << j)
        slopes.append(sum((b | (c << 6)) << (12*i) for i,(b,c) in enumerate(pairs)))
    meter.visit('convert_field_fit',6*(240+80*len(fit.maps)))
    return NativeSolution(six.truth(fit.selector_terms),tuple(slopes),fit.missed_labels,0,
                          2 if fit.repair else 1)


def insert(basis, word, coefficient, meter):
    remaining, used = six.reduce_word(word,basis,meter)
    if remaining:
        basis[remaining.bit_length()-1] = remaining, coefficient ^ used
    return bool(remaining)


def solve_refinement(phase, defects, copies, meter):
    """Return a checked minimum-weight sign target when the available clean pairs realize it.

    phase and defects use canonical field labels. Each packed defect is the
    trace-linear coefficient on X_0,Y_0,X_1,Y_1,..., with affected pairs first.
    """
    if (copies < 2 or phase < 0 or phase.bit_length()>64 or len(defects)!=64 or defects[0]
            or any(v < 0 or v.bit_length()>12*copies for v in defects)):
        raise ValueError('invalid data refinement')
    dirty = (max(defects).bit_length()+11)//12
    with six.pencils.sums.workspace(meter):
        meter.reserve(6200+(100+100*dirty)*(1+(12*copies+63)//64))
        logs,powers,traces = six.field_tables(meter)
        # A nonzero label's two forbidden polynomial coefficients.
        check = [0]+[powers[-21*logs[t] % 63] | (powers[-27*logs[t] % 63] << 6) for t in range(1,64)]
        def syndrome(word):
            value = 0
            for bit in six.core.set_bits(word):
                value ^= check[bit.bit_length()-1]
            meter.visit('read_field_syndrome',6+8*word.bit_count())
            return value
        constant = phase & 1
        target = phase ^ (((1 << 64)-1) if constant else 0)
        for t in range(1,64):
            target ^= traces[six.multiply(pair_product(defects[t]),powers[-logs[t] % 63])] << t
        meter.visit('evaluate_field_defects',64*(100+80*dirty))
        # Modulo the clean code, b*c/t vanishes. The syndrome of a mixed
        # slope is therefore linear even on a pair with nonzero defects.
        basis, choices = {}, []
        for slot in range(2*dirty):
            other = [v >> (6*(slot ^ 1)) & 63 for v in defects]
            if not any(other):
                continue
            for j in range(6):
                exponents = [None if not other[t] else (logs[other[t]]+logs[t]*((1 << j)-1)) % 63
                             for t in range(64)]
                for u in range(6):
                    word = sum(1 << t for t,e in enumerate(exponents) if e is not None and traces[powers[(u+e)%63]])
                    if insert(basis,syndrome(word),1 << len(choices),meter):
                        choices.append((slot,j,u))
                    meter.visit('project_dirty_slope',64*12)
                if len(basis) == 5:
                    break
            if len(basis) == 5:
                break

        wanted = syndrome(target)
        for size in range(3):
            for missed in combinations(range(1,64),size):
                required = wanted
                for t in missed:
                    required ^= check[t]
                remaining, chosen = six.reduce_word(required,basis,meter)
                if not remaining:
                    break
            else:
                continue
            break
        else:
            raise AssertionError('the five-bit quotient has covering radius two')

        slopes = [0]*6
        for bit in six.core.set_bits(chosen):
            slot,j,u = choices[bit.bit_length()-1]
            for i in range(6):
                slopes[i] ^= powers[(u+i*(1 << j)) % 63] << (6*slot)
        added = binary_sums(slopes)
        # Now include the actual product on every dirty pair.
        word = phase ^ (((1 << 64)-1) if constant else 0) ^ sum(1 << t for t in missed)
        for t in range(1,64):
            product = pair_product(added[t] ^ defects[t])
            word ^= traces[six.multiply(product,powers[-logs[t] % 63])] << t
        if syndrome(word):
            raise AssertionError('chosen dirty slopes did not repair the syndrome')
        meter.visit('specialize_dirty_slopes',64*(100+100*dirty))

        clean_basis, generators = {}, []
        def add_word(value,generator):
            if insert(clean_basis,value,1 << len(generators),meter):
                generators.append(generator)
        for mask in range(1,64):
            if mask.bit_count() <= 2:
                add_word(six.truth((mask,)),('selector',mask))
        for i in range(2,6):
            for j in range(i,6):
                exponent = (1 << i)+(1 << j)-1
                for u in range(6):
                    values = sum(traces[powers[(u+logs[t]*exponent) % 63]] << t for t in range(1,64))
                    add_word(values,('trace',i,j,u))
        meter.visit('build_clean_field_code',64*(21*8+60*18))
        residual, selection = six.reduce_word(word,clean_basis,meter)
        if residual or len(clean_basis) != 58:
            raise AssertionError('the two zero coefficients must characterize the clean code')
        selector_terms = [0] if constant else []
        active = {}
        for bit in six.core.set_bits(selection):
            g = generators[bit.bit_length()-1]
            if g[0] == 'selector':
                selector_terms.append(g[1])
            else:
                _,i,j,u = g
                if i not in active:
                    group = dirty+len(active)
                    if group >= copies:
                        return None
                    active[i] = group
                    for l in range(6):
                        slopes[l] ^= powers[(l*(1 << i)) % 63] << (12*group)
                for l in range(6):
                    slopes[l] ^= powers[(u+l*(1 << j)) % 63] << (12*active[i]+6)
        meter.visit('restore_field_code_word',64*(12+6*len(generators)))
        return NativeSolution(six.truth(selector_terms),tuple(slopes),missed,len(basis),len(active))
