"""Close two runs of a balanced four-site cycle tile and its sign complement."""
from collections import Counter
from dataclasses import dataclass

from .cnf_cubic_cross_components import _nonzero
from .cnf_cubic_marked_cycles import FoldStats
from .cnf_cubic_nested_expansion import substitution_seed_plan
from .cnf_cubic_shore_orbits import ShoreOrbitPlan, _finish_orbits


@dataclass(frozen=True)
class BlockRuns:
    first: int
    second: int
    sign: int


def block_runs(word, work):
    """Recover both seams on a cyclic word already certified to alternate shores."""
    n = len(word)
    work.charge(2)
    if n < 8 or n % 4:
        return None
    exceptions = []
    for i, site in enumerate(word):
        work.charge(2)
        if site == word[i-2]:
            work.charge(2)
            exceptions.append(i)
            if len(exceptions) > 4:
                return None
    if len(exceptions) != 4:
        return None
    work.charge(20)
    marked = set(exceptions)
    starts = [i for i in exceptions if (i-1) % n not in marked]
    if len(starts) != 2 or any((i+1) % n not in marked for i in starts):
        return None
    a, b = starts
    distance = b-a
    work.charge(7)
    if distance % 4:
        return None
    sign = 1 - 2*((word[a] ^ word[(a+1) % n]) & 1)
    return BlockRuns(distance//4, (n-distance)//4, sign)


@dataclass
class RunStats:
    steps: int = 0
    probes: int = 0
    products: int = 0
    peak_slots: int = 0


def _advance(current, previous, trace, minus_det, bounds, overflow, work, stats, retained):
    """One Cayley–Hamilton step with both shore degrees clipped before insertion."""
    out = Counter()
    for table, moves in ((current, trace), (previous, minus_det)):
        for delta, factor in moves:
            work.charge(1 + 3*len(table))
            stats.probes += len(table)
            for key, value in table.items():
                target = key + delta
                if (target + bounds) & overflow:
                    continue
                work.charge(2)
                out[target] += factor*value
                stats.products += 1
    stats.steps += 1
    stats.peak_slots = max(stats.peak_slots, retained+len(current)+len(previous)+2*len(out))
    return _nonzero(out, work)


def run_response(runs, work):
    """Use a fixed trace and determinant for each tile; only the mixed seed changes."""
    a, b = sorted((runs.first, runs.second))
    count = a+b
    radix = 1 << (8*count).bit_length()
    x, y = radix**3 + 2*radix, radix**2 + 2*radix
    xx, yy = 2*x, 2*y
    xy = x+y
    trace = ((0, 1), (xx, -1), (yy, -1), (2*xy+4, 1))
    minus_det = tuple((2*xy+j, c) for j, c in enumerate((-1, 4, -6, 4, -1)))
    high = radix//2
    bounds = (high-1-count)*(radix**3 + radix**2)
    overflow = high*(radix**3 + radix**2)
    work.charge(24)
    stats = RunStats()
    def advance(cur, prev, retained=0):
        return _advance(cur, prev, trace, minus_det, bounds, overflow, work, stats, retained)

    unit_trace = dict(trace)
    # tr(AB) = tr(A^2) + delta. Delta has four signed (z-1) terms and one (z-1)^2 term.
    mixed = advance(unit_trace, {0: 2})
    sign = 4*runs.sign
    work.charge(9)
    for start, weight in ((xy, sign), (xy+xx+1, -sign), (xy+yy+1, -sign), (3*xy+4, sign)):
        work.charge(5)
        if ((start+bounds) & overflow) == 0:
            mixed[start] = mixed.get(start, 0) - weight
            mixed[start+1] = mixed.get(start+1, 0) + weight
    for j, weight in enumerate((-8, 16, -8), 1):
        work.charge(3)
        mixed[2*xy+j] = mixed.get(2*xy+j, 0) + weight
    stats.peak_slots = max(stats.peak_slots, len(unit_trace)+2*len(mixed))
    mixed = _nonzero(mixed, work)
    # Along the shorter run retain the pure trace and the trace with one B.
    pure_prev, pure = {0: 2}, unit_trace
    mixed_prev = unit_trace
    del unit_trace
    for _ in range(1, a):
        pure_next = advance(pure, pure_prev, len(mixed_prev)+len(mixed))
        mixed_next = advance(mixed, mixed_prev, len(pure_prev)+len(pure)+len(pure_next))
        pure_prev, pure = pure, pure_next
        mixed_prev, mixed = mixed, mixed_next
        del pure_next, mixed_next
    # tr(A^a B^0) and tr(A^a B) seed the longer run.
    prev, cur = pure, mixed
    del pure_prev, pure, mixed_prev, mixed
    for _ in range(1, b):
        prev, cur = cur, advance(cur, prev)
    return cur, radix, stats


@dataclass(frozen=True)
class BlockRunPlan(ShoreOrbitPlan):
    route = 'block_run_weights'
    runs: BlockRuns
    recurrence_steps: int
    coefficient_probes: int
    coefficient_products: int
    peak_recurrence_slots: int


def block_run_plan(word, background, common, work, *, point_phase, clique, nested_tiles=False):
    n = len(word)
    # Two popcounts on the already recovered physical masks, priced in 64-bit limbs.
    work.charge(4 + 3*((n+63)//64))
    if n % 4 or point_phase.bit_count() != n//2 or (point_phase & clique).bit_count() != n//4:
        return None
    runs = block_runs(word, work)
    if runs is None:
        return None
    if nested_tiles:
        work.charge(2)
        if runs.first == runs.second == 2:
            # AABB rotates to ABBA. The two recovered seams certify the second-level seed.
            return substitution_seed_plan(2,runs.sign,background,common,work)
    search = work.steps
    table, radix, stats = run_response(runs, work)
    sign = (-1)**(runs.first+runs.second)
    plan = _finish_orbits(table, n, radix, sign, sign, background, common, work, FoldStats(), search, True)
    return BlockRunPlan(**vars(plan), runs=runs, recurrence_steps=stats.steps,
                        coefficient_probes=stats.probes, coefficient_products=stats.products,
                        peak_recurrence_slots=stats.peak_slots)
