"""Decode the BB mark followed by AB/BA pairs from signed cycle profiles."""
from dataclasses import dataclass
from itertools import chain, product
from math import gcd, isqrt

from .cnf_cubic_balanced_repetitions import (
    carry_candidates, parent_from_carry, separator_period, width_forces_unique_carry,
)
from .cnf_cubic_fivefold_moment import (
    expand_orientations, fivefold_depth, is_layered_band, marked_moment,
    moment_from_slice, moment_orientations,
)
from .cnf_cubic_fivefold_quartic import recover_orientations
from .cnf_cubic_fivefold_order import lifted_quadratic, root_interval
from .cnf_cubic_marked_decoder import SeedProbe, zero_slice
from .cnf_cubic_odd_inflation import inflate, inflation_chart, visible_root_size
from .cnf_cubic_pair_run_lengths import marked_runs, separated_band_word
from .cnf_cubic_pair_trace_rows import (
    band_from_cycle, moment_from_cycle, quartic_at_two, quartic_from_cycle, quartic_from_slice,
)
from .cnf_cubic_quartic_inverse import positive_parent, self_rc_parent
from .cnf_cubic_three_site_windows import window_certificate
from .cnf_cubic_tile_edits import first_pair_edit
from .cnf_cubic_tile_words import tile_word


def pair_letters(suffix):
    return (1, 1) + tuple(bit ^ offset for bit in suffix for offset in (0, 1))


def band_from_word(word, sign, work):
    """Build the observed signed band from oriented crossing counts using cyclic bit sets."""
    n = len(word)+1
    work.charge(20*n)
    mask = (1 << n)-1
    upper = sum((1-bit) << i for i, bit in enumerate(word, 1))
    lower = upper ^ (mask-1)
    crossings = [((((lower << h) & mask) | (lower >> (n-h))) & upper).bit_count() for h in range(1, n)]
    ends = [1+b-a for a, b in zip(word, reversed(word))]
    out = []
    for j in range(n):
        even = crossings[j] if j < n-1 else 0
        if j:
            even += crossings[j-1]+ends[j-1]
        out.append(-4*sign*(n-int(j == 0)-even))
        if j < n-1:
            out.append(-4*sign*(2*crossings[j]+ends[j]))
    return tuple(out)


def reverse_complement(word):
    return tuple(1-bit for bit in reversed(word))


def _prime_power(n, work):
    for p in range(2, isqrt(n)+1):
        work.charge(1)
        if n % p == 0:
            rest = n
            while rest % p == 0:
                rest //= p
                work.charge(2)
            return p if rest == 1 else None
    return n


