"""Count signed pair grids with a clique and a cross graph of paths and cycles."""
from collections import Counter
from dataclasses import dataclass
from math import comb

from .cnf_cubic_complete_grid import _zero_weights
from .cnf_cubic_point_classes import normalized_pair_bias, pair_powers, pair_term


def _rotation(word):
    """Least cyclic rotation, discarding a whole losing prefix after each mismatch."""
    doubled = word + word
    a, b, offset = 0, 1, 0
    n = len(word)
    while a < n and b < n and offset < n:
        x, y = doubled[a + offset], doubled[b + offset]
        if x == y:
            offset += 1
            continue
        if x > y:
            a = max(a + offset + 1, b + 1)
        else:
            b = max(b + offset + 1, a + 1)
        offset = 0
    start = min(a, b)
    return doubled[start:start+n]


def cross_components(neighbors, phase, background):
    """Recover the shores, then describe components up to signed path/cycle isomorphism."""
    full = (1 << len(neighbors)) - 1
    rows = (neighbors if background == 1 else
            [row ^ full ^ (1 << v) for v, row in enumerate(neighbors)])
    clique = sum(1 << v for v, row in enumerate(rows) if row.bit_count() > 2)
    if clique.bit_count() < 4 or clique == full:
        return None
    cross = []
    for v, row in enumerate(rows):
        if clique & (1 << v):
            if (row & clique) != (clique ^ (1 << v)):
                return None
            row &= ~clique
        elif row & ~clique:
            return None
        if row.bit_count() > 2:
            return None
        cross.append(row)
    if all(row.bit_count() < 2 for row in cross):
        return None  # The matching and point-class plans cover these inputs.

    remaining = full
    words = Counter()
    # Visiting endpoints first makes every nontrivial path start at a true endpoint.
    for start in sorted(range(len(rows)), key=lambda v: cross[v].bit_count()):
        if not remaining & (1 << start):
            continue
        v = start
        word = []
        while True:
            remaining ^= 1 << v
            word.append((2 if clique & (1 << v) else 0) | ((phase >> v) & 1))
            following = cross[v] & remaining
            if not following:
                break
            v = (following & -following).bit_length()-1
        cycle = len(word) > 2 and bool(cross[v] & (1 << start))
        forward, reverse = tuple(word), tuple(reversed(word))
        if cycle:
            forward, reverse = _rotation(forward), _rotation(reverse)
        words[cycle, min(forward, reverse)] += 1
    return clique, sum(row.bit_count() for row in cross)//2, tuple(sorted(words.items()))


class _LimitReached(Exception):
    pass


@dataclass
class Work:
    limit: int | None
    steps: int = 0
    local_builds: int = 0
    joins: int = 0
    peak_table: int = 0

    def charge(self, steps):
        if self.limit is not None and self.steps + steps > self.limit:
            raise _LimitReached
        self.steps += steps


def _nonzero(table, work):
    work.peak_table = max(work.peak_table, len(table))
    work.charge(len(table))
    return {key: value for key, value in table.items() if value}


def _local_response(cycle, word, radix, work, *, split_first=False):
    # A packed monomial records clique zeros, outside zeros, selected degree sum,
    # and doubly selected cross edges, in descending radix positions.
    work.local_builds += 1
    sides = (radix**2, radix**3)
    n = len(word)
    if not split_first and (n <= 3 or (cycle and n == 4)):
        # These components are complete bipartite, including isolated vertices.
        weights = []
        for side in (0, 1):
            phases = [t & 1 for t in word if t >> 1 == side]
            weights.append(_zero_weights(len(phases), sum(phases)))
        right, left = weights
        work.charge(len(left) + len(right))
        result = {}
        for a, wa in enumerate(left):
            for b, wb in enumerate(right):
                work.charge(1 + 6*bool(wa and wb))
                if wa and wb:
                    degree = a*(len(right)-1) + b*(len(left)-1)
                    result[a*sides[1] + b*sides[0] + degree*radix + a*b] = wa*wb
        work.peak_table = max(work.peak_table, len(result))
        return result

    live = {(0, 0): {0: 1}}
    for j, t in enumerate(word):
        boundary = {}
        degree = 2 if cycle or 0 < j < n-1 else 1
        base = sides[t >> 1] + radix*degree
        for (first, last), items in live.items():
            first_zero = 1 if cycle and j == 0 else first
            final = j == n-1
            closed = (first if split_first else 0, 0)
            skip = boundary.setdefault(closed if final else (first, 0), Counter())
            take = boundary.setdefault(closed if final else (first_zero, 1), Counter())
            delta = base + last + (first if cycle and final else 0)
            # One offset addition, one signed addition and one ordinary addition per entry.
            work.charge(3*len(items) + 1)
            for key, count in items.items():
                skip[key] += -count if t & 1 else count
                take[key + delta] += count
        work.peak_table = max(work.peak_table, sum(map(len, boundary.values())))
        live = {bits: _nonzero(table, work) for bits, table in boundary.items()}
    return (live[0, 0], live[1, 0]) if split_first else live[0, 0]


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


