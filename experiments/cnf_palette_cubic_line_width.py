"""Fit compatible explicit sign words on one cubic-row field direction at arbitrary width."""
from dataclasses import dataclass
from itertools import combinations

from . import cnf_palette_field_products as products
from .cnf_cell_continuation import workspace


@dataclass(frozen=True)
class LineFit:
    pairs: int
    slope_basis: tuple
    selector_truth: int


def fit(target, coefficients, tables, meter, *, separate=False):
    """The first left defect is t² L(t); coefficients describe the binary-linear L."""
    s = len(coefficients)
    size = 1 << s
    mask = size-1
    logs,powers,trace = tables
    if (s<4 or target<0 or target.bit_length()>size or len(powers)!=mask or
            len(trace)!=size or len(logs)!=size or any(c<0 or c>mask for c in coefficients)):
        raise ValueError('incompatible cubic line, truth word or field tables')
    with workspace(meter):
        meter.visit('inspect_line_profile',8+4*s)
        if not any(coefficients):
            clean = products.minimum_products(target,s,tables,meter)
            return None if clean is None else LineFit(clean.pairs,clean.slope_basis,clean.selector_truth)
        return _fit(target,coefficients,tables,meter,separate)


def _fit(target,coefficients,tables,meter,separate):
    s = len(coefficients)
    logs,powers,trace = tables
    size,mask = len(logs),len(powers)
    limbs = (size+63)//64
    def truth(bits):
        buf = bytearray((size+7)//8)
        for t,b in enumerate(bits):
            buf[t//8] |= b << (t%8)
        return int.from_bytes(buf,'little')

    rows = {}
    def reduce(word,tag):
        while word and word.bit_length()-1 in rows:
            v,w = rows[word.bit_length()-1]
            word ^= v
            tag ^= w
            meter.visit('eliminate_line_word',8+2*limbs+(s*s+63)//64)
        return word,tag
    def insert(word,tag):
        word,tag = reduce(word,tag)
        if word:
            rows[word.bit_length()-1] = word,tag
            meter.reserve(8+limbs+(s*s+63)//64)

    meter.reserve(8*size+(s*s+12)*limbs+4*s*s+32)
    cubic = False
    if not separate:
        raw = target.to_bytes((size+7)//8,'little')
        anf = [(raw[t//8] >> (t%8)) & 1 for t in range(size)]
        for j in range(s):
            for t in range(size):
                if t & (1 << j):
                    anf[t] ^= anf[t^(1 << j)]
        cubic = all(not v or t.bit_count()<=3 for t,v in enumerate(anf))
        meter.visit('recognize_cubic_line_target',size*(12+8*s))
    # Clean quotient coordinates: free selector, core polar/diagonal, top parity.
    for pattern in range(size):
        if pattern.bit_count()<=2:
            insert(truth((t & pattern)==pattern for t in range(size)),0)
            meter.visit('build_line_selector',size*12)
    core = [1 << i for i in range(2,s-1)]
    for i,e in enumerate(core[:1] if cubic else core):
        for d in core[i:]:
            for j in range(s):
                insert(truth(trace[powers[((e+d-1)*logs[t]+j)%mask]] if t else 0 for t in range(size)),0)
                meter.visit('build_line_clean_orbit',size*32)
    if not cubic:
        insert((1 << size)-2,0)

    # Tr(t L(t) C(t)) is the cross term. Keep tags only for C.
    linear = [0]
    for j in range(s):
        value = 0
        for i,c in enumerate(coefficients):
            if c:
                value ^= powers[(logs[c]+(1 << i)*j)%mask]
        linear += [value^old for old in linear]
    meter.visit('evaluate_line_coefficients',size*12+40*s*s)
    marks = []
    for i in range(s):
        e = (1 << i)+1
        for j in range(s):
            word = truth(trace[powers[(e*logs[t]+logs[v]+j)%mask]] if t and v else 0
                         for t,v in enumerate(linear))
            marks.append(word)
            insert(word,1 << (i*s+j))
            meter.visit('build_line_cross_terms',size*40)
    remainder,tag = reduce(target,0)
    if remainder:
        return None
    if not separate and not cubic and tag >> (2*s)==0:
        # Tr(t L(t) c sqrt(t)) = Tr(t³ c² L(t)²), a clean product with left slope t⁴.
        tag ^= 1 << (s*(s-1))
    right = [(tag >> (i*s)) & mask for i in range(s)]
    word = target
    for bit,col in enumerate(marks):
        if (tag >> bit)&1:
            word ^= col
    meter.visit('specialize_line_slope',s*s*(12+limbs))
    clean = products.minimum_products(word,s,tables,meter,fixed_right=None if separate or cubic else right)
    if clean is None:
        raise AssertionError('the chosen slope failed the clean quotient')
    if not separate and not cubic:
        if clean.pairs>s//2:
            raise AssertionError('the augmented polar exceeded its pair budget')
        return LineFit(clean.pairs,clean.slope_basis,clean.selector_truth)
    if cubic and clean.pairs>1:
        raise AssertionError('a compatible clean cubic needs at most one pair')
    slopes = []
    for j,col in enumerate(clean.slope_basis):
        value = 0
        for i,c in enumerate(right):
            if c:
                value ^= powers[(logs[c]+(1 << i)*j)%mask]
        slopes.append((col << (2*s)) | (value << s))
    meter.visit('restore_separate_line_pair',s*s*24)
    return LineFit(1+clean.pairs,tuple(slopes),clean.selector_truth)


def compact_cubic(target_terms,profiles,s,mul):
    """Fit a supplied cubic ANF with k one-sided marks and one spare.

    Each profile contains the s binary-basis images of L in the defect t² L(t).
    mul is multiplication in the supplied polynomial basis. No field-size table is needed.
    """
    if s<4 or any(len(row)!=s or any(v<0 or v.bit_length()>s for v in row) for row in profiles):
        raise ValueError('invalid field width or input profile')
    axes = [1 << j for j in range(s)]
    probes = [sum(bits) for d in range(4) for bits in combinations(axes,d)]
    quadratic = [t for t in probes if t.bit_count()<=2]
    index = {t:j for j,t in enumerate(quadratic)}
    terms = set()
    for term in target_terms:
        if term<0 or term.bit_length()>s or term.bit_count()>3:
            raise ValueError('expected cubic ANF in the supplied selector coordinates')
        terms.symmetric_difference_update((term,))
    trace_mask = 0
    for bit in axes:
        x = bit
        value = x
        for _ in range(1,s):
            x = mul(x,x)
            value ^= x
        if value not in (0,1):
            raise ValueError('the supplied arithmetic does not give a binary field trace')
        if value:
            trace_mask |= bit

    rows = {}
    reductions = 0
    for t in probes:
        subset = t
        row = rhs = 0
        while True:
            if subset in index:
                row |= 1 << index[subset]
            rhs ^= int(subset in terms)
            if not subset:
                break
            subset = (subset-1)&t
        bits = [j for j in range(s) if (t >> j)&1]
        factors = []
        for profile in profiles:
            value = 0
            for j in bits:
                value ^= profile[j]
            factors.append(mul(t,value))
        factors.append(mul(t,mul(t,t)))
        for k,factor in enumerate(factors):
            functional = sum(((mul(factor,b)&trace_mask).bit_count()%2)*b for b in axes)
            for j in bits:
                row |= functional << (len(quadratic)+(k*s+j)*s)
        while row:
            pivot = row.bit_length()-1
            if pivot not in rows:
                rows[pivot] = row,rhs
                break
            v,b = rows[pivot]
            row ^= v
            rhs ^= b
            reductions += 1
        else:
            if rhs:
                return None
    solution = 0
    for pivot,(v,rhs) in sorted(rows.items()):
        solution |= (rhs^((v&solution).bit_count()%2)) << pivot
    mask = (1 << s)-1
    slopes = [[(solution >> (len(quadratic)+(k*s+j)*s)) & mask for j in range(s)]
              for k in range(len(profiles)+1)]
    return dict(selector_terms=[t for j,t in enumerate(quadratic) if (solution >> j)&1],
                right_slopes=slopes,probes=len(probes),rank=len(rows),row_xors=reductions,
                columns=len(quadratic)+s*s*len(slopes))
