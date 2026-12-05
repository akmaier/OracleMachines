"""Recover signed complete-pair grids and price their verified counting plans."""
from collections import Counter
from dataclasses import dataclass
from functools import cached_property
from math import comb, prod

from .cnf_cubic_complete_grid import _zero_weights
from .cnf_cubic_point_classes import point_class_plan, signed_neighbors
from .cnf_cubic_matched_pairs import matched_pair_plan
from .cnf_cubic_cross_components import component_charts, cross_component_plan
from .cnf_cubic_periodic_cycles import periodic_cycle_plan
from .cnf_cubic_grid_boundaries import elimination_program, message_cost, message_polynomial


def pair_incidence(rows, columns, twist, missing):
    """Recover one signed point pair per vertex of the opposite shore."""
    if min(rows, columns) < 4 or max(rows, columns) != comb(min(rows, columns), 2):
        return None
    if (len(missing) != rows or twist < 0 or twist.bit_length() > 1 + rows + columns
            or any(mask < 0 or mask.bit_length() > columns for mask in missing)):
        return None
    row_phase = (twist >> 1) & ((1 << rows) - 1)
    col_phase = twist >> (rows + 1)
    if rows > columns:
        points, phase, pairs, pair_phase = columns, col_phase, missing, row_phase
    else:
        points, phase, pair_phase = rows, row_phase, col_phase
        pairs = [0] * columns
        for i, mask in enumerate(missing):
            while mask:
                bit = mask & -mask
                pairs[bit.bit_length() - 1] |= 1 << i
                mask ^= bit
    if any(pair.bit_count() != 2 for pair in pairs) or len(set(pairs)) != len(pairs):
        return None
    return points, phase, pairs, pair_phase


def _pair_classes(k, zeros):
    return comb(k - zeros, 2), zeros * (k - zeros), comb(zeros, 2)


def _singular_profiles(k, phase, edges, graph):
    """Only assignments covering all pairs of the zero background factor can survive."""
    profiles = [Counter() for _ in range(3)]
    m = len(edges)
    all_sign = (-1)**phase.bit_count()
    if m == comb(k, 2):
        profiles[0][m, 0, 0] = all_sign
    for v in range(k):
        if len(graph.get(v, ())) == k - 1:
            profiles[1][m - k + 1, k - 1, 0] += all_sign * (1 - 2*((phase >> v) & 1))
    for a, b in edges:
        crossing = len(graph[a]) + len(graph[b]) - 2
        sign = all_sign * (1 - 2*(((phase >> a) ^ (phase >> b)) & 1))
        profiles[2][m - crossing - 1, crossing, 1] += sign
    return tuple(tuple(histogram.items()) for histogram in profiles)


