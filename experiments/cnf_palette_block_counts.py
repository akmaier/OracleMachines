"""Recover the exchangeable groups on an even parity plane and evaluate two counts."""
from dataclasses import dataclass

from . import cnf_palette_weight_set as symmetric

single = symmetric.single
indexed = single.indexed


def signed_swap(table, k, first, second, meter):
    """Return relative center and slope making the swap preserve the correction."""
    first_bit = 1 << first
    second_bit = 1 << second
    toggle = (first_bit | second_bit) & (len(table)-1)
    # Bit sets 1 and 2 represent the two possible observed differences.
    seen = [0, 0]
    for start in range(0, len(table), 2*first_bit):
        for x in range(start, start+first_bit):
            meter.visit('compare_plane_swap', 12)
            side = x.bit_count()%2 if second == k else int(bool(x & second_bit))
            seen[side] |= 1 << (table[x] ^ table[x ^ toggle])
            if seen[0] == seen[1] == 3:
                return None
    if seen[1] != 3:
        return 0, seen[1]-1
    return 1, seen[0]-1


def exchangeable_groups(table, k, meter):
    """Partition all k+1 shores, including the temporary output."""
    groups = []
    center = slope = 0
    for i in range(k+1):
        meter.visit('group_exchangeable_shore', 4*(1+len(groups)))
        for j,group in enumerate(groups):
            first = (group & -group).bit_length()-1
            relative = signed_swap(table, k, first, i, meter)
            if relative is not None:
                shift, linear = relative
                center |= shift << i
                slope |= linear << i
                groups[j] |= 1 << i
                break
        else:
            groups.append(1 << i)
    return tuple(groups), center, slope


@dataclass(frozen=True)
class TwoCounts:
    inputs: int
    first: int  # Input positions belonging to the first group in the returned binding.
    weights: int
    odd_cells: int  # Grid positions with odd total weight.

    @property
    def stride(self):
        return self.first.bit_count()+1

    @property
    def cells(self):
        return self.stride*(self.inputs-self.first.bit_count()+1)

    @property
    def words(self):
        return 9 + (self.inputs+63)//64 + 2*((self.cells+63)//64)

    def point(self, colors, meter):
        if len(colors) != 4*(self.inputs+1):
            raise ValueError('expected four symbols per shore')
        limbs = (self.cells+63)//64
        stride = self.stride
        output = colors[-4:]
        with indexed.workspace(meter):
            meter.reserve(18*limbs + 24)
            for color in indexed.DIGITS:
                meter.visit('read_two_count_output', 4)
                if color not in output:
                    continue
                even, odd = 1, 0
                for i in range(self.inputs):
                    meter.visit('propagate_two_counts', 26 + 14*limbs)
                    step = 1 if self.first & (1 << i) else stride
                    even, odd = single.advance_counts(even, odd, colors, i, color, step)
                    if not (even or odd):
                        break
                meter.visit('meet_two_count_output', 12 + 12*limbs)
                flip = (even ^ odd) & self.weights
                for low,reachable in enumerate((even ^ flip, odd ^ flip)):
                    if (output[low] == color and reachable & ~self.odd_cells
                            or output[2+low] == color and reachable & self.odd_cells):
                        return False
        return True


def descriptions(table, k, meter):
    n = len(table)
    with indexed.workspace(meter):
        meter.reserve(3*n + 24*(k+1) + 32)
        groups, center, slope = exchangeable_groups(table, k, meter)
        # Omitting a singleton removes an entire counter. Prefer the temporary
        # output on ties, since the incoming bit order then already matches.
        singletons = [g.bit_length()-1 for g in groups if g.bit_count() == 1]
        omitted = max(singletons, default=k)
        bit = 1 << omitted
        blocks = [g & ~bit for g in groups if g & ~bit]
        if len(blocks) > 2:
            return
        first = blocks[0]
        second = blocks[1] if len(blocks) == 2 else 0
        stride = first.bit_count()+1
        cells = stride*(second.bit_count()+1)
        meter.visit('initialize_two_count_table', 8*cells)
        values = [-1]*cells
        center &= ~bit
        center |= (center.bit_count()%2) << omitted
        slope &= ~bit
        for x,value in enumerate(table):
            meter.visit('certify_two_count_cell', 16)
            plane = x | ((x.bit_count()%2) << k)
            shifted = plane ^ center
            index = (shifted & first).bit_count() + stride*(shifted & second).bit_count()
            corrected = value ^ ((plane & slope).bit_count()%2)
            if values[index] not in (-1, corrected):
                raise AssertionError('swap partition disagrees with quotient')
            values[index] = corrected
        if -1 in values:
            raise AssertionError('missing reachable weight cell')
        meter.visit('pack_two_count_grid', 12*cells)
        packed = bytearray((cells+7)//8)
        odd_cells = bytearray(len(packed))
        for i,value in enumerate(values):
            packed[i//8] |= value << (i%8)
            if (i%stride + i//stride)%2:
                odd_cells[i//8] |= 1 << (i%8)
        weights = int.from_bytes(packed, 'little')
        offset = 0
        if second:
            # The common binding removes the omitted shore and appends it last.
            compact_first = (first & (bit-1)) | ((first >> (omitted+1)) << omitted)
            law = TwoCounts(k, compact_first, weights, int.from_bytes(odd_cells, 'little'))
        else:
            meter.visit('normalize_one_count', 80*(k+1))
            weights, reflect, parity, offset = symmetric.canonical(weights, k)
            if parity:
                slope ^= first
                offset ^= (center & first).bit_count()%2
            if reflect:
                center ^= first
                center ^= (k%2) << omitted
            law = symmetric.WeightSet(k, weights)
        yield omitted, center, law, slope, offset


def recover(scopes, arity, meter):
    return single.recover_count_rule(scopes, arity, meter, descriptions)
