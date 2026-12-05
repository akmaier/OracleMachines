"""Quartic observations of balanced fivefold lifts in a field where 4**m has order five."""
from .cnf_cubic_fivefold_quartic import (
    IDENTITY, LOWER, MARK, UPPER, child, child_blocks, multiply, trace_rows,
)


def reduce_matrix(matrix, modulus, work):
    work.charge(2*len(matrix))
    return tuple((a % modulus, b % modulus) for a, b in matrix)


def modular_root(word, modulus, work):
    matrix = IDENTITY
    for bit in word:
        matrix = reduce_matrix(multiply(matrix, LOWER if bit else UPPER, work), modulus, work)
    return matrix


def modular_children(matrix, modulus, work):
    blocks = child_blocks(matrix, work)
    return tuple(reduce_matrix(child(matrix, blocks, sign, work), modulus, work) for sign in (1, -1))


def evaluate_polynomial(polynomial, value, prime, work):
    total = 0
    work.charge(3*len(polynomial))
    for coefficient in reversed(polynomial):
        total = (total*value+coefficient) % prime
    return total


def interpolate(points, prime, work):
    """Incrementally fit a polynomial of degree less than the number of distinct points."""
    coefficients = []
    basis = [1]
    for x, y in points:
        previous = evaluate_polynomial(coefficients, x, prime, work)
        scale = evaluate_polynomial(basis, x, prime, work)
        work.charge(10*len(basis)+2*prime.bit_length())
        weight = (y-previous)*pow(scale, -1, prime) % prime
        coefficients.append(0)
        coefficients = [(a+weight*b) % prime for a, b in zip(coefficients, basis)]
        basis = [(a-x*b) % prime for a, b in zip([0]+basis, basis+[0])]
    return tuple(coefficients)


def quartic_polynomials(word, prime, work):
    """One polynomial per first separator, evaluated at 5**(depth-1) for every positive depth.

    The caller supplies a prime > 5. Return None if the root length does not admit
    the five-term geometric cancellation in that field.
    """
    pairs = len(word)+1
    work.charge(4*pairs.bit_length()+4)
    ratio = pow(4, pairs, prime)
    if ratio == 1 or pow(ratio, 5, prime) != 1:
        return None
    matrix = modular_root(word, prime, work)
    answers = []
    for current in modular_children(matrix, prime, work):
        points = []
        x = 1
        while True:
            points.append((x, trace_rows(MARK, current, work)[2] % prime))
            x = 5*x % prime
            if len(points) == 5 or x == 1:
                break
            blocks = child_blocks(current, work)
            current = reduce_matrix(child(current, blocks, 1, work), prime, work)
        answers.append(interpolate(points, prime, work))
    return tuple(answers)
