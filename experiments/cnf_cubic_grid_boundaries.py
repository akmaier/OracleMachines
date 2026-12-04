"""Count signed cubic grids by eliminating missing-edge vertices of degree at most two."""
from dataclasses import dataclass
from functools import cached_property

from .cnf_cubic_complete_grid import _zero_weights
from .cnf_cubic_grid_holes import _column_weight


@dataclass(frozen=True)
class Elimination:
    vertex: int
    boundary: tuple
    inputs: tuple
    edge_bits: int  # original later neighbors in the local label
    # Each branch selects one label in every input and applies the original edge weights.
    branches: tuple


def _program(rows, missing):
    """Choose a width-two elimination order, then compile the incoming table lookups."""
    original = {}
    for i, mask in enumerate(missing):
        while mask:
            bit = mask & -mask
            j = rows + bit.bit_length() - 1
            original.setdefault(i, set()).add(j)
            original.setdefault(j, set()).add(i)
            mask ^= bit
    return elimination_program(original)


def elimination_program(original):
    """Compile bounded-width messages on an integer-labeled simple graph."""
    graph = {v: ns.copy() for v, ns in original.items()}
    height = dict.fromkeys(graph, 0)
    order = []
    while graph:
        v = min(graph, key=lambda a: (len(graph[a]), height[a], a))
        ns = tuple(sorted(graph.pop(v)))
        if len(ns) > 2:
            return None
        order.append((v, ns))
        for a in ns:
            graph[a].remove(v)
            height[a] = max(height[a], height[v] + 1)
        if len(ns) == 2:
            a, b = ns
            graph[a].add(b)
            graph[b].add(a)

    rank = {v: i for i, (v, _) in enumerate(order)}
    pending = {v: [] for v in rank}
    steps, roots = [], []
    for i, (v, ns) in enumerate(order):
        inputs = tuple(pending[v])
        local = (v, *ns)
        read_bits = [tuple(local.index(a) for a in steps[j].boundary) for j in inputs]
        edge_bits = sum(1 << k for k, a in enumerate(local) if a in original[v])
        branches = []
        # A set bit represents a zero axis; bit zero belongs to the vertex being summed.
        for label in range(1 << len(local)):
            indices = tuple(sum(((label >> k) & 1) << p for p, k in enumerate(bits)) for bits in read_bits)
            both_zero = (edge_bits & label).bit_count() if label & 1 else 0
            branches.append((indices, (-3)**(edge_bits.bit_count() - both_zero)))
        steps.append(Elimination(v, ns, inputs, edge_bits, tuple(branches)))
        if ns:
            pending[min(ns, key=rank.get)].append(i)
        else:
            roots.append(i)
    return tuple(steps), tuple(roots)


def _convolve(left, right, limit):
    result = [0] * min(limit + 1, len(left) + len(right) - 1)
    for i, a in enumerate(left):
        for j in range(min(len(right), len(result) - i)):
            result[i + j] += a * right[j]
    return result


def _join(factors, limit):
    if not factors:
        return [1]
    result = factors[0]
    for factor in factors[1:]:
        result = _convolve(result, factor, limit)
    return result


def _triangle(k):
    return (k + 1) * (k + 2) // 2 if k >= 0 else 0


def _join_cost(degrees, limit):
    """Number of multiply-adds in exactly the truncated convolutions above."""
    taps = 0
    degree = 0
    for i, d in enumerate(degrees):
        if i:
            taps += (_triangle(limit) - _triangle(limit - degree - 1)
                     - _triangle(limit - d - 1) + _triangle(limit - degree - d - 2))
        degree += d
    return taps


def message_cost(steps, roots, marked, degrees, limit):
    """Price the coefficient operations and peak live table entries at one weight."""
    cost = peak = 0
    live = 0
    for j, step in enumerate(steps):
        child_degrees = [degrees[k] for k in step.inputs]
        before = degrees[j] - marked[j]
        labels = 1 << len(step.boundary)
        branch_cost = _join_cost(child_degrees, limit) + 1
        for shift in (0, int(marked[j])):
            if shift <= limit:
                cost += labels * (branch_cost + min(before, limit - shift) + 1)
        live += labels * (min(limit, degrees[j]) + 1)
        peak = max(peak, live)
        live -= sum((1 << len(steps[k].boundary)) * (min(limit, degrees[k]) + 1)
                    for k in step.inputs)
    cost += _join_cost([degrees[k] for k in roots], limit)
    return cost, peak


