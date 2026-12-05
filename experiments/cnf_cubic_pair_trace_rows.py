"""Exact transition-degree rows of a depth-one marked cycle, using packed integer transfers."""
from dataclasses import dataclass

from .cnf_cubic_fivefold_moment import moment_from_weights


@dataclass(frozen=True)
class RunTraceRows:
    """Common encoding for orders of the same inventory, through tau**(2*order)."""
    total: int
    count: int
    order: int
    digit_bits: int
    row_bits: int
    mask: int

    @classmethod
    def for_inventory(cls, inventory, order):
        lengths = inventory.odd+inventory.even
        total, count = sum(lengths), len(lengths)
        if not 0 <= order <= count//2:
            raise ValueError('order exceeds the available even trace degrees')
        # A trace coefficient with k switches has absolute value at most
        # 2 * 2**k * binom(count,k). Distinct signed coefficients must stay
        # distinct modulo a digit, including when a negative digit borrows.
        # Summing the absolute bounds over k gives 2*3**count. At
        # bounded order, use binom(count,k) <= count**k as well.
        bits = min(2*count+3, 3+2*order*(count.bit_length()+1))
        row_bits = (total+1)*bits
        return cls(total, count, order, bits, row_bits, (1 << ((order+1)*row_bits))-1)

    @classmethod
    def sufficient_for_equality(cls, inventory):
        """With the same lengths, two low rows less than the maximum suffice."""
        half = (len(inventory.odd)+len(inventory.even))//2
        order = 0 if half == 1 else max(1, half-2)
        return cls.for_inventory(inventory, order)

    def trace(self, runs):
        """Evaluate the trace modulo the first omitted row. Caller supplies an inventory order."""
        return _packed_transfer(runs, self.digit_bits, self.row_bits, self.mask)

    def unpack(self, code):
        """Read the unique balanced digits of a generated trace for checking or comparison."""
        step = 1 << self.digit_bits
        half = step//2
        rows = []
        for _ in range(self.order+1):
            values = {}
            for degree in range(self.total+1):
                residue = code % step
                value = residue if residue < half else residue-step
                if value:
                    values[degree] = value
                code = (code-value) >> self.digit_bits
            rows.append(values)
        return rows


def _packed_transfer(runs, bits, row, mask):
    # Product is [[a,tau*b],[tau*c,e]], with z=tau**2 one packed row.
    a, b, c, e = 1, 0, 0, 1
    for i, length in enumerate(runs):
        shift = bits*length
        if i % 2:
            a = ((a << shift) + (((b << shift)-b) << row)) & mask
            c = ((c << shift) + (e << shift)-e) & mask
        else:
            b = (b + (a << shift)-a) & mask
            e = (e + (((c << shift)-c) << row)) & mask
            a = (a << shift) & mask
            c = (c << shift) & mask
    return (a+e) & mask


def quartic_at_two(runs, work):
    """Exact coefficient of tau**4 at r=2 from an ordered list of runs."""
    # At r=2 each chosen set of k transitions contributes less than or equal
    # to 2**total per initial state, and all entries are nonnegative.
    total, count = sum(runs), len(runs)
    width = total + 4*count.bit_length() + 3
    work.charge(20*count+12)
    return _packed_transfer(runs, 1, width, (1 << (3*width))-1) >> (2*width)


