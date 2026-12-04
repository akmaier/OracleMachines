"""Fit arbitrary six-selector field refinements using two missing trace coefficients."""
from dataclasses import dataclass, replace
from itertools import combinations, product

from . import cnf_palette_cubic_six_selector_field as six
from . import cnf_palette_field_products as products
from . import cnf_palette_field_fiber as fiber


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
    orbit_parameters: tuple = ()
    prescribed_method: str = ''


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


def shared_data_misses(gamma, directions, tables, meter):
    """Exact score on marked X coordinates with a common GF(64) selector.

    Each row contains coefficients at exponents 6,12,18,20,24 in that order.
    The syndrome distance is attained on one direction with two total pairs,
    and on arbitrary one-sided marked directions with one unaffected pair.
    Three one-sided pairs suffice without an extra pair. With two marked
    directions the paired-span certificates cover specific exponent profiles.
    """
    logs,powers,trace = tables
    meter.visit('read_shared_phase',8)
    if not gamma:
        return 0
    ratio = None
    has_b = independent = False
    for a6,a12,a18,a20,a24 in directions:
        meter.visit('compare_shared_field_coefficients',48)
        if a20:
            return 0
        for a,b in ((a6,a12),(a18,a24)):
            has_b |= bool(b)
            if not a:
                independent |= bool(b)
                continue
            current = powers[(logs[b]-logs[a])%63] if b else 0
            if ratio is None:
                ratio = current
            elif ratio!=current:
                independent = True
    if ratio is None:
        return 1 if has_b else 2
    if independent or not ratio or logs[ratio]%3:
        return 0
    return trace[powers[(7*logs[ratio]+logs[gamma])%63]]


def canonical_ratios(support, ratios):
    """Return the least log-ratio tuple and the chart taking the input there."""
    differences = [e-support[0] for e in support[1:]]
    return min((tuple(((v << j)+3*h*d)%63 for v,d in zip(ratios,differences)),j,h)
               for j in range(6) for h in range(21))


def orbit_templates(support, coefficients, log_rho, logs, meter):
    first = support[0] if support else 0
    ratios = [(logs[coefficients[e]]-logs[coefficients[first]]+(first-e)*log_rho)%63
              for e in support[1:]]
    _,j,h = canonical_ratios(support,ratios)
    meter.visit('canonicalize_field_ratios',126*(16+12*len(ratios)))
    inverse = 1 << ((-j)%6)
    # Specialize the seed in the canonical chart and pull its coefficients back.
    for conjugate in range(6 if len(support)>=4 else 2):
        for rotation in range(7):
            powers = (8,16,32)
            weights = tuple(inverse*((logs[c] << conjugate)+3*(rotation-h)*(e-first))%63
                            for e,c in zip(powers,(1,2,3)))
            meter.visit('transport_weighted_field_template',96)
            yield powers,weights,(j,h,conjugate,rotation)


def joint_fit(phase, defects, copies, meter, tables, basis, wanted, checks, weight, leader, *, strategy=True):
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
    algebraic = strategy=='algebraic' or (strategy is True and len(intrinsic)>=4)
    dense_cubic = (algebraic or len(intrinsic)>3) and 20 in intrinsic
    if len(intrinsic)>4 and not dense_cubic and not algebraic and strategy!='enumerate':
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

    if algebraic and not dense_cubic:
        return algebraic_fit(phase,values,slot,linear,coefficients,leader,len(basis),tables,checks,meter)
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
    if dense_cubic:
        # With C=c*t^2 the product contributes c*t*P(t), a cubic.
        # The relative trace of c*a_20 supplies any forbidden cubic coefficient.
        templates = (((),(),()),)
    elif strategy=='enumerate':
        # A direct scan in the same normalized source chart, including zero weights.
        templates = (((8,16,32),tuple(logs[c] if c else None for c in coefficients),())
                     for coefficients in product(range(64),repeat=3))
    elif strategy=='orbit' or len(intrinsic)>=3:
        templates = orbit_templates(intrinsic,coefficients,log_rho,logs,meter)
    else:
        templates = ((template,(0,)*len(template),()) for template in JOINT_TEMPLATES)
    for attempt,(template,weights,action) in enumerate(templates,1):
        fixed = linear.copy()
        for exponent,coefficient in zip(template,weights):
            if coefficient is None:
                continue
            for i in range(6):
                fixed[i] ^= powers[(log_scale+coefficient+exponent*(log_rho+i))%63]
        effective = [f^b for f,b in zip(values,binary_sums(fixed))]
        variable, columns = common.copy(), definitions.copy()
        for j in ((1,) if dense_cubic else range(6)):
            exponents = [(logs[v]+((1 << j)-1)*logs[t])%63 if v else None
                         for t,v in enumerate(effective)]
            for u in range(6):
                word = sum(traces[powers[(v+u)%63]] << t for t,v in enumerate(exponents) if v is not None)
                add(variable,columns,word,(slot^1,j,u))
        right_powers = 1 if dense_cubic else 6
        meter.visit('build_joint_slope_span',64*right_powers*(6*18+16))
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
                                  1 if occupied else 2,template,len(errors),attempt,action)
    return None


