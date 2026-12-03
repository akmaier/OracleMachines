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
    joint_template: tuple = ()
    eligible_targets: int = 0
    templates_tried: int = 0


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


JOINT_TEMPLATES = ((16,32),(32,),(8,32))


def joint_fit(phase, defects, copies, meter, tables, basis, wanted, checks, weight):
    """Fix one slope per pair and solve for both opposite slopes and the selector quadratic."""
    logs,powers,traces = tables
    occupied = 0
    for point in defects:
        occupied |= point
    slot = ((occupied & -occupied).bit_length()-1)//6 if occupied else 0
    meter.visit('locate_joint_field_direction',64*(6+(12*copies+63)//64))
    if occupied >> (6*slot+6):
        return None
    values = [point >> (6*slot) for point in defects]
    coefficients = {}
    if occupied:
        # Polynomial interpolation on K*. Retain the positive representative 63.
        for exponent in range(1,64):
            coefficient = 0
            for t,value in enumerate(values):
                if value:
                    coefficient ^= powers[(logs[value]-exponent*logs[t])%63]
            if coefficient:
                coefficients[exponent] = coefficient
        meter.visit('interpolate_one_field_direction',63*64*18)
    if any(e.bit_count()>2 for e in coefficients):
        return None
    intrinsic = [e for e in coefficients if e.bit_count()==2 and not e & 1]
    if len(intrinsic)>2:
        return None
    first = intrinsic[0] if intrinsic else 0
    scale = coefficients.get(first,1)
    # Normalize the forbidden cubic coefficient by changing the label to rho*t.
    gamma = wanted & 63
    log_rho = logs[gamma]//21 if gamma else 0
    if gamma and powers[21*log_rho]!=gamma:
        raise AssertionError('the forbidden cubic coefficient must lie in GF(4)')
    log_scale = (logs[scale]-first*log_rho)%63
    linear = [0]*6
    for exponent,coefficient in coefficients.items():
        if exponent.bit_count()==1:
            for i in range(6):
                linear[i] ^= powers[(logs[coefficient]+exponent*i)%63]

    syndromes = set(binary_sums([row for row,_ in basis.values()]))
    meter.reserve(2600)
    errors = []
    for missed in combinations(range(1,64),weight):
        delta = wanted
        for t in missed:
            delta ^= checks[t]
        if delta in syndromes:
            meter.reserve(8)
            errors.append((missed,sum(1 << t for t in missed)))
        meter.visit('enumerate_optimal_field_targets',12+8*weight)
    other_pair = 0 if slot//2 else 1
    clean_slot = 2*other_pair
    common, definitions = {}, []
    def add(rows,columns,word,definition):
        if insert(rows,word,1 << len(columns),meter):
            columns.append(definition)
    for mask in range(1,64):
        if mask.bit_count()<=2:
            add(common,definitions,six.truth((mask,)),('selector',mask))
    for j in range(2,6):
        exponent = 3+(1 << j)
        for u in range(6):
            word = sum(traces[powers[(u+logs[t]*exponent)%63]] << t for t in range(1,64))
            add(common,definitions,word,(clean_slot+1,j,u))
    meter.visit('build_common_cubic_span',64*(21*8+24*18))
    if len(common)!=39:
        raise AssertionError('one clean pair must span the 18 attainable cubic coefficients')
    constant = phase & 1
    target = phase ^ (((1 << 64)-1) if constant else 0)
    for attempt,template in enumerate(JOINT_TEMPLATES,1):
        fixed = linear.copy()
        for exponent in template:
            for i in range(6):
                fixed[i] ^= powers[(log_scale+exponent*(log_rho+i))%63]
        effective = [f^b for f,b in zip(values,binary_sums(fixed))]
        variable, columns = common.copy(), definitions.copy()
        for j in range(6):
            exponents = [(logs[v]+((1 << j)-1)*logs[t])%63 if v else None
                         for t,v in enumerate(effective)]
            for u in range(6):
                word = sum(traces[powers[(v+u)%63]] << t for t,v in enumerate(exponents) if v is not None)
                add(variable,columns,word,(slot^1,j,u))
        meter.visit('build_joint_slope_span',64*(36*18+6*16))
        for missed,error in errors:
            remainder,choice = six.reduce_word(target ^ error,variable,meter)
            if remainder:
                continue
            slopes = [(fixed[i] << (6*slot)) | (powers[4*i%63] << (6*clean_slot)) for i in range(6)]
            selector = [0] if constant else []
            for bit in six.core.set_bits(choice):
                definition = columns[bit.bit_length()-1]
                if definition[0]=='selector':
                    selector.append(definition[1])
                else:
                    right,j,u = definition
                    for i in range(6):
                        slopes[i] ^= powers[(u+i*(1 << j))%63] << (6*right)
            meter.visit('decode_joint_field_slopes',64*(12+6*len(columns)))
            return NativeSolution(six.truth(selector),tuple(slopes),missed,len(basis),
                                  1 if occupied else 2,template,len(errors),attempt)
    return None


def solve_refinement(phase, defects, copies, meter, *, joint_slopes=True):
    """Construct a fit at the syndrome lower bound when either slope construction realizes it.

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

        if joint_slopes:
            with six.pencils.sums.workspace(meter):
                joint = joint_fit(phase,defects,copies,meter,(logs,powers,traces),basis,wanted,check,size)
            if joint is not None:
                return joint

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
