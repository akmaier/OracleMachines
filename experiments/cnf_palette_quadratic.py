"""Discover and query quadratic Boolean corrections of four-symbol SAT scopes."""
from dataclasses import dataclass

from . import cnf_palette_count_layer as single

indexed = single.indexed


@dataclass(frozen=True)
class Quadratic:
    # Symmetric adjacency masks. The temporary output has an isolated row.
    neighbors: tuple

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

    def has_scope(self, masks, meter):
        """Does one color admit at least one forbidden tuple on these shores?"""
        n = len(self.neighbors)
        if len(masks) != n:
            raise ValueError('expected one symbol mask per shore')
        limbs = (n+63)//64
        with indexed.workspace(meter):
            meter.reserve(24*limbs + 18)
            forced = free = slope = offset = flexible_zero = flexible_one = 0
            for i,mask in enumerate(masks):
                meter.visit('read_quadratic_domain', 14 + 8*limbs)
                if mask < 0 or mask > 15:
                    raise ValueError('symbol masks must use only the four shore symbols')
                if not mask:
                    return False
                zero, one = mask & 3, mask >> 2
                bit = 1 << i
                if not zero:
                    forced |= bit
                elif one:
                    free |= bit
                # Pick low zero when available. Alternatives are recorded separately.
                offset ^= int(zero == 2)
                if (zero == 2) != (one == 2):
                    slope |= bit
                if zero == 3:
                    flexible_zero |= bit
                if one == 3:
                    flexible_one |= bit

            meter.visit('restrict_upper_parity', 8 + 14*limbs)
            pivot = free & -free
            base = forced
            if base.bit_count()%2:
                if not pivot:
                    return False
                base |= pivot
            rest = free ^ pivot
            if (flexible_zero & ~base) or (flexible_one & base):
                return True
            if rest and free & (flexible_zero | flexible_one):
                return True
            return self._restricted(base, pivot, rest, slope, offset, meter)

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

    def point(self, colors, meter):
        n = len(self.neighbors)
        if len(colors) != 4*n:
            raise ValueError('expected four symbols per shore')
        with indexed.workspace(meter):
            meter.reserve(3*n + 12)
            # The last shore often rules out colors. Process only colors present there.
            for color in indexed.DIGITS:
                meter.visit('read_quadratic_output', 4)
                if color not in colors[-4:]:
                    continue
                masks = []
                for i in range(0,4*n,4):
                    meter.visit('collect_quadratic_color', 12)
                    mask = sum((c == color) << j for j,c in enumerate(colors[i:i+4]))
                    if not mask:
                        break
                    masks.append(mask)
                else:
                    if self.has_scope(masks,meter):
                        return False
        return True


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
