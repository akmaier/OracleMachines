"""Signed grid weights when the missing cells are vertex-disjoint complete rectangles."""
from collections import Counter
from dataclasses import dataclass
from math import prod

from .cnf_cubic_complete_grid import _zero_weights


def _column_weight(power, size, negatives):
    return (power + 1)**(size - negatives) * (power - 1)**negatives


def _sum_taps(orders, degree):
    """Sum min(k, degree) over k = 1 through orders."""
    clipped = min(orders, degree)
    return clipped * (clipped + 1) // 2 + (orders - clipped) * degree


@dataclass(frozen=True)
class HoleGridPlan:
    route = "grid_hole_weights"
    outer: int
    inner: int
    # Each entry is (outer size, outer negative signs, inner size, inner negative signs, copies).
    types: tuple
    free_inner: int
    free_negatives: int
    common_sign: int
    nontrivial_axis_phase: bool

    def _orders(self):
        largest = max(d for d, *_ in self.types)
        for zeros in range(self.outer + 1):
            # Reversal needs a nonzero leading coefficient when division is used.
            reverse = zeros == self.outer or (zeros > largest and self.outer - zeros < zeros)
            yield zeros, self.outer - zeros if reverse else zeros, reverse

    @property
    def states(self):
        total = self.outer + 1 + sum(d + 1 for d, *_ in self.types) + 1
        for _, order, _ in self._orders():
            total += 2 + order  # free-column factor, channel accumulation, derivative coefficients
            for d, *_ in self.types:
                total += min(d, order) + 2  # local coefficients and initial product
                if order:
                    total += order + _sum_taps(order - 1, d) + _sum_taps(order, d)
        return total

    def bias(self):
        weights = [_zero_weights(d, neg) for d, neg, *_ in self.types]
        powers = [1]
        for _ in range(self.outer):
            powers.append(-3 * powers[-1])
        scalar = 0
        for zeros, order, reverse in self._orders():
            factors = []
            for (d, _, n, neg, copies), outer_weights in zip(self.types, weights):
                coefficients = []
                for j in range(min(d, order) + 1):
                    k = d - j if reverse else j
                    coefficients.append(outer_weights[k] * _column_weight(powers[zeros - k], n, neg))
                factors.append((coefficients, copies))
            free = _column_weight(powers[zeros], self.free_inner, self.free_negatives)
            scalar += free * _product_coefficient(factors, order)
        if not self.nontrivial_axis_phase:
            scalar += self.common_sign << (self.outer + self.inner)
        holes = sum(d*n*copies for d, _, n, _, copies in self.types)
        occupied = self.outer * self.inner - holes
        bias, remainder = divmod((-2)**occupied * scalar, 1 << (1 + self.outer + self.inner))
        assert remainder == 0
        return bias


def _product_coefficient(factors, order):
    """Coefficient of a product F of powers, using F' = sum m P' (F/P)."""
    value = prod(p[0]**copies for p, copies in factors)
    # Each quotient needs only its most recent degree(P) coefficients.
    quotients = [[0] * (len(p) - 1) for p, _ in factors]
    for k in range(order):
        derivative = 0
        for (p, copies), history in zip(factors, quotients):
            degree = len(p) - 1
            if degree:
                residual = value - sum(p[j] * history[(k - j) % degree]
                                       for j in range(1, min(degree, k) + 1))
                history[k % degree] = residual // p[0]
                derivative += copies * sum(j * p[j] * history[(k + 1 - j) % degree]
                                           for j in range(1, min(degree, k + 1) + 1))
        value = derivative // (k + 1)
    return value


def hole_grid_plan(rows, columns, twist, holes):
    """Price both choices of outer axis. Repeated signed rectangle types share a factor."""
    row_phase = (twist >> 1) & ((1 << rows) - 1)
    col_phase = twist >> (rows + 1)

    def orient(outer, inner, outer_phase, inner_phase, rectangles):
        types = Counter()
        free_outer = (1 << outer) - 1
        free_inner = (1 << inner) - 1
        for left, right in rectangles:
            free_outer ^= left
            free_inner ^= right
            types[left.bit_count(), (left & outer_phase).bit_count(),
                  right.bit_count(), (right & inner_phase).bit_count()] += 1
        for neg, mask in ((0, free_outer & ~outer_phase), (1, free_outer & outer_phase)):
            if mask:
                types[1, neg, 0, 0] += mask.bit_count()
        return HoleGridPlan(outer, inner, tuple(sorted((*key, m) for key, m in types.items())),
                            free_inner.bit_count(), (free_inner & inner_phase).bit_count(),
                            1 - 2 * (twist & 1), bool(twist >> 1))

    first = orient(rows, columns, row_phase, col_phase, holes)
    second = orient(columns, rows, col_phase, row_phase, ((right, left) for left, right in holes))
    return min((first, second), key=lambda plan: plan.states)
