"""Decode one- and two-term Frobenius marks by a weighted graph on cubic monomials."""
from itertools import combinations
from math import comb

from . import cnf_palette_cubic_profiles as cubic


def subfield_pairs(s):
    """Optimal fixed F4-linear marks, as lists of powers. Exponents are Frobenius indices."""
    if s < 4 or s % 2:
        raise ValueError('the four-element subfield requires even width at least four')
    if s == 6:
        return [(2,)]
    n = s // 2
    m = n // 2
    if n % 2:
        outgoing = list(range(1, n, 2))
    else:
        outgoing = [d if d % 2 else n - d for d in range(1, m)] + [m]
    anchor = 2 * outgoing[-1]
    return [(2 * d, anchor) for d in outgoing[:-1]]


def trace_coordinates(s, mul, unit):
    axes = tuple(1 << i for i in range(s))
    trace_mask, gram = cubic.trace_gram(axes, mul, unit)
    conjugates = [cubic.trace_duals(gram)]
    for _ in range(1, s):
        conjugates.append([mul(x, x) for x in conjugates[-1]])
    return trace_mask, conjugates


def linearized_coefficients(row, conjugates, mul):
    """Interpolate the linear map from its physical basis images using trace-dual coordinates."""
    s = len(conjugates)
    if len(row) != s or any(v < 0 or v.bit_length() > s for v in row):
        raise ValueError('invalid binary-linear profile')
    coefficients = []
    for dual in conjugates:
        value = 0
        for x, y in zip(row, dual):
            value ^= mul(x, y)
        coefficients.append(value)
    return coefficients


