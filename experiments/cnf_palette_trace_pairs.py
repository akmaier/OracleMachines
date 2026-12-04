"""Recognize XORs of two products of up to three affine parities in a supplied trace chart."""
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
from math import gcd

from . import cnf_palette_cyclic_minor as minor
from . import cnf_palette_subfield_witness as witness
from . import cnf_palette_trace_factors as single


class PolarWindow:
    """Polarized coefficients on the first seven Frobenius indices, in the physical field."""

    def __init__(self, chart, read, step=1):
        if not 0 < step < chart.s or gcd(step, chart.s) != 1:
            raise ValueError('Frobenius step must generate all conjugates')
        self.step = step
        self.chart = chart
        self.read = read
        self.words = {}
        self.entries = {}

    def __call__(self, indices):
        indices = tuple(sorted(i * self.step % self.chart.s for i in indices))
        if len(set(indices)) != len(indices):
            return 0
        if indices not in self.entries:
            s = self.chart.s
            key, shift = witness.trace_orbit(s, indices)
            if key not in self.words:
                value = self.read(key)
                if value < 0 or value.bit_length() > s:
                    raise ValueError('coefficient exceeds field width')
                if len(key) == 2 and 2 * key[1] == s:
                    value ^= minor.rotate(value, s // 2, s)
                elif len(key) == 3 and key[1] * 3 == s and key[2] == 2 * key[1]:
                    value ^= minor.rotate(value, s // 3, s) ^ minor.rotate(value, 2 * s // 3, s)
                self.words[key] = value
            rotated = minor.rotate(self.words[key], shift, s)
            self.entries[indices] = witness.linear_image(rotated, self.chart.to_physical)
        return self.entries[indices]


def support_roots(window, degree):
    """Propose the essential space of a degree-two or degree-three exterior form of support <= 6."""
    chart = window.chart
    s = chart.s
    width = min(s, 6)
    columns = tuple(combinations(range(width), degree - 1))
    unit = witness.linear_image((1 << s) - 1, chart.to_physical)
    pivots = []
    for i in range(min(s, 7)):
        row = [window((i, *tail)) for tail in columns]
        relation = [0] * 7
        relation[i] = unit
        for pivot, other, previous in pivots:
            coefficient = row[pivot]
            if coefficient:
                def eliminate(values, basis):
                    return [chart.mul(x, other[pivot]) ^ chart.mul(y, coefficient)
                            for x, y in zip(values, basis)]
                row = eliminate(row, other)
                relation = eliminate(relation, previous)
        pivot = next((j for j, v in enumerate(row) if v), None)
        if pivot is not None:
            pivots.append((pivot, row, relation))
            continue
        if i == 0:
            return ()
        # The relation is a linearized polynomial on the binary dual space.
        return single.linearized_kernel(chart, relation[:i + 1], window.step)
    if s <= 6:
        return tuple(1 << j for j in range(s))
    return None


def _determinant(rows, cols, mul):
    a, b = rows[:2]
    i, j = cols[:2]
    if len(cols) == 2:
        return mul(a[i], b[j]) ^ mul(a[j], b[i])
    c = rows[2]
    k = cols[2]
    return (mul(a[i], mul(b[j], c[k]) ^ mul(b[k], c[j])) ^
            mul(a[j], mul(b[k], c[i]) ^ mul(b[i], c[k])) ^
            mul(a[k], mul(b[i], c[j]) ^ mul(b[j], c[i])))


def _compact_coefficients(chart, window, masks, degree):
    """Invert the exterior power of the square Moore matrix in at most six dimensions."""
    r = len(masks)
    indices = list(combinations(range(r), degree))
    duals = [chart.dual(m) for m in masks]
    rows = [[witness.linear_image(minor.rotate(d, i * window.step, chart.s), chart.to_physical)
             for d in duals] for i in range(r)]
    row_blocks = [[rows[i] for i in key] for key in indices]
    columns = [sum(_determinant(block, col, chart.mul) << (j * chart.s)
                   for j, block in enumerate(row_blocks)) for col in indices]
    target = sum(window(key) << (j * chart.s) for j, key in enumerate(indices))
    try:
        return minor.coordinates(target, minor.binary_basis(columns))
    except KeyError:
        return None


def _subspaces(r, degree):
    """Enumerate each binary row space once using reduced echelon bases."""
    for pivots in combinations(range(r), degree):
        free = [(i, j) for i, pivot in enumerate(pivots)
                for j in range(pivot + 1, r) if j not in pivots]
        for word in range(1 << len(free)):
            rows = [1 << p for p in pivots]
            for k, (i, j) in enumerate(free):
                if word & (1 << k):
                    rows[i] |= 1 << j
            yield tuple(rows)


@lru_cache(maxsize=7)
def simple_tops(r):
    """One representative per decomposable nonzero cubic in the bounded support."""
    columns = [sum(1 << i for i in key) for key in combinations(range(r), 3)]
    result = {}
    for rows in _subspaces(r, 3):
        word = sum(1 << j for j, col in enumerate(columns)
                   if len(minor.binary_basis(m & col for m in rows)) == 3)
        result[word] = rows
    return result


def _split_top(r, word):
    if not word:
        return ()
    singles = simple_tops(r)
    if word in singles:
        return (singles[word],)
    for top, rows in singles.items():
        if word ^ top in singles:
            return rows, singles[word ^ top]
    return None


def _subtract(chart, observed, products):
    for rows in products:
        for key, v in single.canonical_terms(chart.product_trace(rows), chart.s).items():
            value = observed.get(key, 0) ^ v
            if value:
                observed[key] = value
            else:
                observed.pop(key, None)


def propose_products(chart, read, degree=3, *, step=1):
    """Read boundedly many raw orbit coefficients and propose homogeneous terms modulo lower degree.

    Under the two-product promise the cubic proposal is exact. Untrusted inputs
    require a whole-table check. The quadratic case assumes support at most six.
    """
    if degree not in (2, 3):
        raise ValueError('expected cubic or quadratic degree')
    window = PolarWindow(chart, read, step)
    roots = support_roots(window, degree)
    if roots is None:
        return None
    masks = single.physical_basis(chart, roots)
    word = _compact_coefficients(chart, window, masks, degree)
    if word is None:
        return None
    if degree == 3:
        split = _split_top(len(masks), word)
        if split is None:
            return None
        products = [tuple(single._linear_combination(masks, v) for v in rows) for rows in split]
    else:
        products = [pair for j, pair in enumerate(combinations(masks, 2)) if word & (1 << j)]
    return masks, products, len(window.words)


def _peel(chart, observed, degree):
    proposal = propose_products(chart, lambda key: observed.get(key, 0), degree)
    if proposal is None:
        return None
    _subtract(chart, observed, proposal[1])
    if any(len(key) == degree for key in observed):
        return None
    return proposal


@lru_cache(maxsize=7)
def _affine_flats(r):
    """Truth tables for indicators of codimension at most three in the recovered quotient."""
    full = (1 << (1 << r)) - 1
    parities = [sum(((m & t).bit_count() % 2) << t for t in range(1 << r))
                for m in range(1 << r)]
    flats = {}
    for degree in range(min(r, 3) + 1):
        for rows in _subspaces(r, degree):
            for syndrome in range(1 << degree):
                table = full
                for i, row in enumerate(rows):
                    table &= parities[row] if syndrome & (1 << i) else full ^ parities[row]
                flats[table] = rows, syndrome
    return flats


@dataclass
class AffineProductPair:
    width: int
    masks: tuple
    table: int
    products: tuple
    cubic_support: int
    cubic_proposal_words: int | None

    def completion(self, fixed=0, values=0):
        """Return the number of satisfying completions and one original-coordinate label."""
        if fixed < 0 or fixed.bit_length() > self.width or values < 0 or values & ~fixed:
            raise ValueError('invalid partial assignment')
        rhs = sum(((m & values).bit_count() % 2) << i for i, m in enumerate(self.masks))
        columns = (0 if fixed & (1 << j) else sum(((m >> j) & 1) << i for i, m in enumerate(self.masks))
                   for j in range(self.width))
        pivots = minor.binary_basis(columns)
        count = 0
        model = None
        for syndrome in range(1 << len(self.masks)):
            if self.table & (1 << syndrome):
                try:
                    label = minor.coordinates(rhs ^ syndrome, pivots)
                except KeyError:
                    continue
                count += 1 << (self.width - fixed.bit_count() - len(pivots))
                if model is None:
                    model = values ^ label
        return count, model


def factor_pair(chart, trace, constant=0):
    """Exact membership and a physical witness for an XOR of up to two affine products."""
    if constant not in (0, 1):
        raise ValueError('expected a binary constant')
    observed = single.canonical_terms(trace, chart.s)
    cubic = _peel(chart, observed, 3)
    if cubic is None:
        return None
    quadratic = _peel(chart, observed, 2)
    if quadratic is None:
        return None
    support, products, reads = cubic
    q_support, pairs, _ = quadratic
    linear = single.physical_basis(chart, (observed[(0,)],)) if (0,) in observed else ()
    return _fit_flats(chart.s, support, products, q_support, pairs, linear, constant, reads)


def _fit_flats(width, support, products, q_support, pairs, linear, constant, reads):
    basis = minor.binary_basis((*support, *q_support, *linear))
    if len(basis) > 6:
        return None
    masks = tuple(v for v, _ in basis.values())
    pivots = minor.binary_basis(masks)
    terms = [tuple(minor.coordinates(m, pivots) for m in rows)
             for rows in (*products, *pairs, *((m,) for m in linear))]
    table = 0
    for t in range(1 << len(masks)):
        bit = constant
        for rows in terms:
            bit ^= all((m & t).bit_count() % 2 for m in rows)
        table |= bit << t
    flats = _affine_flats(len(masks))
    if not table:
        recipe = ()
    elif table in flats:
        recipe = (flats[table],)
    else:
        recipe = next(((flat, flats[table ^ v]) for v, flat in flats.items() if table ^ v in flats), None)
        if recipe is None:
            return None
    physical = tuple((tuple(single._linear_combination(masks, row) for row in rows), b) for rows, b in recipe)
    return AffineProductPair(width, masks, table, physical, len(support), reads)


def _active_bits(word):
    while word:
        bit = word & -word
        yield bit
        word ^= bit


def _pivot_basis(columns):
    """Echelon masks with identity columns at the returned physical coordinate positions."""
    rows = {}
    for value in columns:
        while value:
            i = value.bit_length() - 1
            if i not in rows:
                rows[i] = value
                if len(rows) > 6:
                    return None
                break
            value ^= rows[i]
    indices = sorted(rows)
    for i in indices:
        for j in indices:
            if j > i and rows[j] & (1 << i):
                rows[j] ^= rows[i]
    return tuple(rows[i] for i in indices), tuple(1 << i for i in indices)


def factor_binary_pair(width, terms):
    """Recognize the same family directly from an XOR of physical square-free ANF monomials."""
    if width < 0:
        raise ValueError('invalid binary width')
    active = set()
    for monomial in terms:
        if monomial < 0 or monomial.bit_length() > width or monomial.bit_count() > 3:
            raise ValueError('expected binary monomials through degree three')
        active.symmetric_difference_update((monomial,))
    contractions = {}
    quadratic = [0] * width
    linear = 0
    for m in active:
        if m.bit_count() == 3:
            for bit in _active_bits(m):
                contractions[m ^ bit] = contractions.get(m ^ bit, 0) ^ bit
        elif m.bit_count() == 2:
            for bit in _active_bits(m):
                quadratic[bit.bit_length() - 1] ^= m ^ bit
        elif m:
            linear ^= m
    basis = _pivot_basis(contractions.values())
    if basis is None:
        return None
    support, pivots = basis
    top = sum(1 << j for j, cols in enumerate(combinations(pivots, 3)) if sum(cols) in active)
    split = _split_top(len(support), top)
    if split is None:
        return None
    products = [tuple(single._linear_combination(support, row) for row in rows) for rows in split]
    for a, b, c in products:
        linear ^= a & b & c
        # The quadratic coefficient at i,j is p(e_i+e_j) + p(e_i) + p(e_j).
        # Group columns of equal three-bit syndrome to compute a whole row at once.
        columns = [((a >> i) & 1) | (((b >> i) & 1) << 1) | (((c >> i) & 1) << 2)
                   for i in range(width)]
        buckets = [0] * 8
        for i, v in enumerate(columns):
            buckets[v] |= 1 << i
        neighbors = [sum(bucket for w, bucket in enumerate(buckets)
                         if ((v ^ w) == 7) ^ (v == 7) ^ (w == 7)) for v in range(8)]
        for i, v in enumerate(columns):
            quadratic[i] ^= neighbors[v]
    basis = _pivot_basis(quadratic)
    if basis is None:
        return None
    q_support, pivots = basis
    pairs = []
    for i, j in combinations(range(len(pivots)), 2):
        if quadratic[pivots[i].bit_length() - 1] & pivots[j]:
            a, b = q_support[i], q_support[j]
            pairs.append((a, b))
            linear ^= a & b
    return _fit_flats(width, support, products, q_support, pairs, (linear,) if linear else (),
                      int(0 in active), None)
