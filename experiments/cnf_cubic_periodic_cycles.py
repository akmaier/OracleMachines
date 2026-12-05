"""Close a periodic signed cycle via its two-state transfer trace and determinant."""
from collections import Counter
from dataclasses import dataclass
from functools import partial
from math import comb

from .cnf_cubic_cross_components import (
    CrossComponentPlan, Work, _LimitReached, _finish, _join, _local_response, _nonzero, _segment_trace, component_charts,
)
from .cnf_cubic_cycle_intervals import interval_plan, interval_template
from .cnf_cubic_block_runs import block_run_plan
from .cnf_cubic_marked_cycles import two_mark_plan, two_mark_template
from .cnf_cubic_shore_orbits import shore_orbit_plan
from .cnf_cubic_tile_words import switched_tile_plan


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


def _price_candidates(builders, background, search, limit, audit):
    best = None
    for name, build in builders:
        work = Work(limit, steps=search)
        try:
            plan = build(work)
            if plan is None:
                if audit is not None:
                    audit.append(dict(background=background, candidate=name, search=search, setup=work.steps,
                                      status="excluded"))
                continue
        except _LimitReached:
            if audit is not None:
                audit.append(dict(background=background, candidate=name, search=search, setup=work.steps,
                                  status="limited"))
            continue
        if audit is not None:
            audit.append(dict(background=background, candidate=name, search=search, setup=work.steps,
                              status="priced", price=plan.states))
        if best is None or plan.states < best[0].states:
            best = plan, work
        if limit is not None and plan.states <= limit:
            break
    return best


def _compare_marked(word, template, chart, background, common, search, limit, audit, cycle_windows,
                    use_orbits, run_builder):
    def orbit(work):
        return shore_orbit_plan(word, template[1], background, common, work,
                                local_window=cycle_windows, skip_zeros=cycle_windows)

    def marked(work):
        return two_mark_plan(word, template, chart, background, common, work)

    # Four-vertex halves already have an elementary closed trace.
    builders = [("marked", marked)]
    if use_orbits:
        builders.insert(0 if len(word)//2 > 4 else 1, ("orbit", orbit))
    if run_builder is not None:
        builders.insert(0, ("balanced block runs", run_builder))
    return _price_candidates(builders, background, search, limit, audit)


def periodic_cycle_plan(neighbors, point_phase, common, *, compile_limit=None, audit=None, charts=None,
                        share_boundary=True, two_mark_cycles=False, shore_orbits=False, cycle_windows=False,
                        cycle_intervals=False, split_intervals=False, half_squares=False, cycle_cuts=False,
                        run_powers=False, tile_words=False, nested_tiles=False, edited_tiles=False):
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
            # Four switches on exactly four tiles force the alternating period-eight word.
            if tile_words and len(word) % 4 == 0 and (len(word) > 16 or
                    (len(word) == 16 and rep is not None and rep.defect is None and len(rep.segment) == 8)):
                build = partial(switched_tile_plan, word, point_phase, chart[0], background, common,
                                nested_tiles=nested_tiles, edited_tiles=edited_tiles)
                choice = _price_candidates((("ordered tile word", build),), background, work.steps+1,
                                           compile_limit, audit)
                if choice is not None:
                    tile_plan, _ = choice
                    if best is None or tile_plan.states < best.states:
                        best = tile_plan
                    if compile_limit is not None and tile_plan.states <= compile_limit:
                        compile_limit = best.states
                        # A single substitution block has complementary halves. A mixed root
                        # can expose a shorter interval that undercuts the tile construction.
                        depth = tile_plan.substitution_depth
                        if not tile_plan.edit_depth and (not depth or tile_plan.tile_count == 1 << depth):
                            continue
            if rep is None:
                run_builder = (partial(block_run_plan, word, background, common,
                                       point_phase=point_phase, clique=chart[0], nested_tiles=nested_tiles)
                               if run_powers else None)
                template = two_mark_template(word, work) if two_mark_cycles else None
                search = work.steps
                if template is None:
                    span = None
                    if cycle_windows and shore_orbits and two_mark_cycles and cycle_intervals:
                        search = 0  # The interval scan is still part of recognition if the limit intervenes.
                        span = interval_template(word, work)
                    search = work.steps
                    builders = []
                    if span is not None:
                        forward = partial(interval_plan, word, span, background, common)
                        use_split = split_intervals and 5 <= span.width <= 8
                        # A sign flip on a whole even-sized shore preserves total sign parity.
                        if half_squares and split_intervals and (len(word) % 8 or span.changes % 2 == 0):
                            square = partial(forward, split=use_split, square=True)
                            if cycle_cuts and span.changes == len(word)//2 and len(word) % 8 == 0:
                                builders.append(("selected half square", partial(square, choose_cut=True)))
                            builders.append(("half square", square))
                        if use_split:
                            builders.append(("split interval", partial(forward, split=True)))
                        builders.append(("forward interval", forward))
                    if run_builder is not None and (span is None or span.width == span.changes):
                        # Short intervals already have cheap folds. Try their existing plans first.
                        position = 0 if span is None or span.width == len(word)//2 else len(builders)
                        builders.insert(position, ("balanced block runs", run_builder))
                    if not builders:
                        if audit is not None:
                            audit.append(dict(background=background, status="no repeat", setup=work.steps, search=search))
                        continue
                    if len(builders) == 1 and span is not None:
                        candidate = forward(work)
                    else:
                        choice = _price_candidates(builders, background, search, compile_limit, audit)
                        if choice is None:
                            continue
                        candidate, work = choice
                elif (shore_orbits and not template[0]) or run_builder is not None:
                    choice = _compare_marked(word, template, chart, background, common, search, compile_limit, audit,
                                             cycle_windows, shore_orbits and not template[0], run_builder)
                    if choice is None:
                        continue
                    candidate, work = choice
                else:
                    candidate = two_mark_plan(word, template, chart, background, common, work)
            else:
                search = work.steps
                radix = 1 << (2*len(word)).bit_length()
                response, retained = _trace_power(rep, radix, work, share_boundary)
                plan = _finish(len(word), chart, background, common, response, radix, work)
                candidate = PeriodicCyclePlan(**vars(plan), repetition=rep, period_search=search, power_entries=retained)
        except _LimitReached:
            if audit is not None:
                audit.append(dict(background=background, status="limited", setup=work.steps, search=search or work.steps))
            continue
        if audit is not None:
            audit.append(dict(background=background, status="priced", setup=work.steps, search=search,
                              price=candidate.states))
        if best is None or candidate.states < best.states:
            best = candidate
            compile_limit = best.states if compile_limit is None else min(compile_limit, best.states)
    return best
