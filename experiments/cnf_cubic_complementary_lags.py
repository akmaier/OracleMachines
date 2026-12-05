"""Invert a sparsely dilated signed band from its root and one-lift quartic observations."""
from dataclasses import dataclass

from .cnf_cubic_dilated_limits import clean_score, sparse_gaps, sparse_transfer
from .cnf_cubic_fivefold_quartic import MARK, child, child_blocks, trace_rows
from .cnf_cubic_pair_mark_decoder import _checked_band_counts, recover_pair_mark_first_lift, sparse_subgroup_stride
from .cnf_cubic_pair_run_lengths import marked_runs
from .cnf_cubic_pair_trace_rows import quartic_at_two


@dataclass(frozen=True)
class SparseLagChart:
    sign: int
    spacing: int
    ones: int
    skew: tuple
    crossings: tuple  # nonzero subgroup lags, starting at lag one


@dataclass(frozen=True)
class LagRecovery:
    status: str
    word: tuple = ()
    spacing: int = 0
    lift_signs: tuple = ()
    last_lag: int = 0


def lag_chart(band, work):
    counts = _checked_band_counts(band, work)
    if counts is None:
        return None
    sign, skew, crossings = counts
    stride = sparse_subgroup_stride(len(skew), crossings, work)
    if stride is None or crossings[0] >= len(skew)//stride:
        return None
    work.charge(2*(len(skew)//stride))
    return SparseLagChart(sign, stride, crossings[0], tuple(skew[::stride]), tuple(crossings[stride-1::stride]))


def quadratic(ones, skew, crossings, shift, work):
    """Root coefficient of t**2 from the coarse signed band, without a representative word."""
    value = 3*ones+2
    for s, c in zip(skew[1:], crossings):
        value = (value << shift)-9*(ones-c)+3*s
    work.charge(5*len(skew)+4)
    return ((value << shift)-12*ones-4)//4


def quadratic_pair(chart, work):
    h = len(chart.skew)
    shift = 2*chart.spacing
    base = quadratic(chart.ones, chart.skew, chart.crossings, shift, work)
    # Both legal first separators give the same band. Only its nonzero lags enter the sum.
    lifted = tuple(5*chart.crossings[j % h-1]+2*(1+chart.skew[j % h]) if j % h else 1
                   for j in range(1, 5*h))
    work.charge(25*h)
    return base, quadratic(5*chart.ones+2, chart.skew*5, lifted, shift, work)


def skew_layout(chart, work):
    """Fix the forced sites and price the remaining equal mirrored pairs by their weight."""
    h = len(chart.skew)
    word = [0]*h
    free = []
    remaining = chart.ones
    for j in range(1, (h+1)//2):
        s = chart.skew[j]
        if s:
            word[j], word[-j] = int(s < 0), int(s > 0)
            remaining -= 1
        else:
            free.append(j)
    if h % 2 == 0:
        word[h//2] = remaining % 2
        remaining -= word[h//2]
    work.charge(5*h+6)
    if remaining % 2 or not 0 <= remaining <= 2*len(free):
        return None
    return word, free, remaining//2


def rounded_coefficients(chart, base_quartic, lift_quartic, last, work):
    """Recover the first last+1 integer digits of 64*(1+q**(-h))**2 times the center."""
    h = len(chart.skew)
    shift = 2*chart.spacing
    a, b = quadratic_pair(chart, work)
    c = (1 << (shift*h))+1
    d = (1 << (shift*5*h))+1
    root_score = 2*c*base_quartic-a*a
    lift_score = 2*d*lift_quartic-b*b
    numerator = 8*(lift_score*c*c-root_score*d*d)
    denominator = d*d << (shift*(2*h-last))
    work.charge(24)
    return unpack_digits(numerator, denominator, shift, last, work)


def unpack_digits(numerator, denominator, shift, last, work):
    packed = (2*numerator+denominator)//(2*denominator)
    q = 1 << shift
    digits = [0]*(last+1)
    for j in range(last, 0, -1):
        digit = packed & (q-1)
        if digit >= q//2:
            digit -= q
        digits[j] = digit
        packed = (packed-digit) >> shift
    digits[0] = packed
    work.charge(4+7*last)
    return digits


def lag_remainder(chart, digits, j):
    pair_sum = 2*(chart.ones-chart.crossings[j-1])-chart.skew[j]
    return divmod(digits[j]-36*pair_sum, 27)


def recover_lag_word(chart, digits, layout, work):
    word, free, needed = layout
    h = len(word)
    unresolved = []
    for j in free:
        if h-j >= len(digits):
            unresolved.append(j)
            continue
        a, rem_a = lag_remainder(chart, digits, j)
        b, rem_b = lag_remainder(chart, digits, h-j)
        pair_sum = 2*(chart.ones-chart.crossings[j-1])-chart.skew[j]
        v = (2*(a+b-(chart.ones-2)*pair_sum)-pair_sum) % 3
        work.charge(21)
        if rem_a or rem_b or v == 1:  # Both members of this mirrored pair must agree.
            return None
        word[j] = word[-j] = v//2
        needed -= word[j]
    if needed not in (0, len(unresolved)):
        return None
    for j in unresolved:
        word[j] = word[-j] = int(needed > 0)
    work.charge(5*len(free)+h)
    return tuple(word[1:])


def _prepare(band, work):
    chart = lag_chart(band, work)
    if chart is None:
        return LagRecovery('outside sparse chart')
    layout = skew_layout(chart, work)
    if layout is None:
        return LagRecovery('incompatible')
    _, free, needed = layout
    last = len(chart.skew)-free[1] if 0 < needed < len(free) else 0
    if last and (1 << (2*chart.spacing)) < (1 << 18)*(chart.ones+1)**4:
        return LagRecovery('spacing below certificate', spacing=chart.spacing, last_lag=last)
    return chart, layout, last


def _candidate(chart, layout, digits, work):
    h = len(chart.skew)
    if digits and digits[0] != -9*(2*chart.ones+1):
        return None
    word = recover_lag_word(chart, digits, layout, work)
    if word is None:
        return None
    # Rebuild the directed crossings inside the subgroup. Off-subgroup lags were checked in lag_chart.
    bits = sum(bit << j for j, bit in enumerate(word, 1))
    other = ((1 << h)-2) ^ bits
    work.charge(10*h)
    for j, crossing in enumerate(chart.crossings, 1):
        if (((bits << j) | (bits >> (h-j))) & other).bit_count() != crossing:
            return None
    gaps, tail = sparse_gaps(word)
    matrix = sparse_transfer(1 << (2*chart.spacing), gaps, tail, work)
    work.charge(3*h+5)
    return word, matrix


def recover_sparse_density(band, tick, bits, work):
    """Invert a dyadic bin of the physical limiting density. Check its necessary root enclosure."""
    if type(bits) is not int or bits < 0 or type(tick) is not int:
        return LagRecovery('incompatible')
    prepared = _prepare(band, work)
    if isinstance(prepared, LagRecovery):
        return prepared
    chart, layout, last = prepared
    shift = 2*chart.spacing
    h = len(chart.skew)
    power = 1 << (shift*h)
    digits = []
    if last:
        if bits < shift*last+12:
            return LagRecovery('precision below certificate', spacing=chart.spacing, last_lag=last)
        numerator = 64*tick*(power+1)**2
        denominator = 1 << (bits+shift*(2*h-last))
        digits = unpack_digits(numerator, denominator, shift, last, work)
    result = _candidate(chart, layout, digits, work)
    if result is None:
        return LagRecovery('incompatible')
    word, matrix = result
    if not last:
        return LagRecovery('identified by band', word, chart.spacing)
    denominator = 4*(power+1)**2*power
    center = clean_score(matrix, work)*power
    radius = 320*(5*(2*chart.ones+1))**4*(power+1)**2
    work.charge(20)
    if ((center+radius) << bits) < tick*denominator or ((center-radius) << bits) >= (tick+1)*denominator:
        return LagRecovery('incompatible')
    return LagRecovery('enclosure match', word, chart.spacing, last_lag=last)


def recover_sparse_lag_quartics(band, base_quartic, lift_quartic, work):
    """Recover the oriented coarse support and every compatible first sign, checking both scalars."""
    prepared = _prepare(band, work)
    if isinstance(prepared, LagRecovery):
        return prepared
    chart, layout, last = prepared
    m = len(chart.skew)*chart.spacing
    for scalar, size in ((base_quartic, m), (lift_quartic, 5*m)):
        if type(scalar) is not int or scalar < 0 or scalar.bit_length() > 2*size+4*(2*size).bit_length()+2:
            return LagRecovery('incompatible')
    digits = rounded_coefficients(chart, base_quartic, lift_quartic, last, work) if last else []
    result = _candidate(chart, layout, digits, work)
    if result is None:
        return LagRecovery('incompatible')
    word, matrix = result
    if trace_rows(MARK, matrix, work)[2] != base_quartic:
        return LagRecovery('incompatible')
    blocks = child_blocks(matrix, work)
    signs = tuple(s for s in (1, -1) if trace_rows(MARK, child(matrix, blocks, s, work), work)[2] == lift_quartic)
    if not signs:
        return LagRecovery('incompatible')
    return LagRecovery('verified', word, chart.spacing, signs, last)


def recover_sparse_quartics(band, base_quartic, lift_quartic, work):
    """Use the exact carry inverse when the spacing is too small for complementary-lag rounding."""
    lag_result = recover_sparse_lag_quartics(band, base_quartic, lift_quartic, work)
    if lag_result.status != 'spacing below certificate':
        return lag_result
    m = (len(band)+1)//2
    if type(base_quartic) is not int or base_quartic < 0 or base_quartic.bit_length() > 2*m+4*(2*m).bit_length()+2:
        return LagRecovery('incompatible')
    lifted = recover_pair_mark_first_lift(band, lift_quartic, work)
    if lifted is None:
        return LagRecovery('incompatible')
    # The sparse orientation starts and ends in 0, so it is the lexicographically least parent.
    word, = lifted.representatives
    parent = word[:m-1]
    k = lag_result.spacing
    work.charge(6*m)
    if any(bit and i % k for i, bit in enumerate(parent, 1)):
        return LagRecovery('incompatible')
    if quartic_at_two(marked_runs(parent), work) != base_quartic:
        return LagRecovery('incompatible')
    return LagRecovery('verified', parent[k-1::k], k, (1-2*word[m-1],))
