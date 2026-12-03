"""Reconstruct the scalar field and lift an exact six-selector repair from cubic coefficients."""
from dataclasses import dataclass
from itertools import combinations

from . import cnf_palette_cubic_six_selector_field as six
from . import cnf_palette_six_field_syndromes as codes

pencils, core = six.pencils, six.core
sums = pencils.sums


def anf_terms(table, width):
    values = list(table)
    for j in range(width):
        bit = 1 << j
        for i in range(len(values)):
            if i & bit:
                values[i] ^= values[i ^ bit]
    return tuple(i for i,v in enumerate(values) if v)


@dataclass(frozen=True)
class ScalarField:
    labels: tuple  # Old labels to the canonical polynomial-basis field.
    operators: tuple  # Multiplication matrices indexed by canonical field elements.
    polars: tuple  # Six generators, in the original order of the selector bits.
    first_inverse: tuple

    @property
    def words(self):
        d = len(self.first_inverse)
        return (72*d+192)*(2+(d+63)//64)


def scalar_field(slices, meter):
    """Certify that normalizing by the first nonzero difference yields GF(64)."""
    d = slices.data_bits
    if slices.selector_bits != 6 or d < 24 or d % 12:
        return None
    limbs = (d+63)//64
    axes = tuple(1 << i for i in range(d))
    with sums.workspace(meter):
        meter.reserve((106*d+512)*(3+limbs))
        polars = tuple(pencils.xor_rows(slices.polars[0],slices.polars[1 << j],meter,limbs)
                       for j in range(6))
        inverse = sums.dual_forms(polars[0],axes,meter,limbs)
        normalized = [tuple(sums.combine(inverse,col,meter,limbs) for col in polar) for polar in polars]
        matrices = [(0,)*d]
        for generator in normalized:
            matrices += [pencils.xor_rows(mat,generator,meter,limbs) for mat in matrices]
        # Multiplication by distinct scalars has distinct images on the unit vector e_0.
        index = {mat[0]:i for i,mat in enumerate(matrices)}
        if len(index) != 64:
            return None
        for generator in matrices[2:]:
            orbit = [1]
            for _ in range(6):
                orbit.append(sums.combine(generator,orbit[-1],meter,limbs))
            if orbit[6] != (orbit[1] ^ orbit[0]) or any(v not in index for v in orbit[:6]):
                continue
            labels_by_field = codes.binary_sums([index[v] for v in orbit[:6]])
            meter.visit('identify_field_labels',64*12)
            if len(set(labels_by_field)) != 64:
                continue
            # Verify the polynomial representation on the whole data space.
            # A root on a single probe vector alone could be spurious.
            power = axes
            for j in range(6):
                if power != matrices[labels_by_field[1 << j]]:
                    break
                power = tuple(sums.combine(generator,col,meter,limbs) for col in power)
            else:
                if power == pencils.xor_rows(generator,axes,meter,limbs):
                    labels = [0]*64
                    for field_element,label in enumerate(labels_by_field):
                        labels[label] = field_element
                    return ScalarField(tuple(labels),tuple(matrices[t] for t in labels_by_field),polars,inverse)
        return None


def section(slices, field, meter):
    """Remove five selector-pair/data coefficients and return the residual ten."""
    d = slices.data_bits
    limbs = (d+63)//64
    slopes = slices.slopes
    def defect(i,j):
        a,b = 1 << i,1 << j
        return slopes[0] ^ slopes[a] ^ slopes[b] ^ slopes[a|b]
    # A compatible shift is unique up to adding multiplication by t on one vector.
    # Fix its value on label 1 to zero. The other five values are then forced.
    shifts = (0,) + tuple(sums.combine(field.first_inverse,defect(0,j),meter,limbs) for j in range(1,6))
    remainder = []
    for i,j in combinations(range(1,6),2):
        predicted = (sums.combine(field.polars[i],shifts[j],meter,limbs)
                     ^ sums.combine(field.polars[j],shifts[i],meter,limbs))
        residual = predicted ^ defect(i,j)
        if residual:
            vector = sums.combine(field.first_inverse,residual,meter,limbs)
            remainder.append(((1 << i) | (1 << j),vector))
    return shifts,tuple(remainder)


def field_coordinates(field, traces, meter, preferred, *, pivot_preferred=False):
    """Return canonical hyperbolic coordinates of each binary data unit vector."""
    d = len(field.first_inverse)
    limbs = (d+63)//64
    axes = tuple(1 << i for i in range(d))
    with sums.workspace(meter):
        meter.reserve((20*d+384)*(3+limbs))
        scalar_basis = [field.operators[1 << j] for j in range(6)]
        label_by_field = {z:t for t,z in enumerate(field.labels)}
        polar_basis = []
        for j in range(6):
            rows = (0,)*d
            for bit in core.set_bits(label_by_field[1 << j]):
                rows = pencils.xor_rows(rows,field.polars[bit.bit_length()-1],meter,limbs)
            polar_basis.append(rows)
        trace_inverse = {sum(traces[six.multiply(a,1 << j)] << j for j in range(6)):a for a in range(64)}
        reciprocals = {a:next(b for b in range(1,64) if six.multiply(a,b)==1) for a in range(1,64)}
        meter.visit('prepare_trace_pairing',64*70*65)
        def images(u):
            return tuple(sums.combine(mat,u,meter,limbs) for mat in polar_basis)
        def pairing(rows,v):
            meter.visit('evaluate_field_pairing',6*(5+limbs))
            return trace_inverse[sum(core.parity(row & v) << j for j,row in enumerate(rows))]
        def scale(a, v):
            return sums.combine(field.operators[a],v,meter,limbs)

        binary_span, remaining = {}, []
        preferred = tuple(preferred)
        preferred_size = 0
        for index,axis in enumerate(preferred+axes):
            old_size = len(binary_span)
            core.insert_row(binary_span,axis,meter,limbs)
            if len(binary_span) != old_size:
                remaining.append(axis)
                if index<len(preferred):
                    preferred_size += 1
                for mat in scalar_basis[1:]:
                    core.insert_row(binary_span,sums.combine(mat,axis,meter,limbs),meter,limbs)
                if len(binary_span) != old_size+6:
                    raise AssertionError('short field orbit')
        columns = []
        while remaining:
            if pivot_preferred and preferred_size>=2:
                # Remove a nondegenerate plane spanned by two projected
                # intrinsic columns before placing any radical directions.
                for a in range(preferred_size-1):
                    rows = images(remaining[a])
                    b = next((j for j in range(a+1,preferred_size) if pairing(rows,remaining[j])),None)
                    if b is not None:
                        second = remaining.pop(b)
                        first = remaining.pop(a)
                        remaining[:0] = [first,second]
                        preferred_size -= 2
                        break
                else:
                    pivot_preferred = False
            # Handle defect vectors first so each consumes at most one pair.
            u = remaining.pop(0)
            u_rows = images(u)
            for i,v in enumerate(remaining):
                h = pairing(u_rows,v)
                if h:
                    break
            else:
                raise AssertionError('degenerate field pairing')
            v = scale(reciprocals[h],remaining.pop(i))
            v_rows = images(v)
            for i,w in enumerate(remaining):
                remaining[i] = w ^ scale(pairing(v_rows,w),u) ^ scale(pairing(u_rows,w),v)
            for direction in (u,v):
                columns.extend(sums.combine(mat,direction,meter,limbs) for mat in scalar_basis)
        dual = sums.dual_forms(columns,axes,meter,limbs)
        meter.visit('transpose_field_coordinates',d*d*(4+limbs))
        return tuple(sum(bool(row & axis) << i for i,row in enumerate(dual)) for axis in axes)


@dataclass(frozen=True)
class HiddenFieldFit:
    quadratic: sums.minima.LiftedQuadratic
    selectors: tuple
    missed_labels: tuple
    correlation: int
    dirty_pairs: int
    obstruction_rank: int
    clean_pairs_used: int
    joint_template: tuple = ()
    eligible_targets: int = 0
    templates_tried: int = 0
    orbit_parameters: tuple = ()
    prescribed_method: str = ''


def intrinsic_preference(field, residuals, meter):
    """Interpolate the ten intrinsic coefficient vectors in the recovered physical field."""
    logs,powers,_ = six.field_tables(meter)
    limbs = (len(field.first_inverse)+63)//64
    columns = []
    for exponent in range(2,63,2):
        if exponent.bit_count()!=2:
            continue
        column = 0
        for mask,vector in residuals:
            coefficient = 0
            for label,t in enumerate(field.labels):
                if label & mask==mask:
                    coefficient ^= powers[-exponent*logs[t]%63]
            if coefficient:
                column ^= sums.combine(field.operators[coefficient],vector,meter,limbs)
        if column:
            columns.append(column)
    meter.visit('interpolate_physical_field_columns',10*64*len(residuals)*18)
    return columns


def lift_field(slices, field, shifts, residuals, meter, *, joint_slopes=True, intrinsic=False):
    d = slices.data_bits
    limbs = (d+63)//64
    copies = d//12
    with sums.workspace(meter):
        meter.reserve((24*d+2048)*(3+limbs))
        _,_,traces = six.field_tables(meter)
        preferred = intrinsic_preference(field,residuals,meter) if intrinsic else [v for _,v in residuals]
        units = field_coordinates(field,traces,meter,preferred,pivot_preferred=intrinsic)
        native_shifts = [sums.combine(units,h,meter,limbs) for h in shifts]
        origins = codes.binary_sums(native_shifts)
        defects = [0]*64
        for mask,v in residuals:
            point = sums.combine(units,v,meter,limbs)
            # The symplectic partner of (X,Y) acts as the covector (Y,X).
            covector = 0
            for i in range(copies):
                xy = (point >> (12*i)) & 4095
                covector |= ((xy >> 6) | ((xy & 63) << 6)) << (12*i)
            for t,z in enumerate(field.labels):
                if (t & mask)==mask:
                    defects[z] ^= covector
        phase = [0]*64
        for t,z in enumerate(field.labels):
            correction = six.multiply(z,codes.pair_product(origins[t])) ^ codes.field_dot(defects[z],origins[t])
            phase[z] = slices.offsets[t] ^ traces[correction]
        terms = anf_terms(phase,6)
        meter.visit('recover_selector_phase',64*(100+160*copies+12*len(residuals)))
        if any(t.bit_count()>3 for t in terms):
            raise AssertionError('linear section produced a noncubic phase')
        if residuals or joint_slopes:
            phase_word = sum(value << t for t,value in enumerate(phase))
            fit = codes.solve_refinement(phase_word,defects,copies,meter,joint_slopes=joint_slopes)
            if fit is None:
                return None
        else:
            fit = codes.from_pure(terms,copies,meter)
        slope_values = codes.binary_sums(fit.slope_basis)
        mixed = []
        refinement = [codes.pair_product(v) for v in units]
        for j,h in enumerate(shifts):
            t = 1 << j
            z = field.labels[t]
            mask = slices.slopes[t] ^ slices.slopes[0] ^ sums.combine(field.polars[j],h,meter,limbs)
            for i,point in enumerate(units):
                correction = six.multiply(z,refinement[i]) ^ codes.field_dot(slope_values[z],point)
                mask ^= traces[correction] << i
            meter.visit('lift_native_mixed_slope',d*(100+240*copies))
            mixed.append(mask)
        signs = []
        missed = []
        for t,z in enumerate(field.labels):
            signs.append(((fit.selector_truth >> z) & 1) ^ traces[codes.field_dot(slope_values[z],origins[t])])
            if z in fit.missed_labels:
                missed.append(t)
        meter.visit('lift_native_selector_phase',64*(100+160*copies))
        if any(t.bit_count()>2 for t in anf_terms(signs,6)):
            raise AssertionError('physical selector correction has degree above two')
        q = slices.lift_coefficients(0,slices.slopes[0],mixed,signs,meter)
        free = slices.background.edges.arity-1-len(slices.forms)
        score = (1 << d) + ((63-2*len(missed)) << (d//2))
        dirty = (max(defects).bit_length()+11)//12
        return HiddenFieldFit(q,slices.forms[-6:],tuple(missed),score << free,dirty,
                              fit.obstruction_rank,fit.clean_pairs_used,fit.joint_template,
                              fit.eligible_targets,fit.templates_tried,fit.orbit_parameters,fit.prescribed_method)


def solve_slices(slices, meter, *, joint_slopes=True):
    with sums.workspace(meter):
        field = scalar_field(slices,meter)
        if field is None:
            return None
        meter.reserve(field.words)
        shifts, residuals = section(slices,field,meter)
        if joint_slopes=='intrinsic' or (joint_slopes is True and slices.data_bits>=96 and len(residuals)>=8):
            return lift_field(slices,field,shifts,residuals,meter,intrinsic=True)
        result = lift_field(slices,field,shifts,residuals,meter,joint_slopes=joint_slopes)
        if result is None and joint_slopes is True and len(residuals)>=2:
            return lift_field(slices,field,shifts,residuals,meter,intrinsic=True)
        return result


def recover(poly, meter, *, slope=0, constant=0):
    """Solve from physical cubic and quadratic coefficients and the affine part."""
    with sums.workspace(meter):
        law = core.factor(poly,meter)
        meter.reserve(law.words)
        slices = pencils.recover_slices(law,6,meter,slope=slope,constant=constant)
        if slices is None:
            return None
        meter.reserve(slices.words)
        return solve_slices(slices,meter)