class BinomialChart:
    """A spanning forest solves the lifted cubic equations. Trace descent returns binary slopes."""

    @classmethod
    def recognize(cls, profiles, s, mul, *, unit=None, bases=None, cyclic_fallback=False, cyclic_executable=None):
        if s < 4:
            raise ValueError('at least four selectors are required')
        maps = tuple(tuple(row) for row in profiles)
        unit = cubic.field_unit(s, mul) if unit is None else unit
        trace_mask, conjugates = trace_coordinates(s, mul, unit)
        coefficients = [linearized_coefficients(row, conjugates, mul) for row in maps]
        # Scalar identity terms contribute only to the free selector.
        specs = [[(d, c) for d, c in enumerate(row) if d and c] for row in coefficients]
        bases = cubic.frobenius_basis(s, mul) if bases is None else bases
        if all(len(row) <= 2 for row in specs):
            return cls(maps, specs, bases, unit, trace_mask, conjugates, mul)
        chart = TransportedChart.recognize(maps, coefficients, bases, unit, trace_mask, conjugates, mul,
                                          cyclic_executable=cyclic_executable)
        if chart is None and cyclic_fallback and all(c in (0, unit) for row in coefficients for c in row):
            from .cnf_palette_cyclic_profiles import CyclicChart, IncompleteLibrary
            supports = [[d for d, c in enumerate(row) if c] for row in coefficients]
            try:
                return CyclicChart(s, supports, mul, coordinates=(bases, trace_mask, conjugates))
            except IncompleteLibrary:
                pass
        return chart

    def __init__(self, maps, specs, bases, unit, trace_mask, conjugates, mul):
        self.s = s = len(bases)
        self.mul = mul
        self.unit = unit
        self.profiles = tuple(maps)
        self.specs = tuple(tuple(row) for row in specs)
        self.factors = self.profiles + (bases[1],)
        self.bases = bases
        self.trace_mask = trace_mask
        self.conjugates = conjugates
        self.trace_one = trace_mask & -trace_mask
        self.inverses = {unit: unit}
        self.triples = tuple(combinations(range(s), 3))
        self.index = {triple: i for i, triple in enumerate(self.triples)}
        self.routes = cubic.orbit_partition(s, ())
        self.orbits = []
        for a, b, period, _ in self.routes:
            self.orbits.append([self.index[tuple(sorted((r, (r+a) % s, (r+b) % s)))] for r in range(period)])
        edges, incident = self._edges()
        self.edge_count = len(edges)
        self._forest(edges, incident)
        self.codimension = sum(anchor is None for anchor in self.anchors)
        self.rank = 1 + s + comb(s, 2) + len(self.triples) - self.codimension
        self._projections = None

    def _multiply(self, a, b):
        if not a or not b:
            return 0
        if a == self.unit:
            return b
        if b == self.unit:
            return a
        return self.mul(a, b)

    def _cache_inverses(self, values):
        prefix = []
        product = self.unit
        for value in sorted(set(values).difference(self.inverses)):
            prefix.append((value, product))
            product = self._multiply(product, value)
        if prefix:
            inverse = cubic.inverse_field(product, self.s, self.mul, self.unit)
            for value, before in reversed(prefix):
                self.inverses[value] = self._multiply(before, inverse)
                inverse = self._multiply(inverse, value)

    def _edges(self):
        edges = []
        incident = [[] for _ in self.triples]
        s = self.s
        for slot, terms in enumerate(self.specs + (((1, self.unit),),)):
            coeffs = list(terms)
            for r in range(s):
                for j in range(1, s):
                    endpoints = []
                    for d, weight in coeffs:
                        if d != j:
                            triple = tuple(sorted((r, (r+d) % s, (r+j) % s)))
                            endpoints.append((self.index[triple], weight))
                    if not endpoints:
                        continue
                    u, a = endpoints[0]
                    v, b = endpoints[1] if len(endpoints) == 2 else (-1, 0)
                    edge_id = len(edges)
                    edges.append(((slot*s+r)*s+j, u, a, v, b))
                    incident[u].append(edge_id)
                    if v >= 0:
                        incident[v].append(edge_id)
                coeffs = [(d, self._multiply(c, c)) for d, c in coeffs]
        return edges, incident

    def _forest(self, edges, incident):
        self._cache_inverses(w for _, _, a, _, b in edges for w in (a, b) if w)
        self.owner = [-1] * len(incident)
        self.weights = [0] * len(incident)
        self.components = []
        self.tree = []
        for root in range(len(incident)):
            if self.owner[root] >= 0:
                continue
            component = len(self.components)
            vertices = [root]
            self.owner[root] = component
            self.weights[root] = self.unit
            for u in vertices:
                for edge_id in incident[u]:
                    column, x, a, y, b = edges[edge_id]
                    if u == y:
                        x, a, y, b = y, b, x, a
                    if y < 0 or self.owner[y] >= 0:
                        continue
                    inverse = self.inverses[b]
                    self.weights[y] = self._multiply(self._multiply(self.weights[x], a), inverse)
                    self.owner[y] = component
                    vertices.append(y)
                    self.tree.append((column, x, a, y, inverse))
            self.components.append(vertices)
        self.anchors = [None] * len(self.components)
        for column, u, a, v, b in edges:
            component = self.owner[u]
            if self.anchors[component] is not None:
                continue
            gain = self._multiply(self.weights[u], a)
            if v >= 0:
                gain ^= self._multiply(self.weights[v], b)
            if gain:
                self.anchors[component] = (column, u, a, v, b, gain)
        self._cache_inverses(anchor[-1] for anchor in self.anchors if anchor is not None)
        self.anchors = [None if anchor is None else (*anchor[:-1], self.inverses[anchor[-1]])
                        for anchor in self.anchors]

    def _spectrum(self, terms):
        values, low = cubic.cubic_spectrum(terms, self.s, self.mul, self.conjugates, self.routes)
        rhs = [0] * len(self.triples)
        for value, orbit in zip(values, self.orbits):
            for idx in orbit:
                rhs[idx] = value
                value = self._multiply(value, value)
        return rhs, low

    def _pair(self, rhs, vertices):
        value = 0
        for v in vertices:
            value ^= self._multiply(self.weights[v], rhs[v])
        return value

    def _projections_for_syndrome(self):
        """One subfield-sized result per orbit of balanced components, in physical bits."""
        if self._projections is not None:
            return self._projections
        s = self.s
        projections = []
        visited = set()
        free = {}
        for component, vertices in enumerate(self.components):
            if self.anchors[component] is not None or component in visited:
                continue
            root = vertices[0]
            idx = root
            period = 0
            while self.owner[idx] not in visited:
                visited.add(self.owner[idx])
                idx = self.index[tuple(sorted((x+1) % s for x in self.triples[idx]))]
                period += 1
            assert self.owner[idx] == component
            weight = self.weights[idx]
            key = period, weight
            if key not in free:
                if period == s:
                    free[key] = tuple(range(s))
                else:
                    # On the image, weight * h^(2^period) = h. Nonpivot input
                    # coordinates determine a vector in the kernel of this relation.
                    pivots = {}
                    bits = []
                    for j, v in enumerate(self.bases[period]):
                        v = self._multiply(weight, v) ^ (1 << j)
                        while v and v.bit_length()-1 in pivots:
                            v ^= pivots[v.bit_length()-1]
                        if v:
                            pivots[v.bit_length()-1] = v
                        else:
                            bits.append(j)
                    assert len(bits) == period
                    free[key] = tuple(bits)
            projections.append((component, free[key]))
        self._projections = projections
        return projections

    def syndrome(self, terms):
        """Pack exactly codimension bits. XOR the results when composing targets."""
        if not self.codimension:
            if any(m < 0 or m.bit_length() > self.s or m.bit_count() > 3 for m in terms):
                raise ValueError('expected cubic ANF in the supplied selector coordinates')
            return 0
        rhs, _ = self._spectrum(terms)
        return self._pack_rhs(rhs)

    def _pack_rhs(self, rhs):
        result = offset = 0
        for component, bits in self._projections_for_syndrome():
            value = self._pair(rhs, self.components[component])
            for bit in bits:
                result |= ((value >> bit) & 1) << offset
                offset += 1
        assert offset == self.codimension
        return result

    def _lifted_solution(self, rhs):
        values = [0] * (len(self.factors) * self.s**2)
        for vertices, anchor in zip(self.components, self.anchors):
            total = self._pair(rhs, vertices)
            if not total:
                continue
            if anchor is None:
                return None
            column, u, a, v, b, inverse = anchor
            value = self._multiply(total, inverse)
            values[column] = value
            rhs[u] ^= self._multiply(a, value)
            if v >= 0:
                rhs[v] ^= self._multiply(b, value)
        for column, parent, a, child, inverse in reversed(self.tree):
            value = self._multiply(rhs[child], inverse)
            values[column] = value
            rhs[parent] ^= self._multiply(a, value)
        return values

    def solve(self, terms):
        rhs, low = self._spectrum(terms)
        lifted = self._lifted_solution(rhs)
        if lifted is None:
            return None
        rows = self._physical_slopes(lifted)
        selector = cubic.match_selector(low, self.bases[0], self.factors, rows, self.trace_mask, self.mul)
        return dict(selector_terms=selector, right_slopes=rows)

    def _physical_slopes(self, lifted):
        s = self.s
        rows = []
        for slot in range(len(self.factors)):
            images = [0] * s
            for j in range(s):
                # Trace descent. Horner evaluation applies all inverse Frobenius powers
                # with one square per lifted block instead of a separate chain per value.
                value = 0
                start = slot*s*s+j
                for r in range(1, s):
                    value ^= self._multiply(self.trace_one, lifted[start+r*s])
                    value = self._multiply(value, value)
                value ^= self._multiply(self.trace_one, lifted[start])
                if value:
                    for i, x in enumerate(self.bases[j]):
                        images[i] ^= self._multiply(value, x)
            rows.append(images)
        return rows


