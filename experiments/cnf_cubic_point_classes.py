"""Count a signed complete-pair chart by the weights of interchangeable points."""
from dataclasses import dataclass
from itertools import product
from math import comb, prod

from .cnf_cubic_complete_grid import _zero_weights


def signed_neighbors(k, pairs, pair_phase):
    neighbors = [0] * k
    sign_bytes = pair_phase.to_bytes((len(pairs)+7)//8, "little")
    for j, pair in enumerate(pairs):
        if sign_bytes[j//8] & (1 << (j % 8)):
            u = pair & -pair
            v = pair ^ u
            neighbors[u.bit_length()-1] |= v
            neighbors[v.bit_length()-1] |= u
    return neighbors


def pair_powers(k, background):
    # The two leading units serve unattainable endpoint counts at i = 0,1.
    regular, flipped = [1, 1], [1, 1]
    power = 1
    for _ in range(k + 1):
        regular.append(power + background)
        flipped.append(power - background)
        power *= -3
    return regular, flipped


def pair_term(k, i, exceptions, one, two, term, regular, flipped):
    exceptional = (exceptions - two - one, one, two)
    classes = (comb(k-i, 2), i*(k-i), comb(i, 2))
    for d, (n, e) in enumerate(zip(classes, exceptional)):
        term *= regular[i-d+2]**(n-e)
        term *= flipped[i-d+2]**e
    return term


def normalized_pair_bias(k, scalar, common):
    pairs = comb(k, 2)
    bias, remainder = divmod((-2)**(pairs * (k-2)) * (scalar + common), 1 << (1+k+pairs))
    assert remainder == 0
    return bias


def twin_classes(neighbors):
    """Return the maximal classes whose transpositions preserve the signed edges."""
    opened, closed = {}, {}
    for vertex, row in enumerate(neighbors):
        bit = 1 << vertex
        opened[row] = opened.get(row, 0) | bit
        closed[row | bit] = closed.get(row | bit, 0) | bit
    groups = []
    remaining = (1 << len(neighbors)) - 1
    while remaining:
        bit = remaining & -remaining
        row = neighbors[bit.bit_length() - 1]
        group = opened[row] | closed[row | bit]
        groups.append(group)
        remaining ^= group
    return tuple(groups)


@dataclass(frozen=True)
class PointClassPlan:
    route = "point_class_weights"
    points: int
    groups: tuple
    supports: tuple
    degrees: tuple
    interiors: tuple
    crossings: tuple
    exceptions: int
    background: int
    common: int

    @property
    def profiles(self):
        return prod(map(len, self.supports))

    @property
    def states(self):
        k, t = self.points, len(self.groups)
        # One coefficient per class weight, three power-table operations per weight.
        setup = (k + t) + 3*(k + 1) + 2
        per_profile = 3*t + len(self.interiors) + len(self.crossings) + 15
        return setup + self.profiles * per_profile

    def bias(self):
        k = self.points
        regular, flipped = pair_powers(k, self.background)
        scalar = 0
        for profile in product(*self.supports):
            zeros = [z for z, _ in profile]
            i = sum(zeros)
            term = prod(weight for _, weight in profile)
            degree_sum = sum(z*d for z, d in zip(zeros, self.degrees))
            two = sum(comb(zeros[a], 2) for a in self.interiors)
            two += sum(zeros[a]*zeros[b] for a, b in self.crossings)
            one = degree_sum - 2*two
            term = pair_term(k, i, self.exceptions, one, two, term, regular, flipped)
            scalar += term
        return normalized_pair_bias(k, scalar, self.common)


def point_class_plan(k, point_phase, pairs, pair_phase, common, *, neighbors=None):
    """Compile the quotient of a verified pair-incidence chart without labeled classes."""
    neighbors = signed_neighbors(k, pairs, pair_phase) if neighbors is None else neighbors
    groups = twin_classes(neighbors)
    reps = [group & -group for group in groups]
    rows = [neighbors[rep.bit_length()-1] for rep in reps]
    inside = [[], []]
    across = [[], []]
    degrees, supports = [], []
    for a, (group, row) in enumerate(zip(groups, rows)):
        size = group.bit_count()
        degrees.append(row.bit_count())
        if size > 1:
            inside[bool(row & group)].append(a)
        for b in range(a):
            across[bool(row & reps[b])].append((a, b))
        weights = _zero_weights(size, (group & point_phase).bit_count())
        supports.append(tuple((z, w) for z, w in enumerate(weights) if w))
    # Count the sign that uses fewer quotient cells, including monochromatic interiors.
    exception_bit = min((1, 0), key=lambda bit: len(inside[bit]) + len(across[bit]))
    exceptions = pair_phase.bit_count()
    if exception_bit == 0:
        degrees = [k-1-degree for degree in degrees]
        exceptions = len(pairs) - exceptions
    return PointClassPlan(k, groups, tuple(supports), tuple(degrees), tuple(inside[exception_bit]),
                          tuple(across[exception_bit]), exceptions, 1 if exception_bit else -1, common)