def message_polynomial(steps, roots, marked, degrees, limit, reverse, scale):
    """Sum marked assignments using local weights on the compiled branches."""
    live = {}
    for j, step in enumerate(steps):
        incoming = [live.pop(k) for k in step.inputs]
        length = min(limit, degrees[j]) + 1
        table = [[0] * length for _ in range(1 << len(step.boundary))]
        for label, (indices, edge_weight) in enumerate(step.branches):
            zero = label & 1
            shift = int(marked[j] and zero != reverse)
            if shift > limit:
                continue
            weight = scale(j, label, edge_weight)
            factors = [block[k] for block, k in zip(incoming, indices)]
            polynomial = _join(factors, limit)
            out = table[label >> 1]
            for k in range(min(len(polynomial), length - shift)):
                out[k + shift] += weight * polynomial[k]
        live[j] = table
    return _join([live[k][0] for k in roots], limit)


@dataclass(frozen=True)
class BoundaryGridPlan:
    route = "grid_boundary_weights"
    outer: int
    inner: int
    holes: int
    steps: tuple
    roots: tuple
    is_outer: tuple
    signs: tuple
    free_outer: int
    free_outer_negatives: int
    free_inner: int
    free_inner_negatives: int
    common: int  # sum of the common-one channel
    degrees: tuple  # outer vertices already absorbed into each output

    @cached_property
    def metrics(self):
        """Return coefficient work and the peak number of entries in live message tables."""
        cost = self.outer + 1 + self.free_outer + 1 + 2  # powers, free weights, both final channels
        peak = 0
        for zeros in range(self.outer + 1):
            limit = min(zeros, self.outer - zeros)
            work, live_peak = message_cost(self.steps, self.roots, self.is_outer, self.degrees, limit)
            cost += work
            peak = max(peak, live_peak)
            active = self.outer - self.free_outer
            cost += 2 + min(active, limit) - max(0, limit - self.free_outer) + 1
        return cost, peak

    @property
    def states(self):
        return self.metrics[0]

    def bias(self):
        weights = _zero_weights(self.free_outer, self.free_outer_negatives)
        scalar, power = 0, 1
        for zeros in range(self.outer + 1):
            reverse = 2 * zeros > self.outer
            limit = min(zeros, self.outer - zeros)

            def scale(j, label, edge_weight):
                if not label & 1:
                    return edge_weight * self.signs[j]
                return edge_weight if self.is_outer[j] else edge_weight * power

            result = message_polynomial(self.steps, self.roots, self.is_outer, self.degrees, limit, reverse, scale)
            subtotal = 0
            for k in range(max(0, limit - self.free_outer), len(result)):
                free_marked = limit - k
                free_zeros = self.free_outer - free_marked if reverse else free_marked
                subtotal += result[k] * weights[free_zeros]
            scalar += _column_weight(power, self.free_inner, self.free_inner_negatives) * subtotal
            power *= -3
        scalar, remainder = divmod(scalar, (-3)**self.holes)
        assert remainder == 0
        bias, remainder = divmod((-2)**(self.outer * self.inner - self.holes) * (scalar + self.common),
                                 1 << (1 + self.outer + self.inner))
        assert remainder == 0
        return bias


def boundary_grid_plan(rows, columns, twist, missing):
    """Return a priced plan if eliminating at most two neighbors exhausts the missing graph."""
    program = _program(rows, missing)
    if program is None:
        return None
    steps, roots = program
    signs = tuple(1 - 2 * ((twist >> (1 + step.vertex)) & 1) for step in steps)
    common = 0 if twist >> 1 else (1 - 2 * (twist & 1)) << (rows + columns)
    holes = sum(mask.bit_count() for mask in missing)
    vertices = sum(1 << step.vertex for step in steps)
    row_mask = (1 << rows) - 1
    free_phase = (twist >> 1) & ~vertices
    row_axis = (rows, rows - (vertices & row_mask).bit_count(), (free_phase & row_mask).bit_count())
    col_axis = (columns, columns - (vertices >> rows).bit_count(), (free_phase >> rows).bit_count())
    plans = []
    for transpose in (False, True):
        outer, free_outer, outer_odd = col_axis if transpose else row_axis
        inner, free_inner, inner_odd = row_axis if transpose else col_axis
        is_outer = tuple((step.vertex < rows) != transpose for step in steps)
        degrees = []
        for step, marked in zip(steps, is_outer):
            degrees.append(marked + sum(degrees[k] for k in step.inputs))
        plans.append(BoundaryGridPlan(outer, inner, holes, steps, roots, is_outer, signs, free_outer,
                                      outer_odd, free_inner, inner_odd, common, tuple(degrees)))
    return min(plans, key=lambda plan: plan.states)
