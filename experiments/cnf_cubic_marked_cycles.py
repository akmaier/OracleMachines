"""Count two phase defects with half-cycle traces and two clean-copy recurrences."""
from collections import Counter
from dataclasses import dataclass
from math import comb

from .cnf_cubic_cross_components import CrossComponentPlan, _finish, _join, _nonzero, _segment_trace


def _variable(vertex, radix):
    return (radix**3 if vertex & 2 else radix**2) + 2*radix


def _differences(word, work):
    half = len(word)//2
    changed = []
    for i in range(half):
        work.charge(1)
        if word[i] != word[i+half]:
            changed.append(i)
            if len(changed) == 3:
                break
    return changed


def _open_arc(interior, radix, work):
    """Signed path sum with left endpoint unselected and right endpoint selected."""
    work.local_builds += 1
    skip, take = {0: 1}, {}
    for i, t in enumerate(interior):
        delta = _variable(t, radix) + int(i == len(interior)-1)
        sign = 1-2*(t & 1)
        new_skip, new_take = Counter(), Counter()
        for last, terms in enumerate((skip, take)):
            work.charge(1 + 3*len(terms))
            for key, value in terms.items():
                new_skip[key] += sign*value
                new_take[key+delta+last] += value
        skip, take = _nonzero(new_skip, work), _nonzero(new_take, work)
    work.charge(len(take))
    for key, value in take.items():
        skip[key] = skip.get(key, 0) + value
    return _nonzero(skip, work)


def _subtract_determinant(result, word, polynomial, scalar, offset, radix, work):
    # Multiply by det(product(word)) = product(s*u)*(z-1)^len(word).
    degree = len(word)
    work.charge(2*degree + 3*(degree+1) + 3*(degree+1)*len(polynomial))
    offset += sum(_variable(t, radix) for t in word)
    if sum(t & 1 for t in word) % 2:
        scalar = -scalar
    for j in range(degree+1):
        factor = scalar*comb(degree, j)
        if (degree-j) % 2:
            factor = -factor
        for key, value in polynomial.items():
            target = key+offset+j
            result[target] = result.get(target, 0) - factor*value


@dataclass
class FoldStats:
    applications: int = 0
    depth: int = 0
    arc_length: int = 0
    recurrence_steps: int = 0
    seeds: int = 0
    # Maximum total entries in completed sibling traces held along a branch.
    saved_siblings: int = 0


def _fold(word, changes, radix, work, stats, recursive, depth=1, saved=0, join=_join, close=None):
    half = len(word)//2
    stats.depth = max(stats.depth, depth)
    stats.applications += 1
    gap = 0
    if len(changes) == 2:
        first, end = changes
        gap = end-first
        if gap > half-gap:
            gap, end = half-gap, first
        # Rotate the whole cycle. Rotating two halves independently could exchange
        # which copy supplies a changed sign. The shorter marked arc now ends at h.
        start = end+1
        work.charge(len(word))
        word = word[start:] + word[:start]
        stats.arc_length = max(stats.arc_length, gap)
    work.charge(len(word) + 3)
    left, right = word[:half], word[half:]

    def trace(segment, retained):
        if recursive and len(segment) >= 8 and len(segment) % 4 == 0:
            nested = _differences(segment, work)
            if len(nested) <= 2:
                return _fold(segment, nested, radix, work, stats, recursive, depth+1, retained)
        return _segment_trace(segment, radix, work)

    a = trace(left, saved)
    if changes:
        stats.saved_siblings = max(stats.saved_siblings, saved+len(a))
        b = trace(right, saved+len(a))
    else:
        b = a
    result = join(a, b, work)
    if len(changes) == 1:
        return result
    if close is not None:
        return close(result, left, gap, radix, work)
    _fold_correction(result, left, gap, radix, work)
    return _nonzero(result, work)


def _fold_correction(result, left, gap, radix, work):
    _subtract_determinant(result, left, {0: 1}, 2, 0, radix, work)
    if gap:
        interior = left[-gap:-1]
        work.charge(gap+2)
        if interior:
            path = _open_arc(interior, radix, work)
            reverse = interior[::-1]
            other = path if reverse == interior else _open_arc(reverse, radix, work)
            correction = _join(path, other, work)
        else:
            correction = {0: 1}
        t = left[-1]
        _subtract_determinant(result, left[:-gap], correction, 4*(1-2*(t & 1)), _variable(t, radix), radix, work)