def algebraic_fit(phase, values, slot, linear, coeffs, leader, rank, tables, checks, meter):
    """Attain the syndrome bound with two pairs for every one-direction support lacking t^20."""
    logs,powers,trace = tables
    missed,chosen,choices = leader
    meter.reserve(512)
    meter.visit('prepare_prescribed_field_fit',64*12+18*24)
    target = phase ^ sum(1 << t for t in missed)
    normalized = [v^l for v,l in zip(values,binary_sums(linear))]
    constant = phase & 1
    target ^= ((1 << 64)-1) if constant else 0

    def mul(a,b):
        return powers[(logs[a]+logs[b])%63] if a and b else 0
    def power(a,e):
        return powers[e*logs[a]%63] if a else 0
    def project(word,labels):
        value = 0
        for bit in six.core.set_bits(word):
            value ^= labels[bit.bit_length()-1]
        meter.visit('project_field_sign_word',12*word.bit_count()+8)
        return value
    def change(j,c):
        meter.visit('form_field_slope_change',64*24)
        return sum(trace[powers[(logs[v]+logs[c]+((1 << j)-1)*logs[t])%63]] << t
                   for t,v in enumerate(normalized) if v)
    def residual():
        word = target
        for j,c in enumerate(right):
            if c:
                word ^= change(j,c)
        return word

    right = [0]*6
    for bit in six.core.set_bits(chosen):
        opposite,j,u = choices[bit.bit_length()-1]
        if opposite!=(slot^1):
            raise AssertionError('opposite slope lies outside the marked pair')
        right[j] ^= powers[u]
    required = project(target,checks)
    if not required:
        right = [0,0,0,0,0,1]
        method = 'top_only'
    else:
        # With exponent 20 absent only core powers 4 and 16 can affect the syndrome.
        if right[0] or right[1] or right[3] or right[5]:
            raise AssertionError('unexpected active syndrome power')
        fourier = [[0]+[powers[-e*logs[t]%63] for t in range(1,64)] for e in (23,19,11)]
        meter.visit('acquire_field_pfaffian_rows',3*64*16)
        def pfaffian(word):
            value = 0
            for c,row in zip(right[2:5],fourier):
                if c:
                    value ^= mul(c,project(word,row))
            return value
        weights = [power(coeffs.get(e,0),2) for e in (12,10,6)]
        if any(weights):
            # The derivative in the top coefficient is D*z^2. The nonzero
            # field-linear functional D has binary rank six, the syndrome at most five.
            derivative = 0
            for c,w in zip(right[2:5],weights):
                derivative ^= mul(c,w)
            if not derivative:
                rows,derivatives = {},[]
                for index in range(18):
                    axis,u = divmod(index,6)
                    sy = project(change(axis+2,1 << u),checks)
                    rem,comb = six.reduce_word(sy,rows,meter)
                    comb ^= 1 << index
                    derivatives.append(mul(1 << u,weights[axis]))
                    if rem:
                        rows[rem.bit_length()-1] = rem,comb
                        continue
                    for bit in six.core.set_bits(comb):
                        derivative ^= derivatives[bit.bit_length()-1]
                    if derivative:
                        for bit in six.core.set_bits(comb):
                            j,k = divmod(bit.bit_length()-1,6)
                            right[j+2] ^= 1 << k
                        break
                if not derivative:
                    raise AssertionError('syndrome kernel failed to change the field derivative')
            value = pfaffian(residual())
            right[5] = power(mul(value,power(derivative,62)),32)
            method = 'top_pfaffian'
        else:
            # Here t^16 changes none of the three off-diagonal entries.
            # Make its multiplier H_12 nonzero using a syndrome-free slope.
            entry = project(residual(),fourier[2])
            if not entry:
                if coeffs.get(18):
                    right[3] = 1
                else:
                    for u in range(6):
                        if project(change(1,1 << u),fourier[2]):
                            right[1] = 1 << u
                            break
                entry = project(residual(),fourier[2])
            if not entry:
                raise AssertionError('nonzero syndrome requires an adjustable off-diagonal entry')
            right[4] ^= mul(pfaffian(residual()),power(entry,62))
            method = 'core_pfaffian'
    word = residual()
    if project(word,checks) or (required and pfaffian(word)):
        raise AssertionError('field construction failed its linear or polar checks')
    fit = products.minimum_products(word,6,tables,meter,fixed_right=right)
    if fit is None or fit.pairs>2:
        raise AssertionError('the prescribed-slope rank certificate failed to lift')
    spare = 2 if slot//2==0 else 0
    slopes = tuple((((col & 63)^l) << (6*slot)) | (((col >> 6) & 63) << (6*(slot^1)))
                   | ((col >> 12) << (6*spare)) for col,l in zip(fit.slope_basis,linear))
    selector = fit.selector_truth ^ (((1 << 64)-1) if constant else 0)
    return NativeSolution(selector,slopes,missed,rank,fit.pairs-1,prescribed_method=method)


