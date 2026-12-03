"""Nearest quadratic for a supplied six-bit field label shared by >=2 data pairs.

The source is Tr(t * sum(x_i*y_i)) + g(t) over GF(64). Its six selector
bits and the field coordinates of its data are part of the description.
"""
from dataclasses import dataclass

from . import cnf_palette_cubic_pencils as pencils
from . import cnf_palette_cubic_three_selectors as three

core = pencils.core
SIZE = 64
MODULUS = 67
# (missed labels, alpha, u, v). The second factor has slopes
# t^8 + alpha*t^16 and u*t^8 + v*t^16. Its sign repairs degrees four and five.
REPAIRS = (((2,12),4,14,55), ((1,11),5,59,7), ((1,6),17,58,21))


def multiply(a, b):
    value = 0
    while b:
        if b & 1:
            value ^= a
        b >>= 1
        a <<= 1
        if a & SIZE:
            a ^= MODULUS
    return value


def field_tables(meter):
    # X is primitive for X^6 + X + 1. Check its order during acquisition.
    logs = [0]*SIZE
    powers = [1]
    for i in range(1,63):
        x = multiply(powers[-1],2)
        if x == 1:
            raise AssertionError('short period for the stated field basis')
        logs[x] = i
        powers.append(x)
    if multiply(powers[-1],2) != 1:
        raise AssertionError('invalid field generator')
    traces = [0]*SIZE
    for x in range(1,SIZE):
        for i in range(6):
            traces[x] ^= powers[(logs[x]*(1 << i)) % 63]
    if any(v not in (0,1) for v in traces):
        raise AssertionError('invalid absolute trace')
    meter.visit('acquire_six_bit_field', 12000)
    return logs,powers,traces


def truth(terms):
    return sum((sum((x & mask) == mask for mask in terms) % 2) << x for x in range(SIZE))


def reduce_word(word, basis, meter):
    selected = 0
    for pivot in sorted(basis,reverse=True):
        if word & (1 << pivot):
            row, combination = basis[pivot]
            word ^= row
            selected ^= combination
    meter.visit('reduce_selector_word', 12+18*len(basis))
    return word,selected


@dataclass(frozen=True)
class FieldFit:
    copies: int
    selector_terms: tuple
    # First factor has slopes t^4 and sum_j a_j*t^(2^j).
    maps: tuple
    repair: tuple
    missed_labels: tuple

    @property
    def correlation(self):
        m = 6*self.copies
        return (1 << (2*m)) + ((63-2*len(self.missed_labels)) << m)


def nearest(terms, copies, meter):
    if copies < 2 or any(t < 0 or t >= SIZE or t.bit_count() > 3 for t in terms):
        raise ValueError('expected >=2 field pairs and a cubic phase on six selectors')
    with pencils.sums.workspace(meter):
        meter.reserve(5100+len(terms))
        logs,powers,traces = field_tables(meter)
        target = truth(terms)
        meter.visit('read_selector_phase', SIZE*(6+5*len(terms)))
        # Match the flat slice. Its sign forces the constant of the fit.
        constant = target & 1
        if constant:
            target ^= (1 << SIZE)-1
        basis, generators = {}, []

        def append(word, definition):
            residual, prior = reduce_word(word,basis,meter)
            if residual:
                basis[residual.bit_length()-1] = residual, prior ^ (1 << len(generators))
                generators.append(definition)

        for mask in range(1,SIZE):
            if mask.bit_count() <= 2:
                append(truth((mask,)),('selector',mask))
        for j in range(2,6):
            exponent = 3+(1 << j)
            for u in range(6):
                word = sum(traces[powers[(u+logs[t]*exponent) % 63]] << t for t in range(1,SIZE))
                append(word,('mixed',j,1 << u))
        meter.visit('build_selector_code', SIZE*(21*8+24*18))
        if len(basis) != 39:
            raise AssertionError('expected 21 lower-degree and 18 attainable cubic coefficients')
        syndrome, selected = reduce_word(target,basis,meter)
        missed, repair = (), ()
        if syndrome:
            for labels,alpha,u,v in REPAIRS:
                # Expand the product of the two slopes and divide by t.
                coeffs = ((15,u),(23,v ^ multiply(alpha,u)),(31,multiply(alpha,v)))
                word = sum(1 << label for label in labels)
                for exponent,coeff in coeffs:
                    word ^= sum(traces[multiply(coeff,powers[(logs[t]*exponent) % 63])] << t
                                for t in range(1,SIZE))
                meter.visit('check_two_label_repair',SIZE*3*90)
                residual, combination = reduce_word(word,basis,meter)
                if residual == syndrome:
                    missed, repair = labels, (alpha,u,v)
                    selected ^= combination
                    break
            else:
                raise AssertionError('no two-label correction for a cubic phase')
        selector_terms = [0] if constant else []
        maps = []
        for i,g in enumerate(generators):
            if selected & (1 << i):
                if g[0] == 'selector':
                    selector_terms.append(g[1])
                else:
                    maps.append(g[1:])
        return FieldFit(copies,tuple(selector_terms),tuple(maps),repair,missed)