@dataclass(frozen=True)
class PairSignPlan:
    route = "pair_sign_weights"
    points: int
    background: int
    exceptions: int
    steps: tuple
    roots: tuple
    marked: tuple
    degrees: tuple
    point_signs: tuple
    patterns: tuple
    branch_patterns: tuple
    free: int
    free_negative: int
    singular: tuple
    common: int

    @cached_property
    def metrics(self):
        k, m = self.points, self.exceptions
        cost = (k + 1) + (self.free + 1) + 2
        if self.singular:
            cost += 1 + k + m
        peak = 0
        for i in range(k + 1):
            classes = sum(n > 0 for n in _pair_classes(k, i))
            cost += classes
            if not m:
                cost += classes + 1
            elif self.singular and i < 3:
                cost += len(self.singular[i]) * (2*classes + 1)
            else:
                limit = min(i, k-i)
                work, memory = message_cost(self.steps, self.roots, self.marked, self.degrees, limit)
                peak = max(peak, memory)
                taps = min(k-self.free, limit) - max(0, limit-self.free) + 1
                cost += work + 3*classes + sum(map(len, self.patterns)) + taps + 3
        return cost, peak

    @property
    def states(self):
        return self.metrics[0]

    def bias(self):
        k, m = self.points, self.exceptions
        powers = [1]
        for _ in range(k):
            powers.append(-3 * powers[-1])
        free_counts = _zero_weights(self.free, self.free_negative)
        scalar = 0
        for i in range(k + 1):
            counts = _pair_classes(k, i)
            valid = [d for d, n in enumerate(counts) if n]
            base = [powers[i-d] + self.background if n else 1 for d, n in enumerate(counts)]
            if not m:
                scalar += free_counts[i] * prod(base[d]**counts[d] for d in valid)
                continue
            flipped = [powers[i-d] - self.background if n else 1 for d, n in enumerate(counts)]
            if self.singular and i < 3:
                for exceptions, sign in self.singular[i]:
                    scalar += sign * prod(base[d]**(counts[d]-exceptions[d]) * flipped[d]**exceptions[d]
                                          for d in valid)
                continue

            # Clearing the same integer denominator on every exception keeps messages integral.
            background_weight = prod(base[d]**counts[d] for d in valid)
            denominator = prod(base[d] for d in valid)
            ratios = [flipped[d] * (denominator // base[d]) if n else 0 for d, n in enumerate(counts)]
            weights = [prod(ratios[d] for d in pattern) for pattern in self.patterns]

            def scale(j, label, _edge_weight):
                weight = weights[self.branch_patterns[j][label]]
                return weight if label & 1 else self.point_signs[j] * weight

            reverse = 2*i > k
            limit = min(i, k-i)
            polynomial = message_polynomial(self.steps, self.roots, self.marked, self.degrees, limit, reverse, scale)
            subtotal = 0
            for j in range(max(0, limit-self.free), len(polynomial)):
                free_marked = limit - j
                free_zeros = self.free - free_marked if reverse else free_marked
                subtotal += polynomial[j] * free_counts[free_zeros]
            contribution, remainder = divmod(background_weight * subtotal, denominator**m)
            assert remainder == 0
            scalar += contribution
        pairs = comb(k, 2)
        bias, remainder = divmod((-2)**(pairs * (k-2)) * (scalar + self.common), 1 << (1+k+pairs))
        assert remainder == 0
        return bias


def _exception_plan(k, phase, background, edges, common):
    graph = {}
    for a, b in edges:
        graph.setdefault(a, set()).add(b)
        graph.setdefault(b, set()).add(a)
    program = elimination_program(graph)
    if program is None:
        return None
    steps, roots = program
    degrees, branch_patterns, patterns = [], [], {}
    for step in steps:
        degrees.append(1 + sum(degrees[j] for j in step.inputs))
        lookups = []
        for label in range(len(step.branches)):
            zeros = label & 1
            other_zeros = (step.edge_bits & label).bit_count()
            pattern = (zeros,) * (step.edge_bits.bit_count() - other_zeros) + (zeros + 1,) * other_zeros
            lookups.append(patterns.setdefault(pattern, len(patterns)))
        branch_patterns.append(tuple(lookups))
    active = sum(1 << v for v in graph)
    singular = _singular_profiles(k, phase, edges, graph) if edges and background < 0 else ()
    return PairSignPlan(k, background, len(edges), steps, roots, (True,)*len(steps), tuple(degrees),
                        tuple(1 - 2*((phase >> s.vertex) & 1) for s in steps), tuple(patterns),
                        tuple(branch_patterns), k-len(graph), (phase & ~active).bit_count(), singular, common)


def pair_sign_plan(rows, columns, twist, missing, *, point_classes=False, matched_pairs=False,
                   cross_components=False, periodic_cycles=False, two_mark_cycles=False, shore_orbits=False,
                   cycle_windows=False, cycle_intervals=False, split_intervals=False, half_squares=False, cycle_cuts=False, run_powers=False,
                   tile_words=False, nested_tiles=False, edited_tiles=False, compile_limit=None):
    """Compare exception width, interchangeable points, matched pairs and cross components."""
    chart = pair_incidence(rows, columns, twist, missing)
    if chart is None:
        return None
    k, point_phase, pairs, pair_phase = chart
    common = 0 if twist >> 1 else (1 - 2*(twist & 1)) << (rows + columns)
    plans = []
    for background in (1, -1):
        exception_mask = pair_phase if background == 1 else pair_phase ^ ((1 << len(pairs)) - 1)
        # A width-two graph can delete at most two later edges per vertex, then one, then zero.
        if exception_mask.bit_count() > 2*k - 3:
            continue
        edges = []
        while exception_mask:
            bit = exception_mask & -exception_mask
            pair = pairs[bit.bit_length() - 1]
            edges.append(((pair & -pair).bit_length() - 1, pair.bit_length() - 1))
            exception_mask ^= bit
        plan = _exception_plan(k, point_phase, background, edges, common)
        if plan is not None:
            plans.append(plan)
    if point_classes or matched_pairs or cross_components:
        neighbors = signed_neighbors(k, pairs, pair_phase)
        if point_classes:
            plans.append(point_class_plan(k, point_phase, pairs, pair_phase, common, neighbors=neighbors))
        if matched_pairs:
            matching = matched_pair_plan(neighbors, point_phase, common)
            if matching is not None:
                plans.append(matching)
        if cross_components:
            limit = min((p.states for p in plans), default=compile_limit)
            if compile_limit is not None:
                limit = min(compile_limit, limit)
            charts = component_charts(neighbors, point_phase)
            periodic = None
            if periodic_cycles:
                periodic = periodic_cycle_plan(neighbors, point_phase, common, compile_limit=limit, charts=charts,
                                               two_mark_cycles=two_mark_cycles, shore_orbits=shore_orbits,
                                               cycle_windows=cycle_windows, cycle_intervals=cycle_intervals,
                                               split_intervals=split_intervals, half_squares=half_squares, cycle_cuts=cycle_cuts,
                                               run_powers=run_powers, tile_words=tile_words, nested_tiles=nested_tiles, edited_tiles=edited_tiles)
                if periodic is not None:
                    plans.append(periodic)
            # Once the repeat is affordable and beats the incumbent, its exact
            # answer needs no speculative compilation of the full sequential walk.
            if periodic is None or compile_limit is None or periodic.states > limit:
                if periodic is not None:
                    limit = periodic.states if limit is None else min(limit, periodic.states)
                components = cross_component_plan(neighbors, point_phase, common, compile_limit=limit, charts=charts)
                if components is not None:
                    plans.append(components)
    return min(plans, key=lambda p: p.states, default=None)
