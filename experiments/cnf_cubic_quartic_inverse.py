"""Invert the quartic of a balanced five-copy lift using its parent band counts."""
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
    # An upper letter contributes 3 at its radix-four position, a lower letter contributes 0.
    word = []
    work.charge(5*m)
    for _ in range(m-1):
        digit = code & 3
        if digit not in (0, 3):
            return None
        word.append(int(digit == 0))
        code >>= 2
    word = tuple(word)
    matrix = run_matrix(word_runs(word, work), work)
    positive = child(matrix, child_blocks(matrix, work), 1, work)
    if trace_rows(MARK, positive, work)[2] != lifted:
        return None
    return word