def _scaled_add(target, source, scalar, mul):
    for key, value in source.items():
        updated = target.get(key, 0) ^ mul(scalar, value)
        if updated:
            target[key] = updated
        else:
            target.pop(key, None)


def reduced_mark_basis(coefficients, s, mul, unit):
    """Echelon basis modulo clean directions, tagged by original input slots."""
    pivots = {}
    for slot, coeffs in enumerate(coefficients):
        row = {d: coeffs[d] for d in range(2, s-1) if coeffs[d]}
        tag = {slot: unit}
        for p, (basis_row, basis_tag) in sorted(pivots.items()):
            if p in row:
                scalar = row[p]
                _scaled_add(row, basis_row, scalar, mul)
                _scaled_add(tag, basis_tag, scalar, mul)
        if not row:
            continue
        p = min(row)
        inverse = cubic.inverse_field(row[p], s, mul, unit)
        row = {i: mul(inverse, x) for i, x in row.items()}
        tag = {i: mul(inverse, x) for i, x in tag.items()}
        for old, old_tag in pivots.values():
            if p in old:
                scalar = old[p]
                _scaled_add(old, row, scalar, mul)
                _scaled_add(old_tag, tag, scalar, mul)
        pivots[p] = row, tag
    return pivots


class TransportedChart:
    """Recover sparse directions after mark mixing, keeping their map back to physical slopes."""

    @classmethod
    def recognize(cls, maps, coefficients, bases, unit, trace_mask, conjugates, mul, *, cyclic_executable=None):
        s = len(bases)
        pivots = reduced_mark_basis(coefficients, s, mul, unit)
        ordered = [pivots[p] for p in sorted(pivots)]
        has_border = any(len(row) > 2 for row, _ in ordered)
        if has_border:
            from .cnf_palette_profile_border import one_residual_basis
            bordered = one_residual_basis(pivots, s, mul, unit)
            if bordered is None:
                if cyclic_executable is not None:
                    from .cnf_palette_cyclic_minor import MinorChart
                    native = MinorChart.from_echelon(ordered, s, mul, unit, cyclic_executable,
                                                     (bases, trace_mask, conjugates))
                    if native is not None:
                        return cls(maps, coefficients, [tag for _, tag in ordered], native)
                return None
            ordered = bordered
        specs = [tuple(sorted(row.items())) for row, _ in ordered]
        reduced = []
        for terms in specs:
            images = [0] * s
            for d, scalar in terms:
                for j, x in enumerate(bases[d]):
                    images[j] ^= mul(scalar, x)
            reduced.append(tuple(images))
        if has_border:
            from .cnf_palette_profile_border import BorderedChart
            base = BinomialChart(reduced[:-1], specs[:-1], bases, unit, trace_mask, conjugates, mul)
            core = BorderedChart(base, reduced[-1], specs[-1])
        else:
            core = BinomialChart(reduced, specs, bases, unit, trace_mask, conjugates, mul)
        return cls(maps, coefficients, [tag for _, tag in ordered], core)

    def __init__(self, maps, coefficients, tags, core):
        self.profiles = maps
        self.clean = [(row[1], core.mul(row[-1], row[-1])) for row in coefficients]
        self.tags = tags
        self.core = core
        self.rank = core.rank
        self.codimension = core.codimension

    def syndrome(self, terms):
        return self.core.syndrome(terms)

    def solve(self, terms):
        terms = tuple(terms)
        fit = self.core.solve(terms)
        if fit is None:
            return None
        core = self.core
        s, mul = core.s, core.mul
        rows = [[0] * s for _ in self.profiles]
        for tag, reduced in zip(self.tags, fit['right_slopes']):
            for slot, scalar in tag.items():
                for j, x in enumerate(reduced):
                    rows[slot][j] ^= mul(scalar, x)
        spare = list(fit['right_slopes'][-1])
        for (square, root_squared), row in zip(self.clean, rows):
            for j, x in enumerate(row):
                if x:
                    spare[j] ^= mul(square, x) ^ mul(root_squared, mul(x, x))
        rows.append(spare)
        low = set()
        for term in terms:
            if term.bit_count() <= 2:
                low.symmetric_difference_update((term,))
        factors = self.profiles + (core.bases[1],)
        selector = cubic.match_selector(low, core.bases[0], factors, rows, core.trace_mask, mul)
        return dict(selector_terms=selector, right_slopes=rows)


