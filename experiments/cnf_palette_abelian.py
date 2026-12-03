"""Recognize finite abelian zero-sum laws in anonymous NAE scopes."""
from dataclasses import dataclass, field
from math import prod

from . import cnf_palette_generators as shared

indexed = shared.indexed


def sumset_point(law, colors, meter):
    """Fold left to right. A monochromatic scope exists iff a color reaches the identity."""
    m = law.order
    with indexed.workspace(meter):
        meter.reserve(16*m + 12)
        for color in indexed.DIGITS:
            reached = {0}
            for start in range(0, len(colors), m):
                following = set()
                for residue in range(m):
                    meter.visit('read_group_color', 3)
                    if colors[start + residue] != color:
                        continue
                    if len(reached) == m:
                        following = reached
                        break
                    meter.visit('translate_group_sums', (5 + law.add_cost) * len(reached))
                    for value in reached:
                        following.add(law.add(value, residue))
                    if len(following) == m:
                        break
                reached = following
                if not reached:
                    break
            if 0 in reached:
                return False
    return True


@dataclass(frozen=True)
class GroupTable:
    plus: tuple

    @property
    def order(self):
        return len(self.plus)

    @property
    def words(self):
        return 6 + self.order * (4 + self.order)

    add_cost = 2
    point = sumset_point

    def add(self, x, y):
        return self.plus[x][y]


@dataclass(frozen=True)
class AbelianTable(GroupTable):
    """Cayley table additionally certified to commute."""


@dataclass(frozen=True)
class AbelianCoordinates:
    # Each name's position within its shore encodes its mixed-radix digits.
    radices: tuple
    order: int = field(init=False)
    high_bits: int = field(init=False)
    low_bits: int = field(init=False)

    def __post_init__(self):
        order = prod(self.radices)
        high = 0
        if all(n & (n-1) == 0 for n in self.radices):
            place = 1
            for n in self.radices:
                place *= n
                high |= place >> 1
        object.__setattr__(self, 'order', order)
        object.__setattr__(self, 'high_bits', high)
        object.__setattr__(self, 'low_bits', (order-1) ^ high if high else 0)

    @property
    def words(self):
        return 8 + len(self.radices) + 2*((self.high_bits.bit_length()+63)//64)

    @property
    def add_cost(self):
        if self.high_bits:
            return 6*((self.high_bits.bit_length()+63)//64)
        return 8 * len(self.radices) + 1

    point = sumset_point

    def add(self, x, y):
        if self.high_bits:
            # Clearing the top bit in each digit prevents carries into adjacent digits.
            low_sum = (x & self.low_bits) + (y & self.low_bits)
            return low_sum ^ ((x ^ y) & self.high_bits)
        total, place = 0, 1
        for n in self.radices:
            x, a = divmod(x, n)
            y, b = divmod(y, n)
            total += ((a+b) % n) * place
            place *= n
        return total


def coordinate_basis(plus, meter):
    """Add a longest cyclic subgroup disjoint from the subgroup already spanned."""
    m = len(plus)
    meter.reserve(m*m + 16*m + 16)
    cycles = []
    for g in range(1, m):
        powers = [0]
        x = g
        # The checked symmetric Latin table makes translation by g a permutation.
        while x != 0:
            meter.visit('enumerate_group_powers', 5)
            powers.append(x)
            x = plus[x][g]
        cycles.append(powers)
    meter.visit('order_group_generators', (3+m.bit_length())*m)
    order = [0]
    span = {0}
    radices = []
    for cycle in sorted(cycles, key=len, reverse=True):
        meter.visit('test_cyclic_intersection', 4*len(cycle))
        if any(cycle[i] in span for i in range(1, len(cycle))):
            continue
        length = len(order) * len(cycle)
        if length > m:
            return None
        meter.visit('extend_group_basis', 8*length)
        order = [plus[h][power] for power in cycle for h in order]
        span = set(order)
        if len(span) != length:
            return None
        radices.append(len(cycle))
        if length == m:
            return AbelianCoordinates(tuple(radices)), order
    return None


def normalized_plane(frame, meter):
    """Express a two-input slice on one common alphabet, with the baseline at zero."""
    shores, output, base, origin, lines = frame
    arity = len(shores)
    symbols = [origin] + [v for v in shores[-1] if v != origin]
    m = len(symbols)
    meter.reserve(m*m + 24*m + 8*m*arity + 24)
    meter.visit('index_group_plane', (3*arity+12)*m)
    index = {v: i for i, v in enumerate(symbols)}
    left, right = [{y: x for x, y in line.items()} for line in lines[:2]]
    base = list(base)
    plus = []
    for x in symbols:
        base[0] = left[x]
        row = []
        meter.visit('read_group_plane', (7 + 2*arity)*m)
        for y in symbols:
            base[1] = right[y]
            row.append(index[output[tuple(base)]])
        if len(set(row)) != m:
            return None
        plus.append(tuple(row))
    return symbols, index, plus


def associative(table, meter):
    m = len(table)
    for i in range(m):
        for j in range(m):
            meter.visit('verify_group_associativity', 6*m)
            if any(table[table[i][j]][k] != table[i][table[j][k]] for k in range(m)):
                return False
    return True


def recover(scopes, arity, meter, *, full_table=False):
    """Recover a law on one output alphabet, then certify it on every observed row."""
    with indexed.workspace(meter):
        frame = shared.transversal_lines(scopes, arity, meter)
        if frame is None:
            return None
        shores, _, _, _, lines = frame
        plane = normalized_plane(frame, meter)
        if plane is None:
            return None
        symbols, index, plus = plane
        m = len(symbols)
        meter.visit('verify_commutative_loop', 6*m*m + 4*m)
        if any(plus[0][i] != i or any(plus[i][j] != plus[j][i] for j in range(i)) for i in range(m)):
            return None
        if full_table:
            if not associative(plus, meter):
                return None
            law, order = AbelianTable(tuple(plus)), range(m)
        else:
            result = coordinate_basis(plus, meter)
            if result is None:
                return None
            law, order = result

        # The proposed coordinates themselves define an abelian group. Verifying
        # the full relation below also certifies the plane, even for a nonassociative input.
        code = {symbol: rank for rank, symbol in enumerate(order)}
        values = {x: code[index[y]] for line in lines for x, y in line.items()}
        for i, y in enumerate(symbols):
            meter.visit('bind_group_inverse', 2*m)
            values[y] = code[plus[i].index(0)]
        for scope in scopes:
            meter.visit('verify_group_scope', arity*(4+law.add_cost))
            total = 0
            for v in scope:
                total = law.add(total, values[v])
            if total != 0:
                return None
        meter.visit('bind_group_names', (5+m.bit_length())*m*arity)
        names = tuple(v for group in shores for v in sorted(group, key=values.__getitem__))
        return names, law


def recover_table(scopes, arity, meter):
    return recover(scopes, arity, meter, full_table=True)
