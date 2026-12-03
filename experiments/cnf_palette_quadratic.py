"""Discover and query quadratic Boolean corrections of four-symbol SAT scopes."""
from dataclasses import dataclass

from . import cnf_palette_count_layer as single
from .cnf_palette_polynomial import ParityPlane

indexed = single.indexed


@dataclass(frozen=True)
class Quadratic(ParityPlane):
    # Symmetric adjacency masks. The temporary output has an isolated row.
    neighbors: tuple

    @property
    def arity(self):
        return len(self.neighbors)

    @property
    def words(self):
        n = len(self.neighbors)
        return 6 + n*(1 + (n+63)//64)

    def value(self, ones, meter):
        return self.edge_parity(ones,meter)

    def edge_parity(self, ones, meter):
        """Sum edge products over GF(2), counting each induced edge once."""
        value = 0
        limbs = (len(self.neighbors)+63)//64
        while ones:
            bit = ones & -ones
            ones ^= bit
            meter.visit('evaluate_quadratic_row', 5 + 6*limbs)
            value ^= (self.neighbors[bit.bit_length()-1] & ones).bit_count()%2
        return value

    def _restricted(self, base, pivot, rest, slope, offset, meter):
        """Test the background quadratic on an affine cube with fixed low parity."""
        limbs = (len(self.neighbors)+63)//64
        if self.edge_parity(base,meter) ^ ((base & slope).bit_count()%2) ^ offset == 0:
            return True
        if not rest:
            return False

        # Free directions toggle a pair (i,pivot) and preserve even parity.
        # The constant at the base is one. Any nonzero restricted linear
        # or quadratic coefficient makes the value zero somewhere.
        pivot_row = self.neighbors[pivot.bit_length()-1]
        pivot_linear = (pivot_row & base).bit_count()%2 ^ bool(slope & pivot)
        while rest:
            meter.visit('restrict_quadratic_row', 12 + 14*limbs)
            bit = rest & -rest
            rest ^= bit
            row = self.neighbors[bit.bit_length()-1]
            adjacent = bool(row & pivot)
            linear = (row & base).bit_count()%2 ^ bool(slope & bit)
            if linear ^ pivot_linear ^ adjacent:
                return True
            pairs = row ^ pivot_row
            if adjacent:
                pairs = ~pairs
            if pairs & rest:
                return True
        return False



def descriptions(table, k, meter):
    """Interpolate at weights zero through two and certify every table entry."""
    limbs = (k+64)//64
    with indexed.workspace(meter):
        meter.reserve((k+4)*(limbs+2) + 32)
        meter.visit('interpolate_quadratic', (k+1)**2*(5+3*limbs))
        constant = table[0]
        slope = sum((table[1 << i] ^ constant) << i for i in range(k))
        rows = [0]*(k+1)
        for i in range(k):
            bit = 1 << i
            for j in range(i):
                other = 1 << j
                if table[bit | other] ^ table[bit] ^ table[other] ^ constant:
                    rows[i] |= other
                    rows[j] |= bit
        for x in range(1,len(table)):
            bit = x & -x
            parent = x ^ bit
            meter.visit('certify_quadratic_entry', 7 + 7*limbs)
            delta = (rows[bit.bit_length()-1] & parent).bit_count()%2 ^ bool(slope & bit)
            if table[x] ^ table[parent] != delta:
                return
        yield k, 0, Quadratic(tuple(rows)), slope, constant


def recover(scopes, arity, meter):
    return single.recover_count_rule(scopes, arity, meter, descriptions)