def coordinates(fit, t):
    """Linear data slopes on the two active field factors."""
    powers = [t]
    for _ in range(5):
        powers.append(multiply(powers[-1],powers[-1]))
    c = 0
    for j,coefficient in fit.maps:
        c ^= multiply(coefficient,powers[j])
    extra = (0,0)
    if fit.repair:
        alpha,u,v = fit.repair
        extra = (powers[3] ^ multiply(alpha,powers[4]), multiply(u,powers[3]) ^ multiply(v,powers[4]))
    return ((powers[2],c),extra)


def check_labels(terms, fit, meter):
    """Verify all signs by solving t*y=b on every named field slice."""
    with pencils.sums.workspace(meter):
        meter.reserve(512+len(terms)+len(fit.maps))
        _,_,traces = field_tables(meter)
        source, selector = truth(terms), truth(fit.selector_terms)
        missed = []
        for t in range(SIZE):
            sign = ((source ^ selector) >> t) & 1
            for b,c in coordinates(fit,t):
                if t:
                    # Check using field multiplication directly, independently of logs.
                    y = next(y for y in range(SIZE) if multiply(t,y) == b)
                    meter.visit('check_field_solution', (y+2)*72)
                    sign ^= traces[multiply(c,y)]
                elif b or c:
                    raise AssertionError('flat slice has an uncancelled slope')
            meter.visit('check_field_maps', 256+100*len(fit.maps)+8*fit.copies)
            if sign:
                missed.append(t)
        if tuple(missed) != fit.missed_labels:
            raise AssertionError('physical field signs disagree with the returned fit')
        m = 6*fit.copies
        score = (1 << (2*m)) + sum((-1 if t in missed else 1) << m for t in range(1,SIZE))
        if score != fit.correlation:
            raise AssertionError('incorrect physical correlation')
        return score


def hidden_obstruction(slices, meter, *, equations=None):
    """Linear dependencies of all physical chart signs, with monomials treated as free."""
    if slices.selector_bits != 6:
        raise ValueError('six selectors required')
    n = 6*slices.data_bits
    row_bytes = (n+7)//8
    limbs = ((n+1)*row_bytes+15)//8
    with pencils.sums.workspace(meter):
        meter.reserve(72*(limbs+9)+12*n)
        basis, dependencies = {}, []
        constants = 0
        selector_monomials = [t for t in range(64) if t.bit_count() <= 2]
        for t in range(64):
            eq = (three.alignment_equation(slices,meter,labels=1 << t)
                  if equations is None else equations[t])
            constants |= eq.constant << t
            coefficients = [eq.slope]+list(eq.edges.neighbors)
            packed = int.from_bytes(b''.join(v.to_bytes(row_bytes,'little') for v in coefficients),'little')
            selector_row = sum(((mask & t)==mask) << j for j,mask in enumerate(selector_monomials))
            row = (packed << len(selector_monomials)) | selector_row
            combination = 1 << t
            meter.visit('pack_mixed_slope_constraints', 8*limbs+8*n+144)
            while row:
                pivot = row.bit_length()-1
                if pivot not in basis:
                    basis[pivot] = row,combination
                    break
                old,weight = basis[pivot]
                row ^= old
                combination ^= weight
                meter.visit('reduce_mixed_slope_constraint', 10+4*limbs)
            if not row:
                dependencies.append(combination)
        def syndrome(word):
            return sum(core.parity(word & v) << i for i,v in enumerate(dependencies))
        target = syndrome(constants)
        singles = [t for t in range(1,64) if syndrome(1 << t)==target]
        meter.visit('check_single_label_changes', 65*(6*len(dependencies)+4))
        return dict(dependencies=dependencies, syndrome=target, single_repairs=singles,
                    minimum_misses_lower_bound=0 if not target else (1 if singles else 2))
