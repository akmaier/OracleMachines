"""Recover a single Hamming layer with anonymous four-symbol shores and output."""
from contextlib import closing
from dataclasses import dataclass
from math import comb

from . import cnf_palette_generators as shared

indexed = shared.indexed


@dataclass(frozen=True)
class CountLayer:
    inputs: int
    radius: int | None   # None denotes a pure parity relation.

    @property
    def words(self):
        return 6

    def point(self, colors, meter):
        weights = 0 if self.radius is None else 1 << self.radius
        return count_point(self.inputs, weights, colors, meter)


def advance_counts(even, odd, colors, i, color, step):
    """Propagate the two low parities on one shore, shifting on an upper one."""
    a,b,c,d = colors[4*i:4*i+4]
    next_even = (even if a == color else 0) | (odd if b == color else 0)
    next_odd = (odd if a == color else 0) | (even if b == color else 0)
    if c == color:
        next_even |= even << step
        next_odd |= odd << step
    if d == color:
        next_even |= odd << step
        next_odd |= even << step
    return next_even, next_odd


def count_point(k, weights, colors, meter):
    """Test a complete coloring using the selected bits of a weight mask."""
    if len(colors) != 4*(k+1):
        raise ValueError('expected four colors per count-layer shore')
    # Weights above the highest selected weight need just their parity. The two
    # highest representatives alternate as more upper ones are added.
    cap = min(k, weights.bit_length()+1)
    limbs = (cap+64)//64
    with indexed.workspace(meter):
        meter.reserve(18*limbs + 20)
        meter.visit('build_count_parity_masks', 8*limbs + 4)
        even_weight = (1 << (2*(cap//2+1)))//3
        parity_masks = (even_weight, even_weight << 1)
        overflow = 1 << (cap+1)
        output = colors[4*k:]
        for color in indexed.DIGITS:
            meter.visit('read_count_output', 4)
            if color not in output:
                continue
            even, odd = 1, 0
            for i in range(k):
                active_limbs = (min(i+1,cap)+64)//64
                meter.visit('propagate_count_weights', 24 + 14*active_limbs)
                next_even, next_odd = advance_counts(even, odd, colors, i, color, 1)
                if i >= cap:
                    meter.visit('fold_count_overflow', 8*limbs)
                    if next_even & overflow:
                        next_even = (next_even ^ overflow) | (overflow >> 2)
                    if next_odd & overflow:
                        next_odd = (next_odd ^ overflow) | (overflow >> 2)
                even, odd = next_even, next_odd
                if not (even or odd):
                    break
            if not (even or odd):
                continue
            if weights:
                meter.visit('apply_count_exception', 6*limbs)
                flip = (even ^ odd) & weights
                even ^= flip
                odd ^= flip
            meter.visit('meet_count_output', 12+4*limbs)
            for high, parity_mask in enumerate(parity_masks):
                if ((output[2*high] == color and even & parity_mask)
                        or (output[2*high+1] == color and odd & parity_mask)):
                    return False
    return True


def affine_correlations(table, meter):
    """Unnormalized Walsh transform of the signs (-1)^table[x]."""
    n = len(table)
    meter.visit('walsh_signs', 2*n)
    coefficients = [1-2*v for v in table]
    stride = 1
    while stride < n:
        meter.visit('walsh_butterflies', 4*n)
        for start in range(0, n, 2*stride):
            for i in range(start, start+stride):
                a, b = coefficients[i], coefficients[i+stride]
                coefficients[i], coefficients[i+stride] = a+b, a-b
        stride *= 2
    return coefficients


def layer_descriptions(table, k, meter):
    """Yield (omitted shore, center on the parity plane, radius, slope, offset)."""
    n = 1 << k
    arity = k+1
    with indexed.workspace(meter):
        meter.reserve(5*n + 12*arity + 16)
        coefficients = affine_correlations(table, meter)
        meter.visit('index_layer_sizes', (k+1)**2)
        radii = {comb(k,r):r for r in range(k//2+1)}
        meter.visit('find_exact_affine_count_law', 3*n)
        for slope, corr in enumerate(coefficients):
            if abs(corr) == n:
                yield k, 0, None, slope, int(corr < 0)
        for slope, corr in enumerate(coefficients):
            for offset in (0, 1):
                meter.visit('filter_affine_distance', 6)
                distance = (n + corr if offset else n - corr)//2
                if distance not in radii:
                    continue
                radius = radii[distance]
                meter.visit('read_layer_support', 10*n)
                support = [x | ((x.bit_count()%2) << k) for x,v in enumerate(table)
                           if v ^ offset ^ ((x & slope).bit_count()%2)]
                meter.visit('count_support_marginals', 5*arity*distance)
                ones = [sum((x >> i) & 1 for x in support) for i in range(arity)]
                for omitted, count in enumerate(ones):
                    if count not in (0, distance):
                        continue
                    excluded = 1 << omitted
                    inputs = ((1 << arity)-1) ^ excluded
                    if 2*radius == k:
                        # On a middle sphere two centered bits disagree more often than they agree.
                        ref = inputs & -inputs
                        meter.visit('orient_middle_layer', 8*arity*distance)
                        center = 0
                        for i in range(arity):
                            bit = 1 << i
                            if bit != excluded and bit != ref:
                                disagreements = sum(bool(x & ref) != bool(x & bit) for x in support)
                                if 2*disagreements < distance:
                                    center |= bit
                    else:
                        meter.visit('orient_count_layer', 5*arity)
                        center = sum(1 << i for i,c in enumerate(ones) if 2*c > distance) & inputs
                    meter.visit('certify_count_layer', 5*distance)
                    if all(((x ^ center) & inputs).bit_count() == radius for x in support):
                        if center.bit_count()%2:
                            center |= excluded
                        yield omitted, center, radius, slope, offset


def recover(scopes, arity, meter):
    return recover_count_rule(scopes, arity, meter, layer_descriptions, CountLayer)


def recover_count_rule(scopes, arity, meter, descriptions, evaluator=None):
    k = arity-1
    if k < 2 or len(scopes).bit_length() != 2*k+1 or len(scopes) != 1 << (2*k):
        return None
    with indexed.workspace(meter):
        frame = shared.transversal_lines(scopes, arity, meter)
        if frame is None:
            return None
        shores, output, _, origin, lines = frame
        n = 1 << k
        meter.reserve(2*n + 50*arity + 32)
        for partner in shores[-1]:
            if partner == origin:
                continue
            meter.visit('bind_count_quotient', 48*arity)
            first = {origin, partner}
            partitions = [[line[v] not in first for v in group] for group,line in zip(shores,lines)]
            partitions.append([v not in first for v in shores[-1]])
            binding = {v:2*h + high[:j].count(h) for group,high in zip(shores,partitions)
                       for j,(v,h) in enumerate(zip(group,high))}
            meter.visit('initialize_count_quotient', n)
            residual = [-1]*n
            for row, y in output.items():
                meter.visit('certify_count_quotient', 8*k+8)
                upper = 0
                low = binding[y] & 1
                for i,v in enumerate(row):
                    digit = binding[v]
                    upper |= (digit >> 1) << i
                    low ^= digit & 1
                if upper.bit_count()%2 != binding[y] >> 1 or residual[upper] not in (-1,low):
                    break
                residual[upper] = low
            else:
                # All 4^k tuples were checked, so each k-bit upper pattern occurred.
                with closing(descriptions(residual,k,meter)) as options:
                    found = next(options, None)
                if found is None:
                    continue
                omitted, center, parameter, slope, offset = found
                meter.visit('bind_count_coordinates', 48*arity)
                groups = []
                for i,group in enumerate(shores):
                    ordered = [None]*4
                    for v in group:
                        hi,lo = divmod(binding[v],2)
                        lo ^= hi & (slope >> i) & 1
                        if i == k:
                            lo ^= offset
                        ordered[2*(hi ^ ((center >> i) & 1)) + lo] = v
                    groups.append(ordered)
                groups.append(groups.pop(omitted))
                law = evaluator(k,parameter) if evaluator is not None else parameter
                return tuple(v for group in groups for v in group), law
    return None
