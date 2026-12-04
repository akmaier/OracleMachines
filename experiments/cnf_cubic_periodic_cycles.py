"""Close a periodic signed cycle via its two-state transfer trace and determinant."""
from collections import Counter
from dataclasses import dataclass
from math import comb

from .cnf_cubic_cross_components import (
    CrossComponentPlan, Work, _LimitReached, _finish, _join, _local_response, _nonzero, component_charts,
)


@dataclass(frozen=True)
class Repetition:
    segment: tuple
    copies: int
    # Position in the recovered cycle word whose phase differs from the template.
    defect: int | None


def repetition(word, work):
    """Shortest proper shore-preserving repeat allowing at most one flipped phase."""
    n = len(word)
    for period in range(2, n//2+1, 2):
        work.charge(1)
        if n % period:
            continue
        copies = n//period
        segment = []
        defect = None
        for offset in range(period):
            work.charge(copies + 2)
            column = word[offset::period]
            negatives = sum(t & 1 for t in column)
            majority = int(2*negatives > copies)
            errors = min(negatives, copies-negatives)
            if errors > 1 or (errors and defect is not None):
                break
            if errors:
                work.charge(copies)
                defect = offset + period*next(j for j, t in enumerate(column) if (t & 1) != majority)
            segment.append((word[offset] & 2) | majority)
        else:
            return Repetition(tuple(segment), copies, defect)
    return None


def _segment_trace(word, radix, work):
    if len(word) != 2:
        return _local_response(True, word, radix, work)
    # Closing two vertices uses the cross edge twice. A simple K1,1 has only one edge.
    work.local_builds += 1
    work.charge(10)
    clique, outside = sorted(word, reverse=True)
    s, t = 1-2*(clique & 1), 1-2*(outside & 1)
    x, y = radix**3 + 2*radix, radix**2 + 2*radix
    return {0: s*t, x: t, y: s, x+y+2: 1}


def _trace_power(rep, radix, work, share_boundary):
    segment, q, defect = rep.segment, rep.copies, rep.defect
    p = len(segment)
    marked = None
    if defect is not None and share_boundary and p > 4:
        start = defect % p
        ordered = segment[start:] + segment[:start]
        off, on = _local_response(True, ordered, radix, work, split_first=True)
        trace, marked = {}, {}
        keys = off.keys() | on.keys()
        work.charge(p + 4*len(keys))
        for key in keys:
            a, b = off.get(key, 0), on.get(key, 0)
            total, difference = b+a, b-a
            if total:
                trace[key] = total
            if difference:
                marked[key] = difference
    else:
        trace = _segment_trace(segment, radix, work)
    powers = {0: {0: 1}, 1: trace}

    def power(n):
        if n not in powers:
            if n % 2:
                powers[n] = _join(power(n-1), trace, work)
            else:
                half = power(n//2)
                powers[n] = _join(half, half, work)
        return powers[n]

    # The determinant is a signed monomial times (z-1)^p.
    shift = (p//2)*(radix**3 + radix**2) + 2*p*radix
    sign = -1 if sum(t & 1 for t in segment) % 2 else 1
    n = q if defect is None else q-1
    result = Counter()
    work.charge(p+4)
    for j in range(n//2+1):
        layer = power(n-2*j)
        w = comb(n-j, j)
        if defect is None:
            w = w*q//(q-j)
        if sign == 1 and j % 2:
            w = -w
        if not j:
            work.charge(len(layer))
            result.update(layer)
            continue
        degree = p*j
        work.charge(4 + 3*(degree+1) + 3*len(layer)*(degree+1))
        for t in range(degree+1):
            delta = shift*j+t
            multiplier = w*comb(degree, t)
            if (degree-t) % 2:
                multiplier = -multiplier
            for key, value in layer.items():
                result[key+delta] += value*multiplier
    result = _nonzero(result, work)
    if defect is not None:
        if marked is None:
            changed = list(segment)
            changed[defect % p] ^= 1
            marked = _segment_trace(changed, radix, work)
        result = _join(result, marked, work)
    return result, sum(map(len, powers.values()))


@dataclass(frozen=True)
class PeriodicCyclePlan(CrossComponentPlan):
    route = "periodic_cycle_weights"
    repetition: Repetition
    period_search: int
    power_entries: int


def periodic_cycle_plan(neighbors, point_phase, common, *, compile_limit=None, audit=None, charts=None,
                        share_boundary=True):
    """Price a single connected cycle, keeping an optional ledger for both sign choices."""
    best = None
    if charts is None:
        charts = component_charts(neighbors, point_phase)
    for background, chart in charts:
        if chart is None or len(chart[2]) != 1:
            continue
        ((cycle, word), copies), = chart[2]
        if not cycle or copies != 1 or len(word) < 6:
            continue
        work = Work(compile_limit)
        search = 0
        try:
            rep = repetition(word, work)
            search = work.steps
            if rep is None:
                if audit is not None:
                    audit.append(dict(background=background, status="no repeat", setup=search, search=search))
                continue
            radix = 1 << (2*len(word)).bit_length()
            response, retained = _trace_power(rep, radix, work, share_boundary)
            plan = _finish(len(word), chart, background, common, response, radix, work)
        except _LimitReached:
            if audit is not None:
                audit.append(dict(background=background, status="limited", setup=work.steps, search=search or work.steps))
            continue
        candidate = PeriodicCyclePlan(**vars(plan), repetition=rep, period_search=search, power_entries=retained)
        if audit is not None:
            audit.append(dict(background=background, status="priced", setup=work.steps, search=search,
                              price=candidate.states))
        if best is None or candidate.states < best.states:
            best = candidate
            compile_limit = best.states if compile_limit is None else min(compile_limit, best.states)
    return best
