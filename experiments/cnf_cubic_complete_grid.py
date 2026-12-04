"""Verified grid charts and signed counts for complete grids of cubic factors."""
from dataclasses import dataclass

from .cnf_palette_cyclic_minor import binary_basis


@dataclass(frozen=True)
class GridPlan:
    route = "grid_weights"
    rows: int
    columns: int
    twist: int

    @property
    def states(self):
        r, c = self.rows, self.columns
        coefficients = (r + 1) + (c + 1)
        weight_pairs = (r + 1) * (c + 1)
        outer_sums = min(r, c) + 1
        return coefficients + weight_pairs + outer_sums + 1

    def bias(self):
        r, c = self.rows, self.columns
        row_bits = (self.twist >> 1) & ((1 << r) - 1)
        outer = _zero_weights(r, row_bits.bit_count())
        inner = _zero_weights(c, (self.twist >> (1 + r)).bit_count())
        if r > c:
            outer, inner = inner, outer
        scalar = 0
        x = 1
        for weight in outer:
            at_x = 0
            for coeff in reversed(inner):
                at_x = at_x * x + coeff
            scalar += weight * at_x
            x *= -3
        if self.twist >> 1 == 0:
            scalar += (1 - 2 * (self.twist & 1)) << (r + c)
        bias, remainder = divmod((-2)**(r * c) * scalar, 1 << (r + c + 1))
        assert remainder == 0
        return bias


def _zero_weights(size, negatives):
    """Signed number of assignments with each possible number of zero bits."""
    # P(z) = product(z + sign). Its logarithmic derivative gives the recurrence.
    imbalance = size - 2 * negatives
    previous = 0
    counts = [(-1)**negatives]
    for k in range(size):
        current = counts[-1]
        counts.append((imbalance * current - (size - k + 1) * previous) // (k + 1))
        previous = current
    return counts


def grid_axes(spaces, choices, dimension):
    """Return the two sizes and character basis for a complete grid."""
    chart = grid_chart(spaces, choices, dimension, allow_holes=False)
    return chart[:3] if chart is not None else None


def grid_chart(spaces, choices, dimension, allow_holes):
    """Verify distinct cells and independent axes, returning the disjoint missing rectangles."""
    chart = grid_incidence(spaces, choices, dimension, allow_holes)
    if chart is None:
        return None
    r, c, basis, missing = chart
    rectangles = rectangular_holes(missing)
    return (r, c, basis, rectangles) if rectangles is not None else None


def grid_incidence(spaces, choices, dimension, allow_holes):
    """Recover the two shores and all absent cells in a certified character chart."""
    if choices.status != "resolved" or len(choices.alternatives) != 1 or choices.cover_count != 2:
        return None
    left, right = choices.alternatives[0]
    r, c = len(left), len(right)
    if min(r, c) < 2 or 1 + r + c != dimension or r * c < len(spaces):
        return None
    if r * c != len(spaces) and not allow_holes:
        return None
    common = set(spaces[0])
    for space in spaces[1:]:
        common.intersection_update(space)
    if len(common) != 1:
        return None
    u = common.pop()
    axes = [u]
    labels = [[] for _ in spaces]
    for groups in (left, right):
        for i, group in enumerate(groups):
            plane = set(spaces[group[0]])
            for j in group:
                plane.intersection_update(spaces[j])
                labels[j].append(i)
            if len(plane) != 3 or u not in plane:
                return None
            axes.append(min(plane - {u}))
    basis = binary_basis(axes)
    if len(basis) != dimension or len(set(map(tuple, labels))) != len(labels):
        return None
    # Every block contains u and both incident representatives. Independence and
    # the three-factor limit make these its entire response space.
    if r * c == len(spaces):
        return r, c, basis, ()
    missing = [(1 << c) - 1] * r
    for i, j in labels:
        missing[i] ^= 1 << j
    return r, c, basis, tuple(missing)


def rectangular_holes(missing):
    by_columns = {}
    used = 0
    for i, columns in enumerate(missing):
        if not columns:
            continue
        if columns not in by_columns:
            if columns & used:
                return None
            used |= columns
            by_columns[columns] = 0
        by_columns[columns] |= 1 << i
    return tuple((rows, columns) for columns, rows in by_columns.items())
