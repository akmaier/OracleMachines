"""Count a signed cycle by constructing one corner of its shore-weight table."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from math import comb

from .cnf_cubic_cross_components import _join
from .cnf_cubic_marked_cycles import FoldStats, _fold, _fold_correction, _variable
from .cnf_cubic_point_classes import normalized_pair_bias, pair_powers, pair_term


def _corner_join(left, right, work, h, radix):
    """Multiply only rows whose output counts are at most half of each shore."""
    def rows(poly):
        result = defaultdict(list)
        work.charge(2*len(poly))
        for key, w in poly.items():
            a, b = divmod(key//radix**2, radix)
            result[a, b].append((key, w))
        return result

    left_rows = rows(left)
    right_rows = rows(right) if right is not left else left_rows
    half = h//2
    work.joins += 1
    out = Counter()
    for (a, b), xs in left_rows.items():
        # A half cycle has at most ceil(h/2) vertices per shore.
        for c in range(half-a+1):
            work.charge(1 + (half-b+1))
            for d in range(half-b+1):
                ys = right_rows.get((c, d))
                if ys:
                    work.charge(3*len(xs)*len(ys))
                    for key, w in xs:
                        for other, v in ys:
                            out[key+other] += w*v
    work.peak_table = max(work.peak_table, len(out))
    return out


def _corner_close(result, left, gap, radix, work):
    if gap != 1:
        _fold_correction(result, left, gap, radix, work)
        return result
    # The adjacent correction is 2*prod(s*u)*(z-1)^(h-1)*(z+1).
    # Opposite-shore disagreements give two negative shore characters. On the
    # central row t=h/2 vanishes, and larger t is recovered by reflection.
    h = len(left)
    work.charge(2*h+2+4*(h//2))
    offset = sum(_variable(t, radix) for t in left)
    sign = -2 if sum(t & 1 for t in left) % 2 else 2
    previous = 0
    for t in range(h//2):
        current = sign*comb(h-1, t)
        if (h-1-t) % 2:
            current = -current
        key = offset+t
        result[key] = result.get(key, 0)-current-previous
        previous = current
    return result


def _window_close(result, left, gap, radix, work):
    if gap != 3:
        return _corner_close(result, left, gap, radix, work)
    # The two interior vertices of the three-edge arc can each be unselected
    # or selected. After clipping, their forward and reversed path product has
    # just four rows. The central row also contains the ordinary determinant.
    h = len(left)
    work.charge(h+14)
    half, degree = h//2, h-3
    first, second = left[-3:-1]
    x, y = _variable(first, radix), _variable(second, radix)
    center = half*(x+y)
    twice_sign = -2 if sum(t & 1 for t in left) % 2 else 2
    four_sign = 2*twice_sign
    sx, sy = 1-2*(first & 1), 1-2*(second & 1)
    corner = four_sign*sx*sy
    x_row, y_row = four_sign*sy, four_sign*sx
    corner_key, x_key, y_key = center-x-y, center-y, center-x
    prev, prev2, prev3 = 0, 0, 0
    for t in range(degree+1):
        work.charge(6)
        coeff = comb(degree, t)
        if (degree-t) % 2:
            coeff = -coeff
        key = corner_key+t
        result[key] = result.get(key, 0)-corner*coeff
        if t < half-1:
            work.charge(7)
            side = coeff+prev
            x_slot, y_slot = x_key+t, y_key+t
            result[x_slot] = result.get(x_slot, 0)-x_row*side
            result[y_slot] = result.get(y_slot, 0)-y_row*side
        if t < half:
            work.charge(7)
            key = center+t
            result[key] = result.get(key, 0)-twice_sign*(coeff+prev3+3*(prev+prev2))
        prev3, prev2, prev = prev2, prev, coeff
    return result


def _members(h, a, b, t, left_sign, right_sign):
    """Distinct images of one representative. A fixed row can still reflect t."""
    yield a, b, t, 1
    if 2*a != h or t != b:
        yield h-a, b, 2*b-t, left_sign
    # In a doubly central row either shore reflects t in the same point.
    if 2*a == h and 2*b == h:
        return
    if 2*b != h or t != a:
        yield a, h-b, 2*a-t, right_sign
        if 2*a != h or t != b:
            yield h-a, h-b, 2*h-2*(a+b)+t, left_sign*right_sign


@dataclass(frozen=True)
class RowView:
    # Instructions after the anchor are shared by every image of the corner row.
    anchor: tuple
    first: tuple
    steps: tuple
    sign: int


def _sector_program(n, reps, signs, work, *, symmetric=True, background=None):
    h = n//2
    rows = defaultdict(list)
    for (a, b, t), weight in reps.items():
        rows[a, b].append((t, (weight, 1)))
    work.charge(len(reps))
    sectors, moves, previous = defaultdict(list), defaultdict(set), {}
    triangles = [comb(a, 2) for a in range(h+1)]
    work.charge(h+1)
    evaluation = 3*(n+1)+2
    profiles = 0
    for (a, b), taps in rows.items():
        center = b if 2*a == h else a if 2*b == h else None
        if symmetric and center is not None:
            sign = signs[0] if 2*a == h else signs[1]
            work.charge(1+len(taps))
            reflected = [(2*center-t, (weight, sign)) for t, (weight, _) in taps if t != center]
            work.charge(2*len(reflected))
            taps = taps+reflected
        first_t, first_ref = taps[0]
        orientations = {}
        for flip_a in range(1+int(symmetric and 2*a != h)):
            for flip_b in range(1+int(symmetric and 2*b != h)):
                left_count = h-a if flip_a else a
                right_count = h-b if flip_b else b
                i = left_count+right_count
                profiles += len(taps)
                if i < 3:
                    # An image reflected into the upper half has more than two
                    # selections on that shore. These taps are already oriented.
                    work.charge(8 if background is None else 4)
                    if background is not None and i < 2:
                        continue
                    for t, ref in taps:
                        two = triangles[a]+t
                        if background is not None:
                            # At i=2 the only pair with two selected ends
                            # must have the kind whose physical factor is 2.
                            work.charge(2)
                            if two != int(background < 0):
                                continue
                        one = (h-1)*a+2*i-2*two
                        sectors[i].append(RowView((None, one, two), ref, (), 1))
                        work.charge(5 if background is None else 4)
                        evaluation += 17
                    continue
                offset = triangles[left_count]
                if flip_a and flip_b:
                    offset += 2*(h-a-b)
                elif flip_a:
                    offset += 2*b
                elif flip_b:
                    offset += 2*a
                direction = -1 if flip_a != flip_b else 1
                sign = (signs[0] if flip_a else 1)*(signs[1] if flip_b else 1)
                first_two = offset+direction*first_t
                work.charge(8)
                if i in previous:
                    last_left, last_two = previous[i]
                    anchor = left_count-last_left, first_two-last_two
                    moves[i].add(anchor)
                    work.charge(3)
                    evaluation += 2
                else:
                    anchor = (None, (h-1)*left_count+2*i-2*first_two, first_two)
                    work.charge(4)
                    evaluation += 15
                previous[i] = left_count, first_two
                if direction not in orientations:
                    steps = tuple(((0, direction*(t-s)), ref) for (s, _), (t, ref) in zip(taps, taps[1:]))
                    orientations[direction] = steps, {delta for delta, _ in steps}
                    work.charge(3*len(steps))
                steps, deltas = orientations[direction]
                work.charge(len(deltas))
                moves[i].update(deltas)
                sectors[i].append(RowView(anchor, first_ref, steps, sign))
                # Each step already references its canonical coefficient.
                # Every internal move uses a multiplication and an exact division.
                evaluation += 2*len(taps)+2*len(steps)+1
    program = []
    for i, views in sectors.items():
        jumps = moves[i]
        if jumps:
            evaluation += 10
        work.charge(len(jumps))
        for da, de in jumps:
            evaluation += 2*(abs(da)>1)+2*(abs(de)>1)+2*bool(da and de)
        program.append((i, tuple(jumps), views))
    return program, evaluation, profiles


def _jump_factors(i, h, regular, flipped, moves):
    """At fixed i >= 3 all six bases are nonzero. The ratio depends only on
    the changes in the selected left count and the two-selected exception count.
    """
    r0, r1, r2 = regular[i+2], regular[i+1], regular[i]
    f0, f1, f2 = flipped[i+2], flipped[i+1], flipped[i]
    pn, pd = (r0*f1)**(h-1), (f0*r1)**(h-1)
    qn, qd = f0*r1*r1*f2, r0*f1*f1*r2
    factors = {}
    for da, de in moves:
        x, y = (pn, pd) if da >= 0 else (pd, pn)
        u, v = (qn, qd) if de >= 0 else (qd, qn)
        if abs(da)>1:
            x, y = x**abs(da), y**abs(da)
        if abs(de)>1:
            u, v = u**abs(de), v**abs(de)
        if da and de:
            factors[da, de] = x*u, y*v
        elif da:
            factors[da, de] = x, y
        elif de:
            factors[da, de] = u, v
        else:
            factors[da, de] = 1, 1
    return factors


@dataclass(frozen=True)
class ShoreOrbitPlan:
    route = "shore_orbit_weights"
    points: int
    background: int
    common: int
    representatives: dict
    left_sign: int
    right_sign: int
    setup: int
    evaluation: int
    profiles: int
    root_slots: int
    search: int
    folds: int
    depth: int
    peak_table: int
    program: list
    construction: int

    @property
    def states(self):
        return self.setup+self.evaluation

    def profiles_and_weights(self):
        h = self.points//2
        for (a, b, t), weight in self.representatives.items():
            for l, r, k, sign in _members(h, a, b, t, self.left_sign, self.right_sign):
                i = l+r
                yield (i, l*(h-l)+2*i-2*k, comb(l, 2)+k), sign*weight

    def bias(self):
        regular, flipped = pair_powers(self.points, self.background)
        h = self.points//2
        exceptions = comb(h, 2)+self.points
        value = 0
        for i, moves, views in self.program:
            factors = _jump_factors(i, h, regular, flipped, moves) if moves else {}
            for view in views:
                if i < 3:
                    _, one, two = view.anchor
                    weight, phase = view.first
                    direct = pair_term(self.points, i, exceptions, one, two, weight, regular, flipped)
                    value += direct if view.sign == phase else -direct
                    continue
                if view.anchor[0] is None:
                    _, one, two = view.anchor
                    anchor = pair_term(self.points, i, exceptions, one, two, 1, regular, flipped)
                else:
                    num, den = factors[view.anchor]
                    anchor, rem = divmod(anchor*num, den)
                    assert rem == 0
                term = anchor
                weight, phase = view.first
                subtotal = term*weight
                if phase < 0:
                    subtotal = -subtotal
                for delta, (weight, phase) in view.steps:
                    num, den = factors[delta]
                    term, rem = divmod(term*num, den)
                    assert rem == 0
                    contribution = term*weight
                    subtotal += contribution if phase == 1 else -contribution
                value += subtotal if view.sign == 1 else -subtotal
        return normalized_pair_bias(self.points, value, self.common)


def shore_orbit_plan(word, changes, background, common, work, *, recursive=True, clip=True,
                     local_window=False, skip_zeros=False):
    n = len(word)
    h = n//2
    radix = 1 << (2*n).bit_length()
    stats = FoldStats()
    search = work.steps
    work.charge(n+2)
    left_sign = (-1)**sum(t == 3 for t in word)
    right_sign = (-1)**sum(t == 1 for t in word)
    response = _fold(word, changes, radix, work, stats, recursive,
                     join=(lambda a, b, w: _corner_join(a, b, w, h, radix)) if clip else _join,
                     close=_window_close if local_window else _corner_close)
    return _finish_orbits(response, n, radix, left_sign, right_sign, background, common, work, stats, search, skip_zeros)


def _finish_orbits(response, n, radix, left_sign, right_sign, background, common, work, stats, search, skip_zeros):
    h = n//2
    reps = {}
    work.peak_table = max(work.peak_table, len(response))
    work.charge(len(response))
    for key, weight in response.items():
        if not weight:
            continue
        a, b = divmod(key//radix**2, radix)
        t = key % radix
        work.charge(5)
        if 2*a > h or 2*b > h or (2*a == h and t > b) or (2*b == h and t > a):
            continue
        if (2*a == h and t == b and left_sign < 0) or (2*b == h and t == a and right_sign < 0):
            continue
        reps[a, b, t] = weight
    construction = work.steps
    program, evaluation, profiles = _sector_program(n, reps, (left_sign, right_sign), work,
                                                   background=background if skip_zeros else None)
    return ShoreOrbitPlan(n, background, common, reps, left_sign, right_sign, work.steps, evaluation, profiles,
                          len(response), search, stats.applications, stats.depth, work.peak_table, program, construction)
