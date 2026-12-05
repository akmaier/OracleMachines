"""Fold two signed half-cycles around their longest common arc."""
from collections import Counter
from dataclasses import dataclass, replace
from math import comb

from .cnf_cubic_cross_components import _join, _nonzero, _segment_trace
from .cnf_cubic_half_squares import HalfRelation, balanced_quarter_cut, half_relation, sector_square
from .cnf_cubic_marked_cycles import FoldStats, _fold, _variable
from .cnf_cubic_shore_orbits import ShoreOrbitPlan, _corner_join, _finish_orbits, _members
from .cnf_cubic_split_intervals import split_correction


@dataclass(frozen=True)
class Interval:
    cut: int
    width: int
    changes: int


def _mismatches(word, work):
    h = len(word)//2
    work.charge(h)
    return [i for i in range(h) if word[i] != word[i+h]]


def _interval(h, marks, work):
    if len(marks) < 3:
        return None
    work.charge(3*len(marks)+2)
    longest, end = marks[0]+h-marks[-1], marks[-1]
    for left, right in zip(marks, marks[1:]):
        if right-left > longest:
            longest, end = right-left, left
    return Interval(end+1, h-longest+1, len(marks))


def interval_template(word, work):
    if len(word) < 8 or len(word) % 4:
        return None
    return _interval(len(word)//2, _mismatches(word, work), work)


def _mix(a, a_offset, a_sign, b, b_offset, b_sign, work):
    result = Counter()
    for terms, offset, sign in ((a, a_offset, a_sign), (b, b_offset, b_sign)):
        work.charge(2*len(terms))
        for key, weight in terms.items():
            result[key+offset] += weight if sign == 1 else -weight
    return _nonzero(result, work)


def local_kernel(left, right, radix, work, stats=None):
    """Trace adj(T) diag(1,-1) S, after stripping the first differing vertex."""
    matrix = {0: 1}, {}, {}, {0: -1}
    work.charge(2)
    for vertex, other in zip(left, right):
        u = _variable(vertex, radix)
        s, t = 1-2*(vertex & 1), 1-2*(other & 1)
        p, q, r, v = matrix
        # First multiply by the left site's transfer on the right, then by
        # the right site's adjugate on the left. The four endpoint states persist.
        work.charge(5)
        a = _mix(p, 0, s, q, 0, s, work)
        b = _mix(p, u, 1, q, u+1, 1, work)
        c = _mix(r, 0, s, v, 0, s, work)
        d = _mix(r, u, 1, v, u+1, 1, work)
        matrix = (
            _mix(a, u+1, 1, c, u, -1, work), _mix(b, u+1, 1, d, u, -1, work),
            _mix(c, 0, t, a, 0, -t, work), _mix(d, 0, t, b, 0, -t, work),
        )
        if stats is not None:
            stats.boundary_terms = max(stats.boundary_terms, sum(map(len, matrix)))
    return _mix(matrix[0], 0, 1, matrix[3], 0, 1, work)


def _generic_correction(result, left, right, width, radix, work, clip, stats):
    h = len(left)
    p = h-width+1
    before_kernel = work.steps
    kernel = local_kernel(left[p:], right[p:], radix, work, stats)
    stats.build_steps += work.steps-before_kernel
    work.charge(2*p+3*(p+1))
    prefix = left[:p]
    offset = sum(_variable(t, radix) for t in prefix)
    prefix_sign = -1 if sum(t & 1 for t in prefix) % 2 else 1
    factors = [prefix_sign*comb(p, j)*(-1 if (p-j) % 2 else 1) for j in range(p+1)]
    for key, weight in kernel.items():
        key += offset
        a, b = divmod(key//radix**2, radix)
        stop = p
        work.charge(5)
        if clip:
            if max(a, b) > h//2:
                continue
            if 2*a == h:
                stop = min(stop, b-key % radix)
            if 2*b == h:
                stop = min(stop, a-key % radix)
        work.charge(3*max(0, stop+1))
        for j in range(stop+1):
            slot = key+j
            result[slot] = result.get(slot, 0)-weight*factors[j]
    return len(kernel)


def _short_correction(result, left, right, span, radix, work, clip, signs):
    # For three or four columns the four-state local transfer simplifies to at
    # most two corner rows. Each row is scalar * (z-1)^degree * (1+z)^power.
    h, width = len(left), span.width
    half = h//2
    p = h-width+1
    work.charge(2*p+14)
    prefix_sign = -1 if sum(t & 1 for t in left[:p]) % 2 else 1
    tail = left[p:]
    last_sign = 1-2*(tail[-1] & 1)
    scale = 4*prefix_sign*last_sign
    # Coordinates below name the shore of the first divergent vertex first.
    if width == 3:
        rows = [(half, half-1, -scale, p, 0)]
    elif span.changes == 4:
        middle_sign = (-1)**sum(t & 1 for t in tail[:2])
        rows = [(half-1, half-1, scale, p, 0), (half, half, scale//2*middle_sign, p+1, 2)]
    else:
        first_changed = tail[0] != right[p]
        side = (half, half-1) if first_changed else (half-1, half)
        unchanged_vertex = tail[1] if first_changed else tail[0]
        sign = 1-2*(unchanged_vertex & 1)
        rows = [(half-1, half-1, -scale, p, 0), (*side, -scale*sign, p, 1)]
    for a, b, scalar, degree, power in rows:
        if not (left[p-1] & 2):
            a, b = b, a
        start = a*radix**3+b*radix**2+2*(a+b)*radix
        stop = degree+power
        if 2*a == h:
            stop = min(stop, b-int(signs[0] < 0))
        if 2*b == h:
            stop = min(stop, a-int(signs[1] < 0))
        work.charge(6)
        prev, prev2 = 0, 0
        for t in range(stop+1):
            work.charge(5+power)
            current = comb(degree, t)*(-1 if (degree-t) % 2 else 1) if t <= degree else 0
            coefficient = current
            if power == 1:
                coefficient += prev
            elif power == 2:
                coefficient += 2*prev+prev2
            value = scalar*coefficient
            if clip:
                slot = start+t
                result[slot] = result.get(slot, 0)-value
            elif value:
                for l, r, j, sign in _members(h, a, b, t, *signs):
                    work.charge(7)
                    slot = l*radix**3+r*radix**2+2*(l+r)*radix+j
                    result[slot] = result.get(slot, 0)-sign*value
            prev2, prev = prev, current
    return len(rows)


@dataclass
class IntervalStats:
    applications: int = 0
    kernel_terms: int = 0
    boundary_terms: int = 0
    short_rows: int = 0
    short_uses: int = 0
    build_steps: int = 0
    split_products: int = 0
    split_terms: int = 0
    split_probes: int = 0
    split_steps: int = 0
    coefficient_slots: int = 0
    right_trace_steps: int = 0
    root_join_steps: int = 0
    half_relation: HalfRelation | None = None
    relation_steps: int = 0
    square_products: int = 0


def _response(word, span, radix, work, folds, stats, recursive, short, clip, depth, split=False, square=False):
    h = len(word)//2
    work.charge(len(word)+2)
    word = word[span.cut:]+word[:span.cut]
    left, right = word[:h], word[h:]
    if square:
        before = work.steps
        stats.half_relation = half_relation(left, right, span.changes, work)
        stats.relation_steps = work.steps-before
        if stats.half_relation is None:
            return None
    stats.applications += 1
    folds.applications += 1
    folds.depth = max(folds.depth, depth)

    def trace(segment):
        if recursive and len(segment) >= 8 and len(segment) % 4 == 0:
            marks = _mismatches(segment, work)
            if len(marks) <= 2:
                return _fold(segment, marks, radix, work, folds, True, depth+1)
            child = _interval(len(segment)//2, marks, work)
            if child.width <= 4:
                return _response(segment, child, radix, work, folds, stats, recursive, short, False, depth+1, split)
        return _segment_trace(segment, radix, work)

    a = trace(left)
    if square:
        before_join = work.steps
        result, stats.square_products = sector_square(a, stats.half_relation, h, radix, work, clip=clip)
    else:
        before_right = work.steps
        b = trace(right)
        if depth == 1:
            stats.right_trace_steps = work.steps-before_right
        before_join = work.steps
        result = _corner_join(a, b, work, h, radix) if clip else _join(a, b, work)
    if depth == 1:
        stats.root_join_steps = work.steps-before_join
    if short and span.width <= 4:
        # A shore sign equals (-1) to the number of disagreements on that shore.
        work.charge(2*span.width)
        mismatch_shores = [t >> 1 for t, u in zip(left[-span.width:], right[-span.width:]) if t != u]
        signs = (-1)**mismatch_shores.count(1), (-1)**mismatch_shores.count(0)
        size = _short_correction(result, left, right, span, radix, work, clip, signs)
        stats.short_uses += 1
        stats.short_rows = max(stats.short_rows, size)
    elif split and span.width >= 5:
        before = work.steps
        size = split_correction(result, left, right, span.width, radix, work, clip, stats)
        stats.split_steps += work.steps-before
        stats.split_terms = max(stats.split_terms, size)
    else:
        size = _generic_correction(result, left, right, span.width, radix, work, clip, stats)
        stats.kernel_terms = max(stats.kernel_terms, size)
    work.peak_table = max(work.peak_table, len(result))
    return result if clip else _nonzero(result, work)


@dataclass(frozen=True)
class IntervalCyclePlan(ShoreOrbitPlan):
    route = "cycle_interval_weights"
    interval: Interval
    interval_folds: int
    peak_kernel_terms: int
    peak_boundary_terms: int
    peak_short_rows: int
    short_kernels: int
    kernel_build_steps: int
    split_products: int
    peak_split_terms: int
    split_probes: int
    split_steps: int
    coefficient_slots: int
    right_trace_steps: int
    root_join_steps: int
    half_relation: HalfRelation | None
    relation_steps: int
    square_products: int
    cut_search_steps: int


def interval_plan(word, span, background, common, work, *, recursive=True, short=True, split=False, square=False,
                  choose_cut=False):
    n = len(word)
    search = work.steps
    cut_steps = 0
    if choose_cut and square:
        work.charge(2)
        if span.changes == n//2 and n % 8 == 0:
            cut = balanced_quarter_cut(word, work)
            if cut is not None:
                span = replace(span, cut=cut)
        cut_steps = work.steps - search
    if not square:
        work.charge(n+2)
        left_sign = (-1)**sum(t == 3 for t in word)
        right_sign = (-1)**sum(t == 1 for t in word)
    radix = 1 << (2*n).bit_length()
    folds, stats = FoldStats(), IntervalStats()
    response = _response(word, span, radix, work, folds, stats, recursive, short, True, 1, split, square)
    if response is None:
        return None
    if square:
        # The two copies' signs cancel on an unflipped shore.
        work.charge(3)
        q = n//4
        left_sign = (-1)**(q*stats.half_relation.flip_x)
        right_sign = (-1)**(q*stats.half_relation.flip_y)
    plan = _finish_orbits(response, n, radix, left_sign, right_sign, background, common, work, folds, search, True)
    return IntervalCyclePlan(**vars(plan), interval=span, interval_folds=stats.applications,
                             peak_kernel_terms=stats.kernel_terms, peak_boundary_terms=stats.boundary_terms,
                             peak_short_rows=stats.short_rows, short_kernels=stats.short_uses,
                             kernel_build_steps=stats.build_steps, split_products=stats.split_products,
                             peak_split_terms=stats.split_terms, split_probes=stats.split_probes,
                             split_steps=stats.split_steps, coefficient_slots=stats.coefficient_slots,
                             right_trace_steps=stats.right_trace_steps, root_join_steps=stats.root_join_steps,
                             half_relation=stats.half_relation, relation_steps=stats.relation_steps,
                             square_products=stats.square_products, cut_search_steps=cut_steps)
