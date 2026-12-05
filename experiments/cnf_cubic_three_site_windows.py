"""Quartic certificates when only three sites around each seam can vary."""
from collections import Counter
from dataclasses import dataclass

from .cnf_cubic_fivefold_quartic import LOWER, MARK, UPPER, multiply


@dataclass(frozen=True)
class WindowCertificate:
    quartic_bit: int | None
    every_outer_width: bool


def leading_differences(eta, imbalance, repeat):
    """Marked quartic, clean quartic sum and carry differences modulo the bulk end run."""
    a = 1 << (repeat-1)
    rho = 4*a*a
    basic = -2*rho*rho*(rho-1)**3*imbalance
    marked = basic-8*a**3*(2*a-1)**3*(2*a+1)**2*(rho+2*a-1)*eta
    clean = 2*basic-4*a**3*(rho-1)**2*(32*a**3-16*a+5)*eta
    carry = a*a*rho*(rho-1)*eta
    return marked, clean, carry


def _certificate(marked, clean, carry, bits, n):
    modulus = 1 << bits
    t = marked % modulus
    if t == 0:
        return None
    bit = (t & -t).bit_length()-1
    if (clean-9*carry) % (2 << bit) == 0:
        return WindowCertificate(bit, True)
    center = (clean+9*carry) % modulus
    return WindowCertificate(bit, min(center, modulus-center) >= n**4)


def displacement_coefficients(near, junction, cap):
    """Marked, clean-sum and carry differences divided by the common low power.

    Compare W(near,far) minus W(far,near). The effective junction distance is
    max(1, half-far-1), including a displacement touching the middle seam.
    """
    rho = 4*cap*cap
    triple = rho**3
    off = triple-1
    distance = min(near, junction)
    left = cap-1
    right = rho-1
    diagonal = rho*cap

    def quartic(h, cross, lower_quadratic):
        middle_term = 2*h*distance*off**3 if distance == junction else 0
        if distance != near:
            return middle_term
        # Linear off-diagonal and quadratic diagonal entries of P H P-transpose,
        # where P is the upper flank followed by the lower inflation cap.
        linear = 4*h*diagonal*left+cross*diagonal+h*right
        top = 8*h*diagonal*left*right+2*cross*diagonal*right+h*right*right
        bottom = 4*h*left*left+2*cross*left+lower_quadratic
        mark_term = off*(top-triple*bottom-h*triple*off+(triple+1-2*near*off)*linear)
        return mark_term+middle_term

    carry = -cap*cap*rho*rho*off if near == distance else 0
    return quartic(1, 2, 1), quartic(2, 3, 0), carry


