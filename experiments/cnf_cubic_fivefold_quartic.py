"""Decode fivefold separator choices from the low bits of the fourth-order trace at r=2."""

from itertools import groupby


# Entry k stores the coefficient of tau**k in each matrix row. Even k
# selects the diagonal entry in that row, odd k the off-diagonal entry.
IDENTITY = ((1, 1),)
UPPER = ((4, 1), (3, 0))
LOWER = ((4, 1), (0, 3))
MARK = ((4, 1), (2, 2), (0, 1))


def multiply(left, right, work):
    top = [0]*5
    bottom = [0]*5
    for i, (a, b) in enumerate(left):
        width = min(len(right), 5-i)
        work.charge(5*width+1)
        for j in range(width):
            x, y = right[j]
            if i % 2:
                x, y = y, x
            top[i+j] += a*x
            bottom[i+j] += b*y
    return tuple(zip(top, bottom))


def fine_matrix(word, work):
    matrix = IDENTITY
    for bit in word:
        matrix = multiply(matrix, LOWER if bit else UPPER, work)
    return matrix


def word_runs(word, work):
    work.charge(2*len(word)+1)
    return tuple((bit, sum(1 for _ in group)) for bit, group in groupby(word))


def run_matrix(runs, work):
    """Multiply exact triangular powers, truncating only above degree four."""
    matrix = IDENTITY
    for bit, length in runs:
        if length == 1:
            block = LOWER if bit else UPPER
        else:
            work.charge(4)
            x = 1 << (2*length)
            block = ((x, 1), (0, x-1) if bit else (x-1, 0))
        matrix = multiply(matrix, block, work)
    return matrix


def child_blocks(matrix, work):
    upper = multiply(UPPER, matrix, work)
    lower = multiply(LOWER, matrix, work)
    return multiply(upper, lower, work), multiply(lower, upper, work)


def child(matrix, blocks, sign, work):
    first, second = blocks if sign == 1 else blocks[::-1]
    return multiply(matrix, multiply(first, second, work), work)


def trace_rows(prefix, matrix, work):
    product = multiply(prefix, matrix, work)
    return tuple(sum(product[k]) for k in (0, 2, 4))


def residue_coefficients(matrix, width, work):
    """Quadratic in the number of each separator, modulo the fine determinant."""
    mask = (1 << width)-1
    _, m1, m2 = trace_rows(MARK, matrix, work)
    _, p1, p2 = trace_rows(UPPER, matrix, work)
    _, q1, q2 = trace_rows(LOWER, matrix, work)
    work.charge(15)
    # All three constant terms are one modulo 2**width.
    linear = (p1+q1) & mask
    quartic = (p2+q2+(p1 & mask)*(q1 & mask)) & mask
    return m2 & mask, (quartic+(m1 & mask)*linear) & mask, (linear*linear) & mask


def residue(coefficients, half, width):
    a, b, c = coefficients
    return (a+half*b+(half*(half-1)//2)*c) & ((1 << width)-1)


def recover_orientations(word, depth, value, work):
    """Recover the unique path over this supplied fine orbit, if its full scalar matches."""
    work.charge(2*len(word)+depth+5)
    before = len(word)
    first_equal = next((i for i in range((before+1)//2) if word[i] == word[-1-i]), None)
    matrix = run_matrix(word_runs(word, work), work)
    count = 5**depth
    if before and depth:
        width = 2*before
        coefficients = residue_coefficients(matrix, width, work)
        if residue(coefficients, (count-1)//2, width) != value & ((1 << width)-1):
            return None

    signs = []
    for _ in range(depth):
        count //= 5
        blocks = child_blocks(matrix, work)
        positive = child(matrix, blocks, 1, work)
        sign = 1
        if first_equal is None:
            # At a self-reverse-complement root either first choice is the
            # same orbit after simultaneous reversal of all later signs.
            first_equal = before
        else:
            bit = 2*before+1+2*first_equal
            width = bit+1
            coefficients = residue_coefficients(positive, width, work)
            predicted = residue(coefficients, (count-1)//2, width)
            difference = (value-predicted) & ((1 << width)-1)
            if difference == 1 << bit:
                sign = -1
            elif difference:
                return None
        matrix = positive if sign == 1 else child(matrix, blocks, -1, work)
        signs.append(sign)
        before = 5*before+4
    if trace_rows(MARK, matrix, work)[2] != value:
        return None
    return tuple(signs)