def _odd_template(word, work):
    """Only odd copy counts can escape the comparison with the opposite half."""
    n = len(word)
    for p in range(2, n//3+1, 2):
        work.charge(1)
        if n % p or (n//p) % 2 == 0:
            continue
        base, defects = [], []
        for i in range(p):
            work.charge(n//p+2)
            column = word[i::p]
            negatives = sum(t & 1 for t in column)
            errors = min(negatives, len(column)-negatives)
            if errors + len(defects) > 2:
                break
            value = (word[i] & 2) | int(2*negatives > len(column))
            base.append(value)
            if errors:
                work.charge(len(column))
                defects.extend(i+j*p for j, t in enumerate(column) if t != value)
        else:
            if len(defects) == 2:
                return tuple(base), tuple(sorted(defects))
    return None


def _gap_response(n, base, defects, radix, work, stats, recursive):
    p = len(base)
    first, second = defects
    distance = second-first
    if 2*distance > n:
        first, distance = second, n-distance
    # Cut just after the first defect. It ends the last copy, and the other
    # defect occurs before that copy starts because its distance is at most n/2.
    start = (first+1) % p
    work.charge(3*p+8)
    base = base[start:] + base[:start]
    index, position = divmod(distance-1, p)
    y = base[:position] + (base[position]^1,) + base[position+1:]
    x = base[:-1] + (base[-1]^1,)
    gap_a, gap_b = n//p-2-index, index
    trace = _segment_trace(base, radix, work) if max(gap_a, gap_b) >= 2 else None

    def seed(i, j):
        stats.seeds += 1
        work.charge((2+i+j)*p)
        word = y + base*i + x + base*j
        if (2+i+j) % 2 == 0 and len(word) >= 8:
            changed = _differences(word, work)
            if len(changed) <= 2:
                return _fold(word, changed, radix, work, stats, recursive)
        return _segment_trace(word, radix, work)

    def advance(power, value):
        # Only the required seeds are built when a gap has zero or one copy.
        if power < 2:
            return value(power)
        previous, current = value(0), value(1)
        for _ in range(2, power+1):
            product = _join(trace, current, work)
            _subtract_determinant(product, base, previous, 1, 0, radix, work)
            previous, current = current, _nonzero(product, work)
            stats.recurrence_steps += 1
        return current

    def with_second_gap(j):
        return advance(gap_a, lambda i: seed(i, j))

    return advance(gap_b, with_second_gap), (gap_a, gap_b)


@dataclass(frozen=True)
class TwoMarkCyclePlan(CrossComponentPlan):
    route = "marked_cycle_weights"
    search: int
    period: int
    gaps: tuple
    folds: int
    depth: int
    longest_arc: int
    saved_siblings: int
    recurrence_steps: int
    seed_traces: int


def two_mark_template(word, work):
    """Describe two mismatched half columns or two changes in an odd-copy template."""
    n = len(word)
    if n >= 8 and n % 4 == 0:
        changes = _differences(word, work)
        if len(changes) == 2:
            return (), changes
    return _odd_template(word, work)


def two_mark_plan(word, template, chart, background, common, work, *, recursive=True):
    n = len(word)
    base, defects = template
    stats = FoldStats()
    search = work.steps
    radix = 1 << (2*n).bit_length()
    if base:
        period = len(base)
        response, gaps = _gap_response(n, base, defects, radix, work, stats, recursive)
    else:
        period, gaps = n//2, ()
        response = _fold(word, defects, radix, work, stats, recursive)
    plan = _finish(n, chart, background, common, response, radix, work)
    return TwoMarkCyclePlan(**vars(plan), search=search, period=period, gaps=gaps, folds=stats.applications,
                           depth=stats.depth, longest_arc=stats.arc_length, saved_siblings=stats.saved_siblings,
                           recurrence_steps=stats.recurrence_steps, seed_traces=stats.seeds)
