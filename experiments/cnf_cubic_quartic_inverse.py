"""Invert the quartic of a balanced five-copy lift using its parent band counts."""
from math import isqrt

from .cnf_cubic_fivefold_quartic import MARK, child, child_blocks, run_matrix, trace_rows, word_runs


def band_parameters(skew, crossings, work):
    """Return the marked quadratic trace and the sum of the two linear off-diagonals."""
    quadratic = signed_digits = 0
    for j, crossing in enumerate(crossings, 1):
        quadratic = 4*quadratic+9*crossing+6+3*skew[j]
        signed_digits = 4*signed_digits+skew[-j]
    work.charge(9*len(skew)+5)
    x = 1 << (2*(len(skew)-1))
    return quadratic+1, x-1+3*signed_digits


def lift_offset(D, quadratic, linear_sum):
    """Constant of the lift polynomial modulo Phi_5(D), evaluated at upper code zero."""
    x, c = D//4, D+1
    common = quadratic-2*linear_sum-1
    p, q = common+3*linear_sum, common  # quadratic clean traces
    product_linear = c*(p+q)
    mixed_constant = c*c-8*x
    mixed_linear = product_linear+9*x
    h1 = product_linear*(c*c+mixed_constant)+9*x*c*c-2*D*c*p
    h2 = (c*c+mixed_constant)*p*q+product_linear*mixed_linear-D*p*p
    w1 = c*mixed_linear+q*mixed_constant+D*(q-p)
    w2 = c*p*q+q*mixed_linear
    return quadratic*h1+c*h2-8*x*w2+2*x*w1


def upper_code(m, quadratic, linear_sum, lifted, work):
    """Extract the first-order upper entry for the representative with positive separator."""
    D = 1 << (2*m)
    x = D//4
    if not 0 <= linear_sum <= 2*(x-1):
        return None
    phi = (D*D+D)*(D*D+1)+1
    square = -9*(D+1)*(2*D*D+D+2)
    product_residue = ((quadratic-2*linear_sum-1)*x) % (D-1)
    offset = lift_offset(D, quadratic, linear_sum)
    # phi and D/8 are both 2 modulo 3. Their inverses of 3 require one exact division.
    residue = (2*((phi+1)//3)*(lifted-offset+square*product_residue)) % phi
    if 2*residue > phi:
        residue -= phi
    work.charge(111)
    if residue % 8:
        return None
    carry_modulus = D//8
    carry = ((-residue//8)*((carry_modulus+1)//3)) % carry_modulus
    correction = ((D+2)*D+3)*D+4
    factor = 2*(D+1)*linear_sum+D*D-3*D+5
    b, rem = divmod(residue+6*correction*carry, D*factor)
    work.charge(21)
    if rem or not 0 <= b < x or not 0 <= linear_sum-b < x:
        return None
    return b


def positive_parent(skew, crossings, lifted, work):
    """Recover the oriented parent of separator 0110, and check its exact lifted scalar."""
    m = len(skew)
    n = 5*m
    if type(lifted) is not int or lifted < 0 or lifted.bit_length() > 2*n+4*(2*n).bit_length()+3:
        return None
    quadratic, linear_sum = band_parameters(skew, crossings, work)
    code = upper_code(m, quadratic, linear_sum, lifted, work)
    if code is None:
        return None
    word = _word_from_code(code, m, work)
    if word is None:
        return None
    matrix = run_matrix(word_runs(word, work), work)
    positive = child(matrix, child_blocks(matrix, work), 1, work)
    if trace_rows(MARK, positive, work)[2] != lifted:
        return None
    return word


def _word_from_code(code, m, work):
    # An upper letter contributes 3 at its radix-four position, a lower letter contributes 0.
    word = []
    work.charge(5*m)
    for _ in range(m-1):
        digit = code & 3
        if digit not in (0, 3):
            return None
        word.append(int(digit == 0))
        code >>= 2
    return tuple(word)



# H(D) in ascending powers. For each separator, B(D)*H(D) = 31 modulo Phi_5(D).
CARRY_COFACTORS = {
    (0, 0, 1, 1): (-25, 23, -27, 7),
    (1, 1, 0, 0): (-50, -2, -27, -34),
    (0, 1, 0, 1): (-5, 16, 27, 18),
    (1, 0, 1, 0): (11, 32, 27, 9),
}


def symmetric_offset(D, quadratic, linear_sum, product_residue, separator):
    """Twice the child quartic at carry zero with the three parent quartics omitted."""
    x, c = D//4, D+1
    r = quadratic-2*linear_sum-1
    lower_diagonal = (4*product_residue-r)//(D-1)
    clean_sum = 2*r+3*linear_sum
    # Degree 0, 1, 2 of the product of the two clean traces in z = tau**2.
    e0, e1, e2 = c*c, c*clean_sum, r*(r+3*linear_sum)+9*product_residue
    v0, v1 = e0-8*x, e1+9*x  # trace of the mixed two-letter block
    l1, l2 = x*(8*clean_sum-4*c), -2*x*clean_sum
    orientation = 1-2*separator[0]
    # Twice the trace of the marked three-block product in the selected order.
    t0 = c*(e0+v0)-16*x*c
    t1 = c*(e1+v1)+quadratic*(e0+v0)-l1+orientation*3*x*(1-D)
    t2 = 2*c*e2+quadratic*(e1+v1)-l2+orientation*3*x*(2*lower_diagonal-r-4*linear_sum-3)
    if separator[0] == separator[1]:
        return e0*t2+e1*t1+e2*t0-2*D*(c*(clean_sum**2-2*e2)+2*quadratic*e1)+2*D*l2
    return v0*t2+v1*t1+e2*t0


def self_rc_parent(skew, crossings, lifted, separator, work):
    """Recover a parent up to reverse complementation for a self-reverse-complement separator."""
    m = len(skew)
    D = 1 << (2*m)
    x = D//4
    quadratic, s = band_parameters(skew, crossings, work)
    if not 0 <= s <= 2*(x-1):
        return None
    y0 = (x*(quadratic-2*s-1)) % (D-1)
    offset = symmetric_offset(D, quadratic, s, y0, separator)
    phi = (D*D+D)*(D*D+1)+1
    a, b, c, d = CARRY_COFACTORS[separator]
    cofactor = ((d*D+c)*D+b)*D+a
    carry, remainder = divmod((cofactor*(2*lifted-offset)) % phi, 372)
    work.charge(142)
    if remainder or carry >= D//16:
        return None
    discriminant = s*s-4*(y0+(D-1)*carry)
    if discriminant < 0:
        return None
    root = isqrt(discriminant)
    code, parity = divmod(s+root, 2)
    work.charge(12+discriminant.bit_length().bit_length())
    if root*root != discriminant or parity or code >= x or s < code:
        return None
    return _word_from_code(code, m, work)
