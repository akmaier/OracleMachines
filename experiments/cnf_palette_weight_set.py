"""Discover an arbitrary hidden symmetric Boolean correction on four-symbol shores."""
from dataclasses import dataclass

from . import cnf_palette_count_layer as single


@dataclass(frozen=True)
class WeightSet:
    inputs: int
    weights: int

    @property
    def words(self):
        return 6 + (self.weights.bit_length()+63)//64

    def point(self, colors, meter):
        return single.count_point(self.inputs, self.weights, colors, meter)


def canonical(weights, k):
    """Choose a profile up to reflection and independent flips on odd and even weights."""
    full = (1 << (k+1))-1
    odd = sum(1 << w for w in range(1,k+1,2))
    best = None
    for offset in (0,1):
        for parity in (0,1):
            mask = weights ^ (full if offset else 0) ^ (odd if parity else 0)
            reverse = sum(((mask >> w) & 1) << (k-w) for w in range(k+1))
            for entry in ((mask,False,parity,offset),(reverse,True,parity,offset)):
                if best is None or entry < best:
                    best = entry
    return best


def centered_profile(table, k, meter):
    """Certify swapping the reference bit with every other bit after a change of gauge."""
    n = len(table)
    center = slope = 0
    for i in range(1,k):
        bit = 1 << i
        # With reference bit zero, the other bit picks one of the two diagonals.
        # -1 is unseen, 2 means both derivatives occurred on that diagonal.
        differences = [-1,-1]
        for x in range(0,n,2):
            meter.visit('compare_signed_transposition', 10)
            side = int(bool(x & bit))
            value = table[x] ^ table[x ^ (bit|1)]
            if differences[side] == -1:
                differences[side] = value
            elif differences[side] != value:
                differences[side] = 2
                if differences[1-side] == 2:
                    return None
        if differences[1] < 2:
            relative_slope = differences[1]
        else:
            center |= bit
            relative_slope = differences[0]
        slope |= relative_slope << i
    meter.visit('read_and_normalize_weight_profile', 80*(k+1))
    mask = 0
    for weight in range(k+1):
        x = center ^ ((1<<weight)-1)
        mask |= (table[x] ^ ((x & slope).bit_count()%2)) << weight
    weights, reflect, parity, offset = canonical(mask,k)
    if parity:
        slope ^= n-1
        offset ^= center.bit_count()%2
    if reflect:
        center ^= n-1
    for x,value in enumerate(table):
        meter.visit('certify_weight_profile', 9)
        weight_bit = (weights >> ((x ^ center).bit_count())) & 1
        if weight_bit ^ ((x & slope).bit_count()%2) ^ offset != value:
            raise AssertionError('transposition certificate disagrees with source table')
    return center,weights,slope,offset


def descriptions(table, k, meter):
    """Return one certified profile for each possible omitted shore."""
    n = len(table)
    with single.indexed.workspace(meter):
        meter.reserve(2*n + 24*(k+1) + 32)
        for omitted in range(k,-1,-1):
            bit = 1 << omitted
            projected = table
            if omitted != k:
                meter.visit('change_weight_output', 9*n)
                # The free bit at 'omitted' now names the old dependent bit.
                projected = [table[(x & ~bit) | ((x.bit_count()%2) << omitted)] for x in range(n)]
            found = centered_profile(projected,k,meter)
            if found is None:
                continue
            center,weights,slope,offset = found
            if omitted == k:
                center |= (center.bit_count()%2) << k
            else:
                extra = center.bit_count()%2
                center = (center & ~bit) | (int(bool(center & bit)) << k) | (extra << omitted)
                # The common binding accepts a slope on all k+1 shores.
                slope = (slope & ~bit) | (int(bool(slope & bit)) << k)
            yield omitted,center,weights,slope,offset


def recover(scopes, arity, meter):
    return single.recover_count_rule(scopes, arity, meter, descriptions, WeightSet)