def quartic_from_slice(coefficients, n, sign, work):
    """Recover the same scalar from the physical layer of total degree 4n-4."""
    degree = 4*n-4
    real = mixed = 0
    work.charge(4*(degree+1))
    for i in range(degree+1):
        j = degree-i
        term = coefficients.get((i, j), 0) << (i//2)
        if (j//2) % 2:
            term = -term
        if i % 2:
            mixed += term
        else:
            real += term
    return _quartic_from_weights(real, mixed, n, sign, work)


def quartic_from_cycle(cycle, sign, work):
    """Read the scalar directly from a certified, ordered, alternating-shore signed cycle."""
    if len(cycle) < 16 or len(cycle) % 8 or sign not in (-1, 1):
        return None
    n = len(cycle)//8
    # After removing y**(4n-4)=1, an x-site selection multiplies by
    # x/y=-T, where T**2=-2. A y-site selection has unit weight.
    real, mixed = _cycle_layer(cycle, 8, None, work)
    return _quartic_from_weights(real, mixed, n, sign, work)


def quartic_bit_from_cycle(cycle, sign, bit, work):
    """Read one bit of a certified cycle's quartic, keeping residues through its division by 32."""
    if len(cycle) < 16 or len(cycle) % 8 or sign not in (-1, 1) or type(bit) is not int or bit < 0:
        return None
    n = len(cycle)//8
    if bit >= 2*n+4*(2*n).bit_length()+3:
        return 0
    mask = (1 << (bit+6))-1
    real, mixed = _cycle_layer(cycle, 8, None, work, residue_mask=mask)
    residue = _quartic_from_weights(real, mixed, n, sign, work, residue_mask=mask)
    return None if residue is None else residue >> bit


def moment_from_cycle(cycle, sign, work):
    """Eighth Taylor coefficient of the fourth-order row from an ordered signed cycle."""
    sites = len(cycle)
    if sites < 16 or sites % 8 or sign not in (-1, 1):
        return None
    # A path has eight 00 edges. Its Taylor coefficient of degree <=5
    # is bounded by sites**5 and there are at most 2*binom(sites,8) paths.
    bits = 13*sites.bit_length()+6
    encoded = _cycle_layer(cycle,8,None,work,taylor_bits=bits)
    weights = []
    radix = 1 << bits
    for packed in encoded:
        row = []
        for _ in range(6):
            value = packed % radix
            if value >= radix//2:
                value -= radix
            row.append(value)
            packed = (packed-value) >> bits
        weights.append(row)
    return moment_from_weights(*weights,sites//8,sign,work)


def band_from_cycle(cycle, work):
    """Acquire the entire signed diagonal from the ordered cycle with bounded 00 edges."""
    sites = len(cycle)
    if sites < 16 or sites % 8:
        return None
    # Four 00 edges and a starting bit determine the entire cyclic path.
    # This radix exceeds twice the absolute height of the signed layer.
    digit_bits = 4*sites.bit_length()+3
    packed, _ = _cycle_layer(cycle, 4, digit_bits, work)
    radix = 1 << digit_bits
    band = []
    work.charge(6*(sites//2))
    for i in range(sites//2-1):
        value = packed % radix
        if value >= radix//2:
            value -= radix
        if i % 2:
            band.append(value)
        packed = (packed-value) >> digit_bits
    return tuple(band)


def _cycle_layer(cycle, zero_edges, digit_bits, work, *, taylor_bits=0, residue_mask=0):
    """Trace the two possible initial states, counting only the requested 00 edges."""
    real = mixed = 0
    mask = (1 << (6*taylor_bits))-1 if taylor_bits else residue_mask
    for initial in (0, 1):
        live = {(initial, 0): (1, 0)}
        for symbol in cycle:
            nxt = {}
            work.charge(18*len(live)+2)
            for (last, zeros), (a, b) in live.items():
                skipped = zeros+int(not last)
                if skipped <= zero_edges:
                    ar, ai = nxt.get((0, skipped), (0, 0))
                    nxt[0, skipped] = (ar+a, ai+b)
                if not last:
                    if symbol & 2:
                        if taylor_bits:
                            a, b = b+(b << taylor_bits), -a
                        elif digit_bits is None:
                            a, b = 2*b, -a
                        else:
                            a <<= digit_bits
                    if symbol & 1:
                        a, b = -a, -b
                    nxt[1, zeros] = (a, b)
            if mask:
                work.charge(4*len(nxt))
                live = {k:(a & mask,b & mask) for k,(a,b) in nxt.items()}
            else:
                live = nxt
        a, b = live.get((initial, zero_edges), (0, 0))
        real += a
        mixed += b
    return real, mixed


def _quartic_from_weights(real, mixed, n, sign, work, *, residue_mask=0):
    work.charge((15 if residue_mask else 12)*n)
    # P_n(a) = tr(K**n) when Delta=0 and d=-2. Keep P_n(1+u)
    # through u**2, using tr(K)=5+u and det(K)=4.
    older, current = (2, 0, 0), (5, 1, 0)
    for _ in range(1, n):
        value, first, second = current
        older, current = current, (5*value-4*older[0], 5*first+value-4*older[1],
                                   5*second+first-4*older[2])
        if residue_mask:
            current = tuple(v & residue_mask for v in current)
    _, first, second = current
    numerator = 36*second+first-real-4*sign*mixed
    if residue_mask:
        numerator &= residue_mask
    result, remainder = divmod(numerator, 32)
    return result if remainder == 0 and result >= 0 else None


def interval_probe(runs):
    """Evaluate the second-order row at r=2 as a cheap necessary equality check."""
    top = 1
    upper = lower = a2 = e2 = 0
    for i, length in enumerate(runs):
        if i % 2:
            a2 = (a2 << length)+(upper << length)-upper
            lower = (lower << length)+(1 << length)-1
        else:
            a2 <<= length
            upper += (top << length)-top
            e2 += (lower << length)-lower
            lower <<= length
        top <<= length
    return a2+e2