def _join(left, right, work):
    """Sparse polynomial product. Squaring shares both orders of each unequal pair."""
    result = Counter()
    work.joins += 1
    if left is right:
        terms = list(left.items())
        work.charge(3*len(terms) + 4*comb(len(terms), 2))
        for i, (a, x) in enumerate(terms):
            result[2*a] += x*x
            for j in range(i):
                b, y = terms[j]
                result[a+b] += 2*x*y
    else:
        work.charge(3*len(left)*len(right))
        for a, x in left.items():
            for b, y in right.items():
                result[a+b] += x*y
    return _nonzero(result, work)


@dataclass(frozen=True)
class CrossComponentPlan:
    route = "cross_component_weights"
    points: int
    clique: int
    background: int
    exceptions: int
    words: tuple
    terms: dict
    common: int
    setup: int
    evaluation: int
    local_builds: int
    joins: int
    peak_table: int

    @property
    def states(self):
        return self.setup + self.evaluation

    def bias(self):
        regular, flipped = pair_powers(self.points, self.background)
        scalar = sum(pair_term(self.points, i, self.exceptions, one, two, weight, regular, flipped)
                     for (i, one, two), weight in self.terms.items())
        return normalized_pair_bias(self.points, scalar, self.common)


def _compile(k, chart, background, common, reuse, work):
    _, _, words = chart
    radix = 1 << (2*k).bit_length()  # No carry, even when every cross endpoint is selected.
    product = None
    for (cycle, word), copies in words:
        work.charge(copies)  # Dispatch each component to its signed word.
        for _ in range(1 if reuse else copies):
            power = _local_response(cycle, word, radix, work)
            exponent = copies if reuse else 1
            while exponent:
                if exponent & 1:
                    product = power if product is None else _join(product, power, work)
                exponent //= 2
                if exponent:
                    power = _join(power, power, work)

    return _finish(k, chart, background, common, product, radix, work)


def _finish(k, chart, background, common, product, radix, work):
    clique, edges, words = chart
    size = clique.bit_count()
    cycles_only = all(cycle for (cycle, _), _ in words)
    work.charge(3*(size+1) + (8 if cycles_only else 9)*len(product))
    clique_cut = [a*(size-a) for a in range(size+1)]
    clique_inside = [comb(a, 2) for a in range(size+1)]
    terms = Counter()
    for key, weight in product.items():
        key, both = divmod(key, radix)
        key, degree = divmod(key, radix)
        a, b = divmod(key, radix)
        one = clique_cut[a] + degree-2*both
        two = clique_inside[a] + both
        profile = a+b, one, two
        if cycles_only:
            # one+2*two = (size-1)*a + 2*(a+b), so this projection is injective.
            terms[profile] = weight
        else:
            terms[profile] += weight
    if not cycles_only:
        terms = _nonzero(terms, work)
    # The same six powered factors and normalization as in the other pair routes.
    evaluation = 3*(k+1) + 2 + 15*len(terms)
    return CrossComponentPlan(k, clique, background, comb(size, 2)+edges, words, terms, common,
                              work.steps, evaluation, work.local_builds, work.joins, work.peak_table)


def component_charts(neighbors, point_phase):
    return tuple((sign, cross_components(neighbors, point_phase, sign)) for sign in (1, -1))


def cross_component_plan(neighbors, point_phase, common, *, reuse=True, compile_limit=None, audit=None, charts=None):
    """Only materialize responses while their construction can fit the caller's allowance."""
    best = None
    if charts is None:
        charts = component_charts(neighbors, point_phase)
    for background, chart in charts:
        if chart is None:
            if audit is not None:
                audit.append(dict(background=background, status="excluded", setup=0))
            continue
        work = Work(compile_limit)
        try:
            candidate = _compile(len(neighbors), chart, background, common, reuse, work)
        except _LimitReached:
            if audit is not None:
                audit.append(dict(background=background, status="limited", setup=work.steps))
            continue
        if audit is not None:
            audit.append(dict(background=background, status="priced", setup=work.steps, price=candidate.states))
        if best is None or candidate.states < best.states:
            best = candidate
            compile_limit = best.states if compile_limit is None else min(compile_limit, best.states)
    return best