def paired_span_fit(phase, defects, missed, rank, copies, tables, meter, initial_slopes=None, fiber_fallback=False):
    """Anchor two independent coefficient vectors and solve all opposite slopes linearly."""
    logs,powers,trace = tables
    occupied = 0
    for point in defects:
        occupied |= point
    slots = []
    mixed_mask = 0
    for pair in range(copies):
        axes = (occupied >> (12*pair)) & 4095
        if axes & 63 and axes >> 6:
            mixed_mask |= 4095 << (12*pair)
        elif axes:
            slots.append(2*pair+int(bool(axes >> 6)))
    if len(slots)<2:
        return None
    limit_anchors = fiber_fallback and (copies>=4 or (copies==3 and not mixed_mask))
    meter.reserve(1000+(160+24*len(slots))*(1+(12*copies+63)//64))
    if mixed_mask:
        if initial_slopes is None:
            return None
        frozen = tuple(point & mixed_mask for point in initial_slopes)
        for t,point in enumerate(binary_sums(frozen)):
            value = pair_product((point^defects[t]) & mixed_mask)
            if value:
                phase ^= trace[powers[(logs[value]-logs[t])%63]] << t
        meter.visit('freeze_two_sided_pivot_pairs',64*(100+100*copies))

    def multiply(a,b):
        return powers[(logs[a]+logs[b])%63] if a and b else 0

    values = [[(point >> (6*slot)) & 63 for point in defects] for slot in slots]
    def column(exponent):
        coefficients = []
        for row in values:
            value = 0
            for t in range(1,64):
                if row[t]:
                    value ^= powers[(logs[row[t]]-exponent*logs[t])%63]
            coefficients.append(value)
        meter.visit('interpolate_marked_field_column',64*20*len(slots))
        return coefficients

    anchors = {}
    for exponent in range(2,63,2):
        if exponent.bit_count()==2:
            coefficients = column(exponent)
            if any(coefficients):
                anchors[exponent] = coefficients
    linear = [column(1 << j) for j in range(6)]
    attempts = 0
    def charts():
        yield 0,0
        if len(anchors)!=4 or limit_anchors:
            return
        # Identify the two projective lines and normalize the two remaining
        # scalar ratios under selector scaling and field conjugation.
        groups = []
        for e,v in anchors.items():
            for f,base,pivot in groups:
                if all(multiply(a,v[pivot])==multiply(b,base[pivot]) for a,b in zip(base,v)):
                    break
            else:
                groups.append((e,v,next(i for i,c in enumerate(v) if c)))
        if len(groups)==2:
            # The census orders extra exponents by line, then exponent.
            ratios = []
            for f,base,pivot in groups:
                for e,v in anchors.items():
                    if e!=f and all(multiply(a,v[pivot])==multiply(b,base[pivot]) for a,b in zip(base,v)):
                        ratios.append(((logs[v[pivot]]-logs[base[pivot]])%63,e-f))
            _,j,h = min((tuple(((v << j)+h*d)%63 for v,d in ratios),j,h)
                        for j in range(6) for h in range(63))
            meter.visit('normalize_two_field_lines',378*52+len(slots)*512)
            for rotation in (h,(h+1)%63):
                if (j,rotation)!=(0,0):
                    yield j,rotation
    for conjugate,rotation in charts():
        inverse = 1 << ((-conjugate)%6)
        for e,f in combinations(anchors,2):
            first,second = anchors[e],anchors[f]
            pivot = next(k for k,v in enumerate(first) if v)
            meter.visit('compare_field_anchor_columns',32*len(slots))
            if all(multiply(a,second[pivot])==multiply(b,first[pivot]) for a,b in zip(first,second)):
                continue
            for weight in (2,4):
                for top,middle in ((e,f),(f,e)):
                    if limit_anchors and attempts:
                        return None
                    attempts += 1
                    transported = None
                    if conjugate or rotation:
                        transported = [powers[(rotation*(exponent-power)+log_weight)*inverse%63]
                                       for exponent,power,log_weight in ((top,32,0),(middle,4,0),
                                                                         (middle,8,logs[weight]),(middle,16,0))]
                        meter.visit('pull_back_field_anchor_weights',96)
                    fit = fit_fixed_columns(phase,defects,missed,rank,slots,anchors[top],anchors[middle],
                                            linear,tables,meter,attempts,weight,transported)
                    if fit is not None:
                        if mixed_mask:
                            return replace(fit,slope_basis=tuple(a|b for a,b in zip(fit.slope_basis,frozen)),
                                           prescribed_method='mixed_paired_span')
                        return fit
    return None


def fit_fixed_columns(phase, defects, missed, rank, slots, first, second, linear, tables, meter, attempts, weight, transported=None):
    """Solve the chosen minimum-error target with the two anchors fixed in the native chart."""
    logs,powers,trace = tables
    def multiply(a,b):
        return powers[(logs[a]+logs[b])%63] if a and b else 0
    # Cancel the binary-linear part, then anchor the two columns to
    # t^32 and t^4 + weight*t^8 + t^16 in their original data coordinates.
    slopes = []
    for t in (1,2,4,8,16,32):
        monomials = [powers[((1 << j)*logs[t])%63] for j in range(6)]
        seed = monomials[2] ^ multiply(weight,monomials[3]) ^ monomials[4]
        top = monomials[5]
        if transported:
            top = multiply(transported[0],top)
            seed = multiply(transported[1],monomials[2]) ^ multiply(transported[2],monomials[3]) ^ multiply(transported[3],monomials[4])
        point = 0
        for i,slot in enumerate(slots):
            v = multiply(first[i],top) ^ multiply(second[i],seed)
            for j,b in enumerate(monomials):
                v ^= multiply(linear[j][i],b)
            point |= v << (6*slot)
        slopes.append(point)
    fixed = binary_sums(slopes)
    meter.visit('specialize_two_field_columns',len(slots)*(64*12+6*160))

    values = [[((v^d) >> (6*s)) & 63 for v,d in zip(fixed,defects)] for s in slots]
    target = phase ^ sum(1 << t for t in missed)
    fit = fiber.free_slopes(target,values,[s^1 for s in slots],tables,meter)
    if fit is None:
        return None
    selector,partners = fit
    return NativeSolution(selector,tuple(a^b for a,b in zip(slopes,partners)),missed,rank,0,
                          (32,4,8,16),1,attempts,prescribed_method='paired_span')


def one_spare_fit(phase, defects, slopes, added, missed, rank, copies, tables, meter, *, mixed=False):
    """Reuse an occupied one-sided pair together with the last unused pair."""
    logs,powers,trace = tables
    occupied = 0
    for point in defects:
        occupied |= point
    slots,spare = [],None
    two_sided = False
    for pair in range(copies):
        axes = (occupied >> (12*pair)) & 4095
        if not axes:
            spare = pair
        elif axes & 63 and axes >> 6:
            if not mixed:
                return None
            two_sided = True
        else:
            slots.append(2*pair+int(bool(axes >> 6)))
    if spare is None or not slots or (not two_sided and len(slots)<2):
        return None
    slot = slots[0]
    values = [(point >> (6*slot)) & 63 for point in defects]
    def at_twenty(row):
        value = 0
        for t,v in enumerate(row):
            if v:
                value ^= powers[(logs[v]-20*logs[t])%63]
        return value
    a20 = at_twenty(values)
    shear = None
    if a20 and two_sided:
        if len(slots)<2:
            return None
        other = slots[1]
        other_values = [(point >> (6*other)) & 63 for point in defects]
        b20 = at_twenty(other_values)
        if b20:
            ratio = (logs[a20]-logs[b20])%63
            def shear(point):
                # P_i += d P_j and C_j += d C_i preserve the pair product.
                a = (point >> (6*other)) & 63
                b = (point >> (6*(slot^1))) & 63
                if a:
                    point ^= powers[(ratio+logs[a])%63] << (6*slot)
                if b:
                    point ^= powers[(ratio+logs[b])%63] << (6*(other^1))
                return point
            defects = [shear(point) for point in defects]
            slopes = [shear(point) for point in slopes]
            added = binary_sums(slopes)
            values = [(point >> (6*slot)) & 63 for point in defects]
        else:
            slot,values = other,other_values
        meter.visit('cancel_field_twenty_on_one_sided_axis',64*(72+12*copies))
        if at_twenty(values):
            raise AssertionError('field shear failed to cancel exponent twenty')
        a20 = 0
    meter.visit('select_one_sided_field_pair',64*(32+copies*8))
    mask = 4095 << (12*(slot//2))
    if a20:
        # A cubic selector phase is completely repairable on this axis alone.
        if missed:
            return None
        local_phase = phase
        others = [0]*6
    else:
        # Freeze the other syndrome contributions. The residual phase can
        # have higher degree, but its zero-error target is reachable here.
        local_phase = phase ^ sum(1 << t for t in missed)
        others = [v & ~mask for v in slopes]
        for t in range(1,64):
            product = pair_product((defects[t]^added[t]) & ~mask)
            if product:
                local_phase ^= trace[powers[(logs[product]-logs[t])%63]] << t
        meter.visit('freeze_other_field_pairs',64*(100+100*copies))
    local = solve_refinement(local_phase,values,2,meter,joint_slopes='algebraic')
    if local is None or local.missed_labels:
        return None
    lifted = tuple(original | ((col & 63) << (6*slot)) | (((col >> 6) & 63) << (6*(slot^1)))
                   | ((col >> 12) << (12*spare)) for original,col in zip(others,local.slope_basis))
    if shear is not None:
        lifted = tuple(shear(point) for point in lifted)
    return NativeSolution(local.selector_truth,lifted,missed,rank,local.clean_pairs_used,
                          prescribed_method='mixed_spare' if two_sided else 'one_spare')


def solve_refinement(phase, defects, copies, meter, *, joint_slopes=True):
    """Construct a fit at the syndrome lower bound when either slope construction realizes it.

    phase and defects use canonical field labels. Each packed defect is the
    trace-linear coefficient on X_0,Y_0,X_1,Y_1,..., with affected pairs first.
    'orbit' uses the weighted seed on sparse supports up to size four.
    'enumerate' scans weights directly. 'algebraic' constructs two pairs on
    every one-direction support using the prescribed-slope rank criterion.
    The default also solves opposite slopes together on multiple marked axes.
    'fiber' directly completes three quadratic or four arbitrary pairs.
    'low_fiber' also tries a joint low-slope certificate with two pairs.
    'four_columns' also certifies every four-independent-column two-pair chart.
    'cubic_quotient' completes the missing cubic bits when d_10,d_18 are independent.
    'rotated_row' also handles dependent middle columns with nonzero d_18.
    'trace_seed' also prescribes the high trace when d_18=0 and d_10 is nonzero.
    'outer_row' completes the four-exponent support even when both middle columns vanish.
    False selects the original separate-pair encoder for historical replays.
    """
    if (copies < 2 or phase < 0 or phase.bit_length()>64 or len(defects)!=64 or defects[0]
            or any(v < 0 or v.bit_length()>12*copies for v in defects)):
        raise ValueError('invalid data refinement')
    dirty = (max(defects).bit_length()+11)//12
    with six.pencils.sums.workspace(meter):
        meter.reserve(6200+(100+100*dirty)*(1+(12*copies+63)//64))
        direct_slots,occupied = [],0
        outer_row = joint_slopes is True or joint_slopes=='outer_row'
        trace_seed = outer_row or joint_slopes=='trace_seed'
        rotated_row = trace_seed or joint_slopes=='rotated_row'
        cubic_quotient = rotated_row or joint_slopes=='cubic_quotient'
        four_columns = cubic_quotient or joint_slopes=='four_columns'
        if joint_slopes in ('fiber','low_fiber','four_columns','cubic_quotient','rotated_row','trace_seed','outer_row'):
            prefer_three = joint_slopes!='fiber'
            direct_slots,occupied = fiber.select_slots(defects,copies,meter,allow_two=prefer_three,prefer_three=prefer_three)
            if not direct_slots:
                joint_slopes = True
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

        def try_joint(strategy):
            with six.pencils.sums.workspace(meter):
                return joint_fit(phase,defects,copies,meter,(logs,powers,traces),basis,wanted,check,size,
                                 (missed,chosen,choices),strategy=strategy)
        if joint_slopes and not direct_slots:
            joint = try_joint(joint_slopes)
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

        tables = logs,powers,traces
        def lift_fiber(slots,occupied,*,classified_only=False):
            if four_columns and len(slots)>2:
                # A certified subchart can keep every other pair at its
                # syndrome assignment. If it costs too much, use all slots.
                selected = []
                for index,slot in enumerate(slots):
                    pair = (occupied >> (12*(slot//2))) & 4095
                    if (pair & 63) and (pair >> 6):
                        selected.append(slot)
                        if len(selected)==2:
                            break
                meter.visit('select_two_mixed_pairs',(index+1)*(18+(12*copies+63)//64))
                if len(selected)==2:
                    with six.pencils.sums.workspace(meter):
                        fit = lift_fiber(selected,occupied,classified_only=True)
                    if fit is not None:
                        return fit
                if outer_row:
                    with six.pencils.sums.workspace(meter):
                        other = fiber.low_characters.cubic_slots(defects,copies,tables,meter)
                    if len(other)==2 and other!=selected:
                        fit = lift_fiber(other,occupied,classified_only=True)
                        if fit is None:
                            raise AssertionError('recognized cubic pairs failed their local lift')
                        return fit
            base = [d^a for d,a in zip(defects,added)]
            free_low = len(slots)==2 or (len(slots)==3 and any((occupied >> (6*(s^1))) & 63 for s in slots))
            fit = fiber.lift(word,base,slots,tables,check,meter,free_low=free_low,syndrome_rank=len(basis),
                             four_columns=four_columns,classified_only=classified_only,cubic_quotient=cubic_quotient,
                             rotated_row=rotated_row,trace_seed=trace_seed,outer_row=outer_row)
            if fit is None:
                return None
            selector,correction,method,attempts = fit
            lifted = tuple(a^b for a,b in zip(slopes,correction))
            used = 0
            for slope in lifted:
                used |= slope
            clean_pairs = 0
            for slot in slots:
                offset = 12*(slot//2)
                axes = (used >> offset) & 4095
                if not ((occupied >> offset) & 4095) and axes & 63 and axes >> 6:
                    clean_pairs += 1
            return NativeSolution(selector ^ (((1 << 64)-1) if constant else 0),lifted,missed,len(basis),clean_pairs,
                                  templates_tried=attempts,prescribed_method=method)
        if direct_slots:
            direct = lift_fiber(direct_slots,occupied)
            if direct is not None:
                return direct
            joint_slopes = True
            joint = try_joint(True)
            if joint is not None:
                return joint
        if joint_slopes:
            clean = products.minimum_products(word,6,(logs,powers,traces),meter)
            if clean is None:
                raise AssertionError('zero syndrome word is outside the clean code')
            if clean.pairs>copies-dirty:
                if copies>=3 and (joint_slopes is True or joint_slopes=='algebraic'):
                    spare = one_spare_fit(phase,defects,slopes,added,missed,len(basis),copies,
                                          (logs,powers,traces),meter,mixed=joint_slopes is True)
                    if spare is not None:
                        return spare
                if joint_slopes is True:
                    paired = paired_span_fit(phase,defects,missed,len(basis),copies,tables,meter,
                                             initial_slopes=slopes,fiber_fallback=True)
                    if paired is not None:
                        return paired
                    slots,occupied = fiber.select_slots(defects,copies,meter,allow_two=True)
                    if slots and slots!=direct_slots:
                        return lift_fiber(slots,occupied)
                return None
            result = tuple(v ^ (w << (12*dirty)) for v,w in zip(slopes,clean.slope_basis))
            selector = clean.selector_truth ^ (((1 << 64)-1) if constant else 0)
            return NativeSolution(selector,result,missed,len(basis),clean.pairs)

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
