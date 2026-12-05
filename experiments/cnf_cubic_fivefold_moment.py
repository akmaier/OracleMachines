"""One logarithmic-size fourth-order measurement for nested balanced five-copy cycles."""
from math import comb


def fivefold_depth(n, work):
    depth = 0
    while n > 1 and n % 5 == 0:
        n //= 5
        depth += 1
    work.charge(2*depth+1)
    return depth if n == 1 else 0


def is_layered_band(band, n, depth, work):
    """Check all coefficients against the common diagonal of the 5**depth family."""
    if not depth or len(band) != 2*n-1:
        return None
    work.charge(10*n)
    if type(band[0]) is not int:
        return None
    sign = -1 if band[0] > 0 else 1
    # T_h=(3*5**(depth-1-v5(h))-1)/2 for 0<h<n, with T_0=T_n=0.
    # Read the observations once, keeping only the two neighboring lags.
    before = 0
    for h in range(1, n+1):
        after = 0
        if h < n:
            lag, period = h, n//5
            while lag % 5 == 0:
                work.charge(3)
                lag //= 5
                period //= 5
            after = (3*period-1)//2
        even = band[2*h-2]
        if type(even) is not int or even != 4*sign*(before+after+1-n):
            return None
        if h < n:
            odd = band[2*h-1]
            if type(odd) is not int or odd != -4*sign*(2*after+1):
                return None
        before = after
    return sign


def _multiply(left, right, mask):
    a, b, c, d = left
    e, f, g, h = right
    return tuple(v & mask for v in (a*e+b*g, a*f+b*h, c*e+d*g, c*f+d*h))


def moment_chart(n):
    """Evaluate u=B**9, tau=B through u**8*tau**4 in nonnegative transfer entries."""
    bits = 8*(2*n).bit_length()+11
    tau = 1 << bits
    u = tau**9
    shift = bits*(8*9+4)
    mask = (1 << (shift+bits))-1
    p, q = (1+u, u*tau, 0, 1), (1+u, 0, u*tau, 1)
    return shift, mask, (_multiply(q, p, mask), _multiply(p, p, mask), _multiply(q, q, mask))


def lift_chart(matrices, orientation, mask, work):
    """Replace each symbol by itself followed by one balanced four-symbol block."""
    mark, upper, lower = matrices
    a, b = (upper, lower) if orientation == 1 else (lower, upper)
    work.charge(6*16)
    common = _multiply(_multiply(a, b, mask), _multiply(b, a, mask), mask)
    return tuple(_multiply(m, common, mask) for m in (mark, upper, lower))


def marked_moment(word, work):
    """Coefficient [u**8 tau**4] at r=1+u, computed directly from the supplied suffix."""
    work.charge(60+16*len(word))
    shift, mask, (matrix, upper, lower) = moment_chart(len(word)+1)
    for bit in word:
        matrix = _multiply(matrix, lower if bit else upper, mask)
    return ((matrix[0]+matrix[3]) & mask) >> shift


def layered_moment(orientations, work):
    work.charge(60+len(orientations))
    shift, mask, matrices = moment_chart(5**len(orientations))
    for sign in orientations:
        matrices = lift_chart(matrices, sign, mask, work)
    mark = matrices[0]
    return ((mark[0]+mark[3]) & mask) >> shift


# 19656000 * H_d(+, ..., +) = sum_j n**j (a_j*d**2 + b_j*d + c_j),
# n=5**d. The grade recurrence and 44 exact initial values certify this
# fixed table. See verify_cnf_cubic_fivefold_moment.verify_reference.
_REFERENCE_COEFFICIENTS = (
    (0, 0, 54975375),
    (0, 99590400, -259977900),
    (161441280, -461217120, 339350230),
    (-88058880, 353283840, -237775356),
    (20966400, -192558912, 146282591),
    (0, 55036800, -52972920),
    (0, -7338240, 11490780),
    (0, 0, -1528800),
    (0, 0, 156000),
)


def reference_moment(depth, n):
    value = 0
    for quadratic, linear, constant in reversed(_REFERENCE_COEFFICIENTS):
        value = n*value + (quadratic*depth+linear)*depth + constant
    quotient, remainder = divmod(value, 19656000)
    if remainder:
        raise ArithmeticError("nonintegral fivefold reference moment")
    return quotient


def moment_orientations(depth, value, work):
    """Recover the one representative with positive first orientation, or reject."""
    if depth < 1:
        return None
    n = 5**depth
    if type(value) is not int or value < 0 or value.bit_length() > 8*(2*n).bit_length()+10:
        return None
    work.charge(7*len(_REFERENCE_COEFFICIENTS)+16*depth+8)
    reference = reference_moment(depth, n)
    delta, rem = divmod(value-reference, 64*(n//5))
    if rem:
        return None
    signs = [1]
    place, prefix = 5, 1
    for j in range(1, depth):
        digit = delta % 5
        if digit not in (0, 2):
            return None
        sign = 1 if digit == 0 else -1
        factor = 2*(n//5)*(1-8*(depth-1-j))-1
        correction = factor*(sign*prefix-(place-1)//4)
        delta, rem = divmod(delta-correction, 5)
        if rem:
            return None
        signs.append(sign)
        prefix += sign*place
        place *= 5
    return tuple(signs) if delta == 0 else None


def expand_orientations(signs, work, *, root=()):
    word = root
    for sign in signs:
        a = int(sign < 0)
        work.charge(5*len(word)+5)
        word = (*word, a, *word, 1-a, *word, 1-a, *word, a, *word)
    return word


def _equal_letter_derivative(n, derivative, k):
    """[u**k] G's Taylor coefficient in a of order derivative at a=u²,d=-(1+u),Delta=0."""
    result = 0
    for j in range(derivative, min(n, derivative+k//2)+1):
        degree = k-2*(j-derivative)
        # tr(K**n) at tr(K)=a+2r, det(K)=r² has these coefficients in a.
        coefficient = n*comb(n+j-1, 2*j-1)//j
        result += coefficient*comb(j, derivative)*comb(n-j, degree)
    return result


def moment_from_weights(real, mixed, n, sign, work):
    """Extract [u**8] of the tau**4 row from the Taylor jets R(u), S(u)."""
    work.charge(250)
    # J2 = u^4 H + u^4(D+4u²H-R)/(16(1+u)) - sign*u³*S/8.
    value = 16*_equal_letter_derivative(n, 2, 4)-2*sign*mixed[5]
    for k in range(5):
        coefficient = _equal_letter_derivative(n, 1, k)-real[k]
        if k >= 2:
            coefficient += 4*_equal_letter_derivative(n, 2, k-2)
        value += (-1)**k*coefficient
    value, rem = divmod(value, 16)
    return value if rem == 0 and value >= 0 else None


def moment_from_slice(coefficients, n, sign, work):
    """Use only the total-degree 4n-4 physical layer, at either signed seam."""
    degree = 4*n-4
    real, mixed = [0]*5, [0]*6
    work.charge(22*(degree+1))
    for i in range(degree+1):
        j = degree-i
        weight = coefficients.get((i, j), 0)
        if (j//2) % 2:
            weight = -weight
        row = mixed if i % 2 else real
        for k in range(len(row)):
            row[k] += comb(i//2, k)*weight
    return moment_from_weights(real, mixed, n, sign, work)