def subfield_chart(s, mul):
    """Generate an optimal library among all fixed four-element-subfield-linear maps."""
    pairs = subfield_pairs(s)
    unit = cubic.field_unit(s, mul)
    bases = cubic.frobenius_basis(s, mul)
    trace_mask, conjugates = trace_coordinates(s, mul, unit)
    specs = [tuple((d, unit) for d in pair) for pair in pairs]
    maps = []
    for pair in pairs:
        row = list(bases[pair[0]])
        if len(pair) == 2:
            row = [a ^ b for a, b in zip(row, bases[pair[1]])]
        maps.append(tuple(row))
    return BinomialChart(maps, specs, bases, unit, trace_mask, conjugates, mul)


def subfield_codimension(s, degree):
    """Minimum codimension with arbitrarily many maps linear over F_(2^degree)."""
    if s < 4 or degree < 1 or s % degree:
        raise ValueError('the subfield degree must divide the selector width')
    if degree <= 2:
        return 0
    size = s // degree
    return comb(degree, 3) * size**3 - s * (degree-2) * size + s


def unit_profile_rank(s, powers):
    """Rank unit-coefficient binomials using only rotation orbits and integer shifts."""
    from math import gcd

    orbits = cubic.orbit_partition(s, ())
    index = {(a, b): i for i, (a, b, _, _) in enumerate(orbits)}
    graph = [[] for _ in orbits]
    anchored = set()
    edges = 0

    def endpoint(d, j):
        if not d or d == j:
            return None
        a, b = sorted((d, j))
        pair, shift = min((((a, b), 0), ((b-a, s-a), a), ((s-b, s+a-b), b)))
        return index[pair], shift

    for row in list(powers) + [(1,)]:
        row = tuple(row)
        if len(row) > 2 or any(d < 0 or d >= s for d in row):
            raise ValueError('expected zero, one or two Frobenius indices per profile')
        if len(row) == 2 and row[0] == row[1]:
            continue
        for j in range(1, s):
            ends = [point for d in row if (point := endpoint(d, j)) is not None]
            if len(ends) == 1:
                anchored.add(ends[0][0])
            elif len(ends) == 2:
                (u, a), (v, b) = ends
                graph[u].append((v, b-a))
                graph[v].append((u, a-b))
            edges += bool(ends)

    heights = {}
    codimension = 0
    components = 0
    for root in range(len(orbits)):
        if root in heights:
            continue
        vertices = [root]
        heights[root] = 0
        period = s
        has_anchor = False
        for u in vertices:
            has_anchor |= u in anchored
            period = gcd(period, orbits[u][2])
            for v, shift in graph[u]:
                height = heights[u] + shift
                if v in heights:
                    period = gcd(period, height-heights[v])
                else:
                    heights[v] = height % s
                    vertices.append(v)
        components += 1
        if not has_anchor:
            codimension += period
    return dict(rank=sum(comb(s, d) for d in range(4))-codimension, codimension=codimension,
                orbit_vertices=len(orbits), orbit_columns=edges, orbit_components=components)