def _band_counts(band, n, work):
    # band[k] is the coefficient of x^(2k+1) y^(4n-3-2k) on the z=0 slice.
    work.charge(6*len(band)+3)
    total = sum(band)
    if abs(total) != 4*(n*n-1) or any(v % 4 for v in band):
        return None
    sign = -1 if total > 0 else 1
    even = [n+sign*v//4 for v in band[::2]]
    even[0] -= 1
    odd = [sign*v//4 for v in band[1::2]]
    skew = [0]
    crossings = []
    previous = 0
    for j in range(n-1):
        previous += even[j]+(odd[j-1] if j else 0)
        crossings.append(previous)
        skew.append(-odd[j]-2*previous-1)
    work.charge(12*n)
    if previous+even[-1]+odd[-1] or any(abs(z) > 1 for z in skew):
        return None
    if any(v != -skew[-j] for j, v in enumerate(skew)) or min(crossings) < 0:
        return None
    if any(a-b != -skew[h] for h, (a, b) in enumerate(zip(crossings, reversed(crossings)), 1)):
        return None
    return sign, skew, crossings


def _symmetric_square(skew, crossings, work):
    n = len(skew)
    correlation = [n-1]+[n-2-2*(a+b) for a, b in zip(crossings, reversed(crossings))]
    # S=(v+reverse(v))/2, Z=(v-reverse(v))/2. In the cyclic ring S²=C+Z².
    nonzero = [(j, v) for j, v in enumerate(skew) if v]
    work.charge(4*len(nonzero)**2)
    for i, a in nonzero:
        for j, b in nonzero:
            correlation[(i+j) % n] += a*b
    return correlation


def _project(values, order, p, work):
    """Fold at 'order' and reduce by Phi_order for an order that is a power of p."""
    block = order//p
    degree = order-block
    folded = [0]*order
    for i, value in enumerate(values):
        folded[i % order] += value
    work.charge(2*len(values)+2*degree)
    return [v-folded[degree+j % block] for j, v in enumerate(folded[:degree])]


def _divide_pi(values, block, p):
    # pi=x-1. Subtract (sum/p)*Phi so the polynomial is divisible by x-1 in Z[x].
    multiple, remainder = divmod(sum(values), p)
    if remainder:
        raise ArithmeticError('cyclotomic difference is not divisible by x-1')
    carry = 0
    quotient = []
    for i, value in enumerate(values):
        carry += (multiple if i % block == 0 else 0)-value
        quotient.append(carry)
    return quotient


def _multiply_pi(values, block):
    top = values[-1]
    return [(values[i-1] if i else 0)-v-(top if i % block == 0 else 0)
            for i, v in enumerate(values)]


def _component_root(square, order, p, bound, work):
    """One sign of the bounded integral square root in Z[x]/Phi_order, or None."""
    block = order//p
    degree = len(square)
    if not any(square):
        return [0]*degree
    precision = 1
    digits = 0
    while precision <= 2*bound:
        precision *= p
        digits += 1
    limit = degree*digits
    unit = square
    valuation = 0
    while sum(unit) % p == 0:
        work.charge(6*degree)
        valuation += 1
        if valuation >= 2*limit:
            return None
        unit = _divide_pi(unit, block, p)
    if valuation % 2:
        return None
    residue = sum(unit) % p
    lead = next((v for v in range(1, p//2+1) if v*v % p == residue), None)
    work.charge(p+degree)
    if lead is None:
        return None
    shift = valuation//2
    root = [lead]+[0]*(degree-1)
    error = unit.copy()
    error[0] -= lead*lead
    error = _divide_pi(error, block, p)
    power = _multiply_pi([1]+[0]*(degree-1), block)
    inverse = pow(2*lead, -1, p)
    for _ in range(1, limit-shift):
        work.charge(16*degree+4)
        digit = sum(error)*inverse % p
        error = _divide_pi([e-2*digit*r-digit*digit*v for e, r, v in zip(error, root, power)], block, p)
        root = [r+digit*v for r, v in zip(root, power)]
        power = _multiply_pi(power, block)
    for _ in range(shift):
        work.charge(4*degree)
        root = _multiply_pi(root, block)
    work.charge(4*degree)
    half = precision//2
    root = [(v+half) % precision-half for v in root]
    if any(abs(v) > bound for v in root):
        return None
    # Finite precision can also give a candidate for a nonsquare. Check it in characteristic zero.
    product = [0]*order
    nonzero = [(i, v) for i, v in enumerate(root) if v]
    work.charge(4*len(nonzero)**2)
    for i, a in nonzero:
        for j, b in nonzero:
            product[(i+j) % order] += a*b
    return root if _project(product, order, p, work) == square else None


@dataclass(frozen=True)
class PairMarkOrbits:
    sign: int
    # One lexicographically least representative for each orbit under reverse complementation.
    representatives: tuple


def _enumerate_orbits(skew, crossings, work):
    """Use the skew to fix opposite pairs, and stop checking a trial at its first bad lag."""
    n = len(skew)
    mask = (1 << n)-1
    free = [j for j in range(1, n//2+1) if skew[j] == 0]
    found = set()
    for tail in product((-1, 1), repeat=max(0, len(free)-1)):
        work.charge(6*n)
        signs = skew.copy()
        for j, v in zip(free, (1,)+tail):
            signs[j] = signs[-j] = v
        upper = sum(int(v > 0) << j for j, v in enumerate(signs))
        lower = upper ^ (mask-1)
        for h, expected in enumerate(crossings, 1):
            work.charge(7)
            shifted = ((lower << h) & mask) | (lower >> (n-h))
            if (shifted & upper).bit_count() != expected:
                break
        else:
            word = tuple(int(v < 0) for v in signs[1:])
            found.add(min(word, reverse_complement(word)))
    return tuple(sorted(found))


def six_multiple_words(m):
    """Two four-switch layouts on 6m pairs including the mark (distinct orbits for m >= 2)."""
    x, y = (0,), (1,)
    return (x*(m-1)+y+x*m+y*(2*m-1)+x*(2*m),
            x*(m-1)+y*(2*m)+x+y*(2*m-1)+x*m)


def _six_multiple_orbits(skew, crossings, work):
    n = len(skew)
    m, remainder = divmod(n, 6)
    work.charge(5)
    if remainder or m < 2 or crossings[0]+crossings[-1] != 4 or not skew[m]:
        return None
    work.charge(n)
    if sum(map(abs, skew)) != 2:
        return None
    # For U the Y positions are {m} and the interval [first,last].
    # Swapping X and Y reverses the directed crossing counts.
    flipped = skew[m] > 0
    observed = reversed(crossings) if flipped else crossings
    first, last = 2*m+1, 4*m-1
    width = last-first+1
    for h, count in enumerate(observed, 1):
        work.charge(22)
        overlap = max(0, width-h)+max(0, width-(n-h))
        overlap += int(first <= (m+h) % n <= last)+int(first <= (m-h) % n <= last)
        hits_mark = n-h == m or first <= n-h <= last
        if count != width+1-overlap-hits_mark:
            return None
    words = six_multiple_words(m)
    if flipped:
        words = [tuple(1-bit for bit in w) for w in words]
    work.charge(12*n)
    return tuple(sorted(min(w, reverse_complement(w)) for w in words))


def _fivefold_inner_band(sign, skew, crossings, work):
    """Check all lags and return the shared fine diagonal of a balanced five-copy layout."""
    n = len(skew)
    m, remainder = divmod(n, 5)
    if remainder or m < 2:
        return None
    work.charge(8)
    if any(crossings[j*m-1] != 1 or skew[j*m] for j in range(1, 5)):
        return None
    return _balanced_inner_diagonal(sign, skew, crossings, m, work)


def _repeated_lags(skew, crossings, m, work):
    work.charge(7*len(skew))
    return all(skew[h] == skew[h % m] and crossings[h-1] == crossings[h % m-1]
               for h in range(1, len(skew)) if h % m)


def _balanced_inner_diagonal(sign, skew, crossings, m, work):
    if not _repeated_lags(skew, crossings, m, work):
        return None
    inner_counts = []
    for h in range(1, m):
        value, residual = divmod(crossings[h-1]-2*(1+skew[h]), 5)
        if residual or value < 0:
            return None
        inner_counts.append(value)
    return _band_from_counts(sign, skew[:m], inner_counts)


def _band_from_counts(sign, skew, crossings):
    m = len(skew)
    band = []
    for j in range(m):
        even = crossings[j] if j < m-1 else 0
        if j:
            even += crossings[j-1]+1+skew[j]
        band.append(4*sign*(even-m+int(j == 0)))
        if j < m-1:
            band.append(-4*sign*(2*crossings[j]+1+skew[j+1]))
    return band


def sparse_subgroup_stride(n, crossings, work):
    """Find the support gcd from directed deficits of the sparse orientation."""
    ones = crossings[0]  # Lag one is outside every proper subgroup.
    work.charge(5)
    if not 0 < 2*ones <= n-1 or crossings[-1] != ones:
        return None
    stride = n
    total = 0
    for lag, value in enumerate(crossings, 1):
        work.charge(4)
        total += value
        if value != ones:
            stride = gcd(stride, lag)
            if value > ones or stride == 1:
                return None
    if stride == n or total != ones*(n-1-ones):
        return None
    return stride


def _sparse_subgroup_orbits(sign, skew, crossings, work):
    """Compress suffix ones confined to a proper subgroup of the marked cycle."""
    n = len(skew)
    stride = sparse_subgroup_stride(n, crossings, work)
    if stride is None:
        return None
    ones = crossings[0]
    size = n//stride
    if ones >= size:
        return ()
    work.charge(10*size)
    band = _band_from_counts(sign, skew[::stride], crossings[stride-1::stride])
    inner = recover_pair_mark_band(band, work)
    if inner is None:
        return ()
    orientations = set()
    for word in inner.representatives:
        work.charge(5*size)
        for orientation in (word, reverse_complement(word)):
            if sum(orientation) == ones:
                orientations.add(orientation)
    work.charge(size*len(orientations)*len(orientations).bit_length())
    words = []
    for orientation in sorted(orientations):
        # Inserting common zeros preserves order. Both outer end bits are zero,
        # so the expanded word is already its orbit's first representative.
        work.charge(2*n+size)
        expanded = [0]*(n-1)
        expanded[stride-1::stride] = orientation
        words.append(tuple(expanded))
    return tuple(words)


_PALINDROME = (0, 1, 1, 0)


@dataclass(frozen=True)
class _FiveCopyChart:
    separator: tuple
    parent_band: tuple = ()
    unique_child: tuple = ()


def _five_copies(parent, separator):
    a, b, c, d = separator
    return (*parent, a, *parent, b, *parent, c, *parent, d, *parent)


def _five_copy_chart(sign, skew, crossings, work):
    m, rem = divmod(len(skew), 5)
    if rem or m < 2:
        return None
    if not skew[m] and not skew[2*m] and crossings[m-1] == 1:
        smaller = _fivefold_inner_band(sign, skew, crossings, work)
        return _FiveCopyChart(_PALINDROME, tuple(smaller)) if smaller is not None else None
    # Each nonzero mirror difference fixes both mark-coset bits. Normalize an
    # undetermined equal pair to zero by simultaneous reverse complementation.
    sep = tuple(int(skew[j*m] < 0) for j in range(1, 5))
    if not _coarse_crossings_match(sep, crossings, m, work):
        return None
    ones = sum(sep)
    if ones == 2:
        smaller = _balanced_inner_diagonal(sign, skew, crossings, m, work)
        return _FiveCopyChart(sep, tuple(smaller)) if smaller is not None else None
    word = _imbalanced_child(sign, skew, crossings, m, sep, work)
    return _FiveCopyChart(sep, unique_child=word) if word is not None else None


def _coarse_crossings_match(separator, crossings, m, work):
    q = len(separator)+1
    lower = sum(bit << j for j, bit in enumerate(separator, 1))
    upper = ((1 << q)-2) ^ lower
    work.charge(11*q)
    for j in range(1, q):
        shifted = (lower << j) | (lower >> (q-j))
        if (shifted & upper).bit_count() != crossings[j*m-1]:
            return False
    return True


def _imbalanced_child(sign, skew, crossings, m, sep, work):
    # Nonmark cosets are already forced constant. Recover the binary digit at each parent lag.
    if not _repeated_lags(skew, crossings, m, work):
        return None
    q, ones = len(sep)+1, sum(sep)
    upper = q-1-ones
    parent, inner_counts = [], []
    work.charge(15*m)
    for j in range(1, m):
        count, digit = divmod(crossings[j-1]-ones-upper*skew[j], q)
        if count < 0 or digit not in (0, upper-ones):
            return None
        parent.append(int(digit != 0))
        inner_counts.append(count)
    if band_from_word(parent, sign, work) != tuple(_band_from_counts(sign, skew[:m], inner_counts)):
        return None
    word = tuple(parent)+tuple(bit for v in sep for bit in (v, *parent))
    work.charge(4*len(skew))
    return min(word, reverse_complement(word))


def recover_pair_mark_repetition_band(band, work):
    """Recognize any copy count with one undetermined separator mirror class, using only the signed band."""
    counts = _checked_band_counts(band, work)
    if counts is None:
        return None
    sign, skew, crossings = counts
    n = len(skew)
    for q in range(2, n//2+1):
        m, rem = divmod(n, q)
        work.charge(2)
        if rem:
            continue
        work.charge(q)
        if sum(skew[j*m] == 0 for j in range(1, q//2+1)) != 1:
            continue
        sep = tuple(int(skew[j*m] < 0) for j in range(1, q))
        if _coarse_crossings_match(sep, crossings, m, work):
            word = _imbalanced_child(sign, skew, crossings, m, sep, work)
            if word is not None:
                return PairMarkOrbits(sign, (word,))
    return None


def _fivefold_orbits(sign, skew, crossings, work):
    chart = _five_copy_chart(sign, skew, crossings, work)
    if chart is None:
        return None
    if chart.unique_child:
        return (chart.unique_child,)
    inner = recover_pair_mark_band(chart.parent_band, work)
    if inner is None:
        return ()
    n = len(skew)
    patterns = (_PALINDROME, (1, 0, 0, 1)) if chart.separator == _PALINDROME else (chart.separator,)
    words = set()
    for fine in inner.representatives:
        work.charge(8*n*len(patterns))
        for pattern in patterns:
            word = _five_copies(fine, pattern)
            words.add(min(word, reverse_complement(word)))
    work.charge(n*len(words)*(len(words)-1).bit_length())
    return tuple(sorted(words))


def _checked_band_counts(band, work):
    if len(band) < 3 or len(band) % 2 == 0:
        return None
    n = (len(band)+1)//2
    work.charge(len(band))
    if any(type(v) is not int or abs(v) > 16*n*n for v in band):
        return None
    return _band_counts(band, n, work)


def recover_pair_mark_band(band, work):
    """List every matching orbit. Mixed and even lengths may require exponential trials."""
    counts = _checked_band_counts(band, work)
    if counts is None:
        return None
    return _orbits_from_counts(band, counts, work, fivefold=True)


def _orbits_from_counts(band, counts, work, *, fivefold):
    n = (len(band)+1)//2
    sign, skew, crossings = counts
    six_multiple = _six_multiple_orbits(skew, crossings, work)
    if six_multiple is not None:
        return PairMarkOrbits(sign, six_multiple)
    if fivefold:
        lifted = _fivefold_orbits(sign, skew, crossings, work)
        if lifted is not None:
            return PairMarkOrbits(sign, lifted) if lifted else None
    word = separated_band_word(band, n, sign, work)
    if word is not None:
        return PairMarkOrbits(sign, (min(word, reverse_complement(word)),))
    subgroup = _sparse_subgroup_orbits(sign, skew, crossings, work)
    if subgroup is not None:
        return PairMarkOrbits(sign, subgroup) if subgroup else None
    chart = inflation_chart(skew, crossings, work)
    if chart is not None:
        repeat, inner_skew, inner_crossings = chart
        inner = _band_from_counts(sign, inner_skew, inner_crossings)
        work.charge(4*len(inner_skew))
        roots = recover_pair_mark_band(inner, work)
        if roots is None:
            return None
        work.charge(3*n*len(roots.representatives))
        return PairMarkOrbits(sign, tuple(inflate(w, repeat) for w in roots.representatives))
    free = skew[1:n//2+1].count(0)
    p = _prime_power(n, work) if n % 2 and free > 1 else None
    if p is None:
        words = _enumerate_orbits(skew, crossings, work)
        return PairMarkOrbits(sign, words) if words else None
    square = _symmetric_square(skew, crossings, work)
    total = sum(square)
    if total < 0:
        return None
    mass = isqrt(total)
    if mass*mass != total or mass >= n:
        return None
    folds = [[mass]] if mass == 0 else [[mass], [-mass]]
    block = 1
    while block < n:
        order = block*p
        component = _project(square, order, p, work)
        root = _component_root(component, order, p, 2*(n//order), work)
        if root is None:
            return None
        candidates = []
        signs = (1, -1) if any(root) else (1,)
        sums = [sum(root[j::block]) for j in range(block)]
        for fold in folds:
            for orientation in signs:
                work.charge(5*order)
                differences = [a-orientation*b for a, b in zip(fold, sums)]
                if any(v % p for v in differences):
                    continue
                last = [v//p for v in differences]
                lifted = [orientation*v+last[j % block] for j, v in enumerate(root)]+last
                if all(abs(v) <= n//order for v in lifted):
                    candidates.append(lifted)
        if not candidates:
            return None
        folds = candidates
        block = order
    words = set()
    for symmetric in folds:
        work.charge(6*n)
        if symmetric[0] or any(v != symmetric[-j] for j, v in enumerate(symmetric)):
            continue
        signs = [a+b for a, b in zip(symmetric[1:], skew[1:])]
        if all(abs(v) == 1 for v in signs):
            word = tuple(int(v < 0) for v in signs)
            words.add(min(word, reverse_complement(word)))
    return PairMarkOrbits(sign, tuple(sorted(words))) if words else None


def _quartic_roots(band, work):
    depth = 0
    while True:
        counts = _checked_band_counts(band, work)
        if counts is None:
            return None, depth
        smaller = _fivefold_inner_band(*counts, work)
        if smaller is None:
            return _orbits_from_counts(band, counts, work, fivefold=False), depth
        band = smaller
        depth += 1


def _root_quartic_orbits(orbits, depth, value, work):
    if orbits is None:
        return None
    words = []
    for fine in orbits.representatives:
        if depth:
            signs = recover_orientations(fine, depth, value, work)
            if signs is not None:
                word = expand_orientations(signs, work, root=fine)
                work.charge(3*len(word)+1)
                words.append(min(word, reverse_complement(word)))
        else:
            work.charge(3*(len(fine)+1))
            if quartic_at_two(marked_runs(fine), work) == value:
                words.append(fine)
    if depth and len(words) > 1:
        work.charge((len(words[0])+1)*len(words)*(len(words)-1).bit_length())
        words.sort()
    return PairMarkOrbits(orbits.sign, tuple(words)) if words else None


def recover_pair_mark_first_lift(parent_band, value, work):
    """Recover the lifted layout from the parent signed band and the child's quartic."""
    counts = _checked_band_counts(parent_band, work)
    if counts is None:
        return None
    sign, skew, crossings = counts
    parent = positive_parent(skew, crossings, value, work)
    if parent is None or band_from_word(parent, sign, work) != tuple(parent_band):
        return None
    word = expand_orientations((1,), work, root=parent)
    work.charge(3*len(word)+1)
    return PairMarkOrbits(sign, (min(word, reverse_complement(word)),))


def _quartic_from_chart(chart, sign, value, work):
    if chart.separator == _PALINDROME:
        return recover_pair_mark_first_lift(chart.parent_band, value, work)
    word = chart.unique_child
    if not word:
        counts = _checked_band_counts(chart.parent_band, work)
        if counts is None:
            return None
        _, skew, crossings = counts
        parent = self_rc_parent(skew, crossings, value, chart.separator, work)
        if parent is None or band_from_word(parent, sign, work) != chart.parent_band:
            return None
        expanded = _five_copies(parent, chart.separator)
        work.charge(4*len(expanded))
        word = min(expanded, reverse_complement(expanded))
    work.charge(3*(len(word)+1))
    if quartic_at_two(marked_runs(word), work) != value:
        return None
    return PairMarkOrbits(sign, (word,))


def _balanced_repetition_chart(counts, work, copy_counts=None):
    sign, skew, crossings = counts
    n = len(skew)
    for copies in (range(3, n//2+1, 2) if copy_counts is None else copy_counts):
        m, rem = divmod(n, copies)
        work.charge(2)
        if rem or m < 2:
            continue
        work.charge(4*copies)
        if any(skew[h*m] == 0 for h in range(1, copies//2+1)):
            continue
        sep = tuple(int(skew[h*m] < 0) for h in range(1, copies))
        if not _coarse_crossings_match(sep, crossings, m, work) or not _repeated_lags(skew, crossings, m, work):
            continue
        inner = []
        work.charge(7*m)
        for j in range(1, m):
            t, remainder = divmod(crossings[j-1]-(copies//2)*(1+skew[j]), copies)
            if t < 0 or remainder:
                break
            inner.append(t)
        else:
            return sep, skew[:m], inner
    return None


def _repetition_quartic(chart, sign, value, work):
    sep, skew, crossings = chart
    m = len(skew)
    inner_band = tuple(_band_from_counts(sign, skew, crossings))
    carries, s, y = carry_candidates(skew, crossings, value, sep, work)
    # A range length need not fit in a machine word. Both arms are complete.
    count = max(0, (carries.stop-carries.start+carries.step-1)//carries.step)
    if count > 1 << (m-1):
        parents = product((0, 1), repeat=m-1)
    else:
        parents = (parent_from_carry(m, h, s, y, work) for h in carries)
    words = set()
    for parent in parents:
        if parent is None or band_from_word(parent, sign, work) != inner_band:
            continue
        word = parent+tuple(bit for v in sep for bit in (v, *parent))
        work.charge(7*(len(word)+1))
        if quartic_at_two(marked_runs(word), work) == value:
            words.add(min(word, reverse_complement(word)))
    work.charge(4*m+len(skew)*(len(sep)+1)*len(words)*len(words).bit_length())
    return PairMarkOrbits(sign, tuple(sorted(words))) if words else None


def recover_pair_mark_quartic(band, value, work):
    """List all orbits sharing a signed diagonal and its quartic trace scalar at r=2."""
    n = (len(band)+1)//2
    if type(value) is not int or value < 0 or value.bit_length() > 2*n+4*(2*n).bit_length()+3:
        return None
    counts = _checked_band_counts(band, work)
    if counts is None:
        return None
    chart = _five_copy_chart(*counts, work)
    if chart is not None:
        return _quartic_from_chart(chart, counts[0], value, work)
    repeated = _balanced_repetition_chart(counts, work)
    if repeated is not None:
        return _repetition_quartic(repeated, counts[0], value, work)
    roots = _orbits_from_counts(band, counts, work, fivefold=False)
    return _root_quartic_orbits(roots, 0, value, work)


@dataclass(frozen=True)
class PairMarkRootScreen:
    """Roots still possible at the supplied precision. An interval overlap is inconclusive."""
    sign: int
    depth: int
    possible_roots: tuple


def screen_pair_mark_quartic_prefix(band, high, omitted_bits, work):
    """Screen roots using the signed band and floor(J2(2) / 2**omitted_bits)."""
    n = (len(band)+1)//2
    limit = 2*n+4*(2*n).bit_length()+3
    if type(high) is not int or high < 0 or type(omitted_bits) is not int or omitted_bits < 0:
        return None
    if high and high.bit_length()+omitted_bits > limit:
        return None
    # Once the bin covers all possible quartics, extra omitted bits add no information.
    omitted_bits = min(omitted_bits, limit)
    roots, depth = _quartic_roots(band, work)
    if roots is None:
        return None
    if not depth:
        possible = []
        for word in roots.representatives:
            work.charge(3*n)
            if quartic_at_two(marked_runs(word), work) >> omitted_bits == high:
                possible.append(word)
        return PairMarkRootScreen(roots.sign, depth, tuple(possible))
    if len(roots.representatives[0])+1 < 5:
        return PairMarkRootScreen(roots.sign, depth, roots.representatives)
    quadratic = lifted_quadratic(roots.representatives[0], depth, work)
    work.charge(13)
    constant = (1 << (2*n))+1
    lower = 2*constant*(high << omitted_bits)-quadratic**2
    upper = lower+2*constant*((1 << omitted_bits)-1)
    denominator = 2*constant**2
    copies = 5**depth
    possible = []
    for word in roots.representatives:
        chart = root_interval(word, work)
        small, large = chart.bounds(copies)
        scale = chart.denominator << (2*(chart.pairs-1))
        work.charge(24)
        if upper*scale >= small*denominator and lower*scale <= large*denominator:
            possible.append(word)
    return PairMarkRootScreen(roots.sign, depth, tuple(possible))


def _moment_orbit(depth, sign, value, work):
    signs = moment_orientations(depth, value, work)
    if signs is None:
        return None
    return PairMarkOrbits(sign, (expand_orientations(signs, work),))


def recover_pair_mark_moment(band, value, work):
    """List orbits matching the band and [u**8 tau**4] at r=1+u."""
    n = (len(band)+1)//2
    if type(value) is not int or value < 0 or value.bit_length() > 8*(2*n).bit_length()+10:
        return None
    depth = fivefold_depth(n, work)
    sign = is_layered_band(band, n, depth, work)
    if sign is not None:
        return _moment_orbit(depth, sign, value, work)
    orbits = recover_pair_mark_band(band, work)
    if orbits is None:
        return None
    words = tuple(w for w in orbits.representatives if marked_moment(w, work) == value)
    return PairMarkOrbits(orbits.sign, words) if words else None


def _observed_cycle_word(cycle, n, work):
    """Recover a canonical suffix from an observed signed tile frame and marked pair."""
    frame = tile_word(cycle, work)
    if frame is None:
        return None
    repair = first_pair_edit(frame.letters, work)
    if repair is None:
        return None
    letters = frame.letters
    mark = (repair.position-1) % len(letters)
    # Normalize the exceptional pair to 11 and rotate it to the front.
    work.charge(9*n)
    word = tuple(letters[(mark+2*j) % (2*n)] ^ letters[mark] ^ 1 for j in range(1, n))
    return frame.sign, min(word, reverse_complement(word))


def _layered_cycle_orbit(cycle, n, depth, work):
    observed = _observed_cycle_word(cycle, n, work)
    if observed is None:
        return None
    seam, word = observed
    work.charge(3*depth+n)
    signs = tuple(1-2*word[5**j-1] for j in range(depth))
    if expand_orientations(signs, work) != word:
        return None
    return PairMarkOrbits(seam, (word,))


def _four_switch_root_is_separated(fine, depth, work):
    """Test the two 6m root orbits and their letter-exchanged band."""
    m, remainder = divmod(len(fine)+1, 6)
    if remainder or m < 2:
        return False
    if depth < 1:
        return False
    work.charge(16*(len(fine)+1))
    roots = six_multiple_words(m)
    return fine in roots or any(fine == root[::-1] for root in roots)


def _prime_square_band_mate(word, p, work):
    """Other signed-band orbit of a visible word at odd prime-square circumference, if any."""
    n = len(word)+1
    sums = [0]*p
    work.charge(6*n+3*p)
    for i, bit in enumerate(word, 1):
        sums[i % p] += 1-bit-word[-i]
    if sums[0] or not any(sums) or any(total % p for total in sums):
        return None
    # Each nonzero mean is +/-1 and saturates its entire residue class.
    # Negating the zero-mean part preserves its cyclic square and the known skew.
    means = [total//p for total in sums]
    work.charge(6*n)
    mate = tuple(1-word[-i]-means[i % p] for i in range(1, n))
    if mate == word:
        return None
    return min(mate, reverse_complement(mate))


def _prime_square_cycle_orbits(seam, word, work):
    n = len(word)+1
    if n % 2 == 0:
        return None
    work.charge(2*n.bit_length()+4)
    m = visible_root_size(word, work)
    if m < n and (m == 1 or _prime_power(m, work) == m):
        return PairMarkOrbits(seam, (word,))
    p = isqrt(m)
    if p < 3 or p*p != m or _prime_power(p, work) != p:
        return None
    repeat = n//m
    work.charge(m)
    root = word[repeat-1::repeat]
    if window_certificate(root, p, repeat, work) is not None:
        return PairMarkOrbits(seam, (word,))
    mate = _prime_square_band_mate(root, p, work)
    if mate is not None:
        work.charge(8*(len(word)+1))
        if repeat > 1:
            work.charge(n)
            mate = inflate(mate, repeat)
        value = quartic_at_two(marked_runs(word), work)
        if quartic_at_two(marked_runs(mate), work) == value:
            return PairMarkOrbits(seam, tuple(sorted((word, mate))))
    return PairMarkOrbits(seam, (word,))


def _certified_square_seam(parent, root_size, work):
    """Check all-width certificates on the visible prime-square root."""
    p = isqrt(root_size)
    if p < 5 or p % 2 == 0 or p*p != root_size or _prime_power(p, work) != p:
        return False
    work.charge(5*root_size)
    repeat = (len(parent)+1)//root_size
    root = parent[repeat-1::repeat]
    fine, seam = root[:p-1], root[p-1::p]
    if (fine[0] == fine[-1] and seam[0] == seam[-1] and 2*sum(seam) == p-1
            and all(root[i:i+p-1] == fine for i in range(p, root_size, p))):
        return True
    window = window_certificate(root, p, repeat, work, adjacent=True)
    return window is not None and window.every_outer_width


def _lifted_cycle_orbits(cycle, n, work):
    """Use a visible word to recover the full measured fiber when its structure permits."""
    observed = _observed_cycle_word(cycle, n, work)
    if observed is None:
        return None
    seam, word = observed
    for copies in chain((5, 3), range(7, n+1, 2)):
        m, rem = divmod(n, copies)
        work.charge(2)
        if rem:
            continue
        parent = word[:m-1]
        sep = tuple(word[j*m-1] for j in range(1, copies))
        work.charge(2*n+3)
        if copies != 5 and sep != reverse_complement(sep):
            continue
        if not all(word[j*m:j*m+m-1] == parent for j in range(1, copies)):
            continue
        # All orders in either certified range have singleton fibers. Beyond
        # both ranges the observed separator can still certify its own period.
        if copies == 5 or m <= 25:
            return PairMarkOrbits(seam, (word,))
        D = 1 << (2*m)
        work.charge(7)
        if width_forces_unique_carry(D, copies) or _prime_power(m, work) == m:
            return PairMarkOrbits(seam, (word,))
        root_size = visible_root_size(parent, work)
        if root_size < m and (root_size <= 25 or _prime_power(root_size, work) == root_size):
            return PairMarkOrbits(seam, (word,))
        if _certified_square_seam(parent, root_size, work):
            return PairMarkOrbits(seam, (word,))
        if separator_period(D, sep, work) >= D//16:
            return PairMarkOrbits(seam, (word,))
    return _prime_square_cycle_orbits(seam, word, work)


def recover_pair_mark_cycle(cycle, work, *, centered=False):
    """List marked orbits compatible with the two measurements on an ordered signed cycle."""
    sites = len(cycle)
    if sites < 16 or sites % 8:
        return None
    work.charge(6*sites)
    if any(type(v) is not int or not 0 <= v < 4 for v in cycle):
        return None
    if any((v ^ cycle[i-1]) & 2 == 0 for i, v in enumerate(cycle)):
        return None
    n = sites//8
    if centered:
        depth = fivefold_depth(n, work)
        observed = _layered_cycle_orbit(cycle, n, depth, work) if depth else None
    else:
        observed = _lifted_cycle_orbits(cycle, n, work) if n & (n-1) else None
    if observed is not None:
        return observed
    band = band_from_cycle(cycle, work)
    work.charge(len(band))
    total = sum(band)
    if abs(total) != 4*(n*n-1):
        return None
    sign = -1 if total > 0 else 1
    if centered:
        value = moment_from_cycle(cycle, sign, work)
        return recover_pair_mark_moment(band, value, work)
    value = quartic_from_cycle(cycle, sign, work)
    return recover_pair_mark_quartic(band, value, work)


LAYER_PRIME = (1 << 61)-1


def next_layer_value(word, sign, work):
    """Evaluate the layer four below maximum at (x,y)=(2,3) modulo LAYER_PRIME."""
    # A cyclic independent set of size j has L-2j adjacent 00 pairs. Record at most eight.
    def step(unselected, selected, phase, weight):
        moved = [(phase*v) % LAYER_PRIME for v in selected]
        for j in range(1, 9):
            moved[j] = (moved[j]+phase*unselected[j-1]) % LAYER_PRIME
        return moved, [weight*v % LAYER_PRIME for v in unselected]

    one, zero = [1]+[0]*8, [0]*9
    a, b, c, d = one, zero, zero, one
    seam = int(sign < 0)
    for letter in pair_letters(word):
        for base, weight in zip((0, seam, 1, 1-seam), (2, 3, 2, 3)):
            phase = 1-2*(base ^ letter)
            a, b = step(a, b, phase, weight)
            c, d = step(c, d, phase, weight)
        work.charge(4*(2*(4*9+3*8)+1))
    return (a[8]+d[8]) % LAYER_PRIME


def _layer_from_table(coefficients, degree, work):
    x, y = [1], [1]
    for _ in range(degree):
        x.append(2*x[-1] % LAYER_PRIME)
        y.append(3*y[-1] % LAYER_PRIME)
    work.charge(4*degree+2*len(coefficients))
    value = 0
    for (i, j), weight in coefficients.items():
        if i+j == degree:
            value = (value+weight*x[i]*y[j]) % LAYER_PRIME
            work.charge(4)
    return value


def decode_pair_measurements(length, plus, minus, clean, work):
    """Recover one reverse-complement orbit given two marked traces and the unmarked suffix trace."""
    if length < 0 or min(plus, minus, clean) < 0:
        return None
    work.charge(32)
    e, remainder = divmod(plus-3*minus+8*clean, 12)
    if remainder:
        return None
    a = clean-e
    offsum, remainder = divmod(minus-4*a-2*e, 2)
    discriminant = offsum**2-4*(a*e-(1 << (2*length)))
    if remainder or min(a, e, offsum, discriminant) < 0:
        return None
    delta = isqrt(discriminant)
    if delta*delta != discriminant or (offsum-delta) % 2:
        return None
    b = (offsum-delta)//2
    c = offsum-b
    word = _peel_pair_word(a, b, c, e, length, work)
    return min(word, reverse_complement(word)) if word is not None else None


def _peel_pair_word(a, b, c, e, length, work):
    word = []
    for _ in range(length):
        work.charge(15)
        if a+b > 2*(c+e):
            a, rem_a = divmod(a-3*c, 4)
            b, rem_b = divmod(b-3*e, 4)
            word.append(0)
        else:
            a, rem_a = divmod(a, 4)
            b, rem_b = divmod(b, 4)
            c, e = c-3*a, e-3*b
            word.append(1)
        if rem_a or rem_b or min(a, b, c, e) < 0:
            return None
    return tuple(word) if (a, b, c, e) == (1, 0, 0, 1) else None


def append_pair(matrix, bit):
    a, b, c, e = matrix
    if bit:
        return 4*a+3*b, b, 4*c+3*e, e
    return 4*a, 3*a+b, 4*c, 3*c+e


def decode_pair_continuation(length, plus, minus, continued_plus, work, *, continuation=(0,)):
    """Recover ordered W from the base traces and the plus trace of WV for a known nonempty V."""
    work.charge(64)
    if type(length) is not int or length < 0 or not continuation:
        return None
    # Each entry grows at most sevenfold per letter, while a >= 4**length.
    if any(type(m) is not int or m <= 0 or m.bit_length() > 3*length+5 for m in (plus, minus)):
        return None
    if (minus.bit_length() < 2*length+3 or type(continued_plus) is not int or continued_plus <= 0
            or continued_plus.bit_length() > 3*(length+len(continuation))+5):
        return None
    matrix = (1, 0, 0, 1)
    for bit in continuation:
        work.charge(7)
        if type(bit) is not int or bit not in (0, 1):
            return None
        matrix = append_pair(matrix, bit)
    p, q, r, s = matrix
    offsum_and_diagonal, rem_u = divmod(plus-minus, 4)  # b+c+2e
    diagonal_difference, rem_v = divmod(minus-2*offsum_and_diagonal, 2)  # 2a-e
    if rem_u or rem_v:
        return None
    offsum_intercept = offsum_and_diagonal+2*diagonal_difference  # b+c+4a
    # V*M_plus has entries alpha, beta, gamma, delta in row order.
    gamma, delta = 4*r+6*s, 6*r+10*s
    scale = 6*p+10*q-gamma
    lower_slope = 4*p+6*q-4*r-4*s
    upper_slope = 4*scale-lower_slope
    lower_intercept = continued_plus-gamma*offsum_intercept+delta*diagonal_difference
    upper_intercept = scale*offsum_intercept-lower_intercept
    # scale*c = lower_intercept-lower_slope*a, likewise for b using upper.
    scale_squared = scale*scale
    quadratic = 2*scale_squared-upper_slope*lower_slope
    linear = upper_intercept*lower_slope+upper_slope*lower_intercept-diagonal_difference*scale_squared
    constant = -upper_intercept*lower_intercept-(scale_squared << (2*length))
    discriminant = linear*linear-4*quadratic*constant
    if discriminant <= 0:
        return None
    # On a word the determinant has strictly positive derivative in a.
    root = isqrt(discriminant)
    a, rem_a = divmod(root-linear, 2*quadratic)
    b, rem_b = divmod(upper_intercept-upper_slope*a, scale)
    c, rem_c = divmod(lower_intercept-lower_slope*a, scale)
    e = 2*a-diagonal_difference
    if root*root != discriminant or rem_a or rem_b or rem_c or min(a, b, c, e) < 0:
        return None
    return _peel_pair_word(a, b, c, e, length, work)


def _pair_slice_band(coefficients, work):
    work.charge(8*len(coefficients)+3)
    degree = 0
    for key, v in coefficients.items():
        if (not isinstance(key, tuple) or len(key) != 2 or type(v) is not int or not v
                or type(key[0]) is not int or type(key[1]) is not int or min(key) < 0):
            return None
        if key[1] == 0:
            degree = max(degree, key[0])
    if degree < 8 or degree % 4 or len(coefficients) < degree//2+1:
        return None
    n = degree//4
    if any(max(i, j) > degree or (i-j) % 2 or coefficients.get((j, i)) != v
           or abs(v).bit_length() > 8*n+1 for (i, j), v in coefficients.items()):
        return None
    work.charge(4*len(coefficients)+2*n)
    band = [coefficients.get((i, degree-2-i), 0) for i in range(1, degree-2, 2)]
    return n, band


def _marked_traces(coefficients, n, band, work):
    total = sum(band)
    if abs(total) != 4*(n*n-1):
        return None
    sign = -1 if total > 0 else 1
    modulus = 5**(2*(n-1)+3)
    probes = (SeedProbe(18, 2, 5), SeedProbe(2, -2, 5))
    plus, minus = [probe.slice(coefficients, 2*n, sign, modulus, work) for probe in probes]
    return sign, plus, minus


def recover_pair_mark_slice(coefficients, work, *, suffix_trace=None):
    """Check the signed z=0 slice and list its depth-one reverse-complement orbits.

    An optional suffix_trace supplies tr(W) at X=((4,3),(0,1)), Y=transpose(X).
    With this independent measurement, at most one orbit matches the combined input.
    """
    parsed = _pair_slice_band(coefficients, work)
    if parsed is None:
        return None
    n, band = parsed
    quartic_checked = False
    if suffix_trace is None:
        depth = fivefold_depth(n, work)
        sign = is_layered_band(band, n, depth, work)
        if sign is None:
            counts = _checked_band_counts(band, work)
            if counts is None:
                return None
            chart = _five_copy_chart(*counts, work)
            repeated = _balanced_repetition_chart(counts, work) if chart is None else None
            if repeated is not None:
                value = quartic_from_slice(coefficients, n, counts[0], work)
                if value is None:
                    return None
                orbits = _repetition_quartic(repeated, counts[0], value, work)
                quartic_checked = True
            elif chart is None:
                orbits = _orbits_from_counts(band, counts, work, fivefold=False)
            elif chart.unique_child:
                orbits = PairMarkOrbits(counts[0], (chart.unique_child,))
            else:
                value = quartic_from_slice(coefficients, n, counts[0], work)
                if value is None:
                    return None
                orbits = _quartic_from_chart(chart, counts[0], value, work)
                quartic_checked = True
        else:
            value = moment_from_slice(coefficients, n, sign, work)
            orbits = _moment_orbit(depth, sign, value, work)
        if orbits is None:
            return None
    else:
        if type(suffix_trace) is not int or not 0 <= suffix_trace <= 2*7**(n-1):
            return None
        values = _marked_traces(coefficients, n, band, work)
        if values is None:
            return None
        sign, plus, minus = values
        word = decode_pair_measurements(n-1, plus, minus, suffix_trace, work)
        if word is None:
            return None
        orbits = PairMarkOrbits(sign, (word,))
    matches = []
    probe = quartic = None
    if len(orbits.representatives) > 1 and not quartic_checked:
        if n >= 10 and n % 5 == 0:
            quartic = quartic_from_slice(coefficients, n, orbits.sign, work)
            if quartic is None:
                return None
        else:
            probe = _layer_from_table(coefficients, 4*n-4, work)
    for word in orbits.representatives:
        if quartic is not None:
            work.charge(3*n)
            if quartic_at_two(marked_runs(word), work) != quartic:
                continue
        if probe is not None and next_layer_value(word, orbits.sign, work) != probe:
            continue
        generated = zero_slice(pair_letters(word), orbits.sign, work)
        work.charge(len(generated)+len(coefficients))
        if generated == coefficients:
            matches.append(word)
    return PairMarkOrbits(orbits.sign, tuple(matches)) if matches else None


@dataclass(frozen=True)
class OrderedPairSuffix:
    sign: int
    suffix: tuple


def recover_ordered_pair_mark_slice(coefficients, continued_plus, work, *, continuation=(0,)):
    """Check the base slice and recover the orientation consistent with the separate WV measurement."""
    parsed = _pair_slice_band(coefficients, work)
    if parsed is None:
        return None
    n, band = parsed
    values = _marked_traces(coefficients, n, band, work)
    if values is None:
        return None
    sign, plus, minus = values
    word = decode_pair_continuation(n-1, plus, minus, continued_plus, work, continuation=continuation)
    if word is None:
        return None
    generated = zero_slice(pair_letters(word), sign, work)
    work.charge(len(generated)+len(coefficients))
    return OrderedPairSuffix(sign, word) if generated == coefficients else None