def displacement_bit_index(p, near, far, repeat, work):
    """First differing bit from certified positions; the inflation can be given in binary."""
    junction = max(1, (p-1)//2-far-1)
    distance = min(near, junction)
    work.charge(14+p.bit_length()+repeat.bit_length())
    if near == 0 or near == junction:
        valuation = 2*repeat
    else:
        # The interior coefficient and the mark's slope have valuation 1.
        linear_valuation = (distance & -distance).bit_length()
        valuation = linear_valuation
        if near < junction:
            valuation = min(linear_valuation, 2*repeat)
            if linear_valuation == 2*repeat:
                # Cancellation requires near >= 2**(2*repeat-1), so even this
                # exact cap and coefficient have O(log p) bits.
                work.charge(96)
                coef = displacement_coefficients(near, junction, 1 << (repeat-1))[0]
                valuation = (coef & -coef).bit_length()-1
    return 2*repeat*(p*(1+distance)-3)+valuation


def displaced_bit(blocks, p, work, repeat=1):
    """First differing quartic bit at any odd inflation of a displaced layout."""
    half = (p-1)//2
    work.charge(6*p)
    if any(a != middle or b != middle for a, middle, b in blocks):
        return None
    left = [i for i, block in enumerate(blocks[:half]) if block[1]]
    right = [i for i, block in enumerate(reversed(blocks[half:])) if not block[1]]
    if len(left) != 1 or len(right) != 1:
        return None
    near, far = sorted((left[0], right[0]))
    if near == far:
        return None
    return displacement_bit_index(p, near, far, repeat, work)


def window_certificate(root, p, repeat, work, *, adjacent=False):
    """Recognize the window from bits. Caller has certified the odd prime-square circumference."""
    work.charge(3)
    if p < 5 or root[1] != root[-2]:
        return None
    core = root[1:p-2]
    work.charge(4*p)
    edge = 0
    for first, last in zip(core, reversed(core)):
        if first != core[0] or last != core[0]:
            break
        edge += 1
    if edge < 2:
        return None
    eta = 1-root[-1]-root[0]
    flank_balance, middle_ones, imbalance = eta, 0, 0
    for i in range(p, p*p, p):
        work.charge(p+12)
        if root[i+1:i+p-2] != core:
            return None
        left, middle, right = root[i-2:i+1]
        flank_balance += 1-left-right
        middle_ones += middle
        if left == middle == right:
            imbalance += 1-2*middle
    if flank_balance or 2*middle_ones != p-1:
        return None
    # Reverse complementation changes both inventory differences by the same sign.
    # The bit position and the width tests are invariant under that sign.
    bits = 2*repeat*edge
    cert = None
    if eta or imbalance:
        work.charge(72+bits.bit_length())
        marked, clean, carry = leading_differences(eta, imbalance, repeat)
        cert = _certificate(marked, clean, carry, bits, repeat*p*p)
    if edge != len(core):
        return cert
    if cert is not None:
        if p == 7:
            return WindowCertificate(cert.quartic_bit, True)
        if cert.every_outer_width or not adjacent:
            return cert
    flank = (root[-1], root[0])
    check_displacement = cert is None and flank == (0, 1)
    if adjacent or check_displacement:
        blocks = tuple(root[i-2:i+1] for i in range(p, p*p, p))
        work.charge(4*p)
        if core[0] == 0:
            flank = (1-flank[1], 1-flank[0])
            blocks = tuple((1-b, 1-s, 1-a) for a, s, b in reversed(blocks))
            work.charge(5*p)
        if check_displacement:
            bit = displaced_bit(blocks, p, work, repeat)
            if bit is not None:
                return WindowCertificate(bit, True)
        if adjacent and p != 7:
            residues = adjacent_differences(flank, blocks, len(core), repeat, work)
            cert = _certificate(*residues, 2*bits, repeat*p*p) or cert
    if p == 7:
        # The complete homogeneous-core census covers every remaining pair here.
        return WindowCertificate(cert.quartic_bit if cert else None, True)
    return cert


def _power(bit, radix):
    off = (0, radix-1) if bit else (radix-1, 0)
    return ((radix, 1), off)


def _coefficients(matrix):
    # A=vJu, B=vJe, C=fJu. Normalize B and C by the unit A through degree three.
    a1 = matrix[2][1]-matrix[1][0]
    a2 = matrix[4][1]-matrix[3][0]
    b1 = matrix[1][1]+matrix[0][1]-matrix[0][0]
    b3 = matrix[3][1]+matrix[2][1]-matrix[2][0]-matrix[1][0]
    c1 = matrix[1][0]
    return a1, a2, b1, b3-b1*a1, c1, matrix[3][0]-c1*a1


def _quartic(inventory, neighbors, values, bulk, work):
    linear = quadratic = squares = single = mixed = 0
    for block, count in inventory.items():
        a, b = values[block][:2]
        linear += count*a
        quadratic += count*b
        squares += count*a*a
    for (first, last), count in neighbors.items():
        b1, b3 = values[first][2:4]
        c1, c3 = values[last][4:]
        single += count*b1*c1
        mixed += count*(b3*c1+b1*c3)
    work.charge(9*len(inventory)+11*len(neighbors)+12)
    return quadratic+(linear*linear-squares)//2+bulk*(mixed+single*linear)


def adjacent_differences(flank, blocks, length, repeat, work):
    """Three differences modulo the squared determinant of a common lower run.

    The distinguished block has a left and right bit around the mark. The other
    blocks are in cyclic order after it. The caller has verified residue balance.
    """
    rho = 1 << (2*repeat)
    cap = 1 << (repeat-1)
    bulk = rho**length
    modulus = bulk*bulk
    letters = [_power(bit, rho) for bit in (0, 1)]
    cycle = ((flank[0], 2, flank[1]), *blocks)
    reflected = tuple((1-b, 2 if s == 2 else 1-s, 1-a) for a, s, b in
                      (cycle[0], *reversed(blocks)))
    work.charge(16*len(cycle))
    counts = [Counter(c) for c in (cycle, reflected)]
    edges = [Counter(zip(c, c[1:]+c[:1])) for c in (cycle, reflected)]
    values = {}
    for a, s, b in counts[0].keys() | counts[1].keys():
        if s != 2:
            block = multiply(multiply(letters[a], letters[s], work), letters[b], work)
            values[a, s, b] = _coefficients(block)
    differences = []
    for prefix in (MARK, UPPER, LOWER):
        seam = multiply(multiply(_power(1, cap), prefix, work), _power(0, cap), work)
        for a, _, b in (cycle[0], reflected[0]):
            block = multiply(multiply(letters[a], seam, work), letters[b], work)
            values[a, 2, b] = _coefficients(block)
        first, last = (_quartic(v, e, values, bulk, work) for v, e in zip(counts, edges))
        differences.append(first-last)
    # The first and last 2*length digits suffice for the orientation-code product.
    # After the first bulk there is just one triple before the next bulk.
    def code(first, near, want):
        prefix = (first,)+(1,)*length+near+(1,)*length
        total = 0
        for bit in reversed(prefix[:2*length]):
            total = (rho*total+int(bit == want)) % modulus
        return cap-1+cap*(rho-1)*total

    products = []
    for c in (cycle, reflected):
        f = code(c[0][2], c[1], 0)
        g = code(c[0][0], c[-1][::-1], 1)
        products.append(f*g)
    work.charge(32*length+14)
    return (differences[0] % modulus, sum(differences[1:]) % modulus,
            (products[1]-products[0]) % modulus)
