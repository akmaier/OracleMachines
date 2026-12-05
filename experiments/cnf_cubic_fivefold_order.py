"""Quartic log-trace intervals. The constants are proved in research/cubic-fivefold-root-order.md."""
from dataclasses import dataclass

from .cnf_cubic_fivefold_quartic import (
    LOWER, MARK, UPPER, child, child_blocks, run_matrix, trace_rows, word_runs,
)


def _inverse_radius(runs, work):
    if len(runs) <= 5:
        return 4
    inverse = 4
    while True:
        # Positive majorants at t=1/inverse. Scale each run by inverse to
        # keep all four entries integral for comparison on the complex disk.
        a, b, c, e = 1, 0, 0, 1
        scale = 1
        for bit, length in runs:
            x = 1 << (2*length)
            work.charge(13)
            if bit:
                a, b, c, e = (a*inverse*x+b*(x-1), b*inverse,
                               c*inverse*x+e*(x-1), e*inverse)
            else:
                a, b, c, e = (a*inverse*x, a*(x-1)+b*inverse,
                               c*inverse*x, c*(x-1)+e*inverse)
            scale *= inverse*x
        lower = 2*scale-a
        if 4*lower >= 3*scale and 16*max(b, c) <= 17*lower and 3*min(b, c) <= 2*lower:
            return inverse
        inverse *= 2


@dataclass(frozen=True)
class RootInterval:
    """Center numerator and absolute error per copy, scaled by a common denominator."""
    pairs: int
    mark: int
    separators: int
    inverse_radius: int

    @property
    def denominator(self):
        return 2*((1 << (2*self.pairs))+1)**2

    def bounds(self, copies):
        """Bounds on [t**4]log(trace), multiplied by denominator * 4**(pairs-1)."""
        determinant = 1 << (2*(self.pairs-1))
        center = (self.mark+(copies//2)*self.separators)*determinant
        error = 20*copies*self.inverse_radius**4*self.denominator
        return center-error, center+error


def root_interval(word, work):
    pairs = len(word)+1
    if pairs < 5:  # The contraction estimate requires 2/4**(pairs-1) <= 1/100.
        return None
    runs = word_runs(word, work)
    matrix = run_matrix(runs, work)
    scores = []
    for prefix in (MARK, UPPER, LOWER):
        constant, second, fourth = trace_rows(prefix, matrix, work)
        scores.append(2*constant*fourth-second*second)
    work.charge(18)
    return RootInterval(pairs, scores[0], scores[1]+scores[2], _inverse_radius(runs, work))


def eventual_order(left, right):
    """Return (order, first certified depth) for the entire tail, or (0, None)."""
    if left.pairs != right.pairs:
        raise ValueError('root circumferences differ')
    determinant = 1 << (2*(left.pairs-1))
    mark = (right.mark-left.mark)*determinant
    slope = (right.separators-left.separators)*determinant
    error = 20*(left.inverse_radius**4+right.inverse_radius**4)*left.denominator
    for orientation in (1, -1):
        # Twice the oriented center difference minus the two radii is affine in copies.
        rate = orientation*slope-2*error
        offset = orientation*(2*mark-slope)
        if rate < 0 or (rate == 0 and offset <= 0):
            continue
        required = 1 if rate == 0 else (-offset)//rate+1
        copies, depth = 5, 1
        while copies < required:
            copies *= 5
            depth += 1
        return orientation, depth
    return 0, None


def permanent_order(left, right):
    """Compare log-trace intervals at every positive depth. Zero is inconclusive."""
    orientation, depth = eventual_order(left, right)
    return orientation if depth == 1 else 0


def seven_block_order(scale, depth):
    """Sign of quartic(B)-quartic(A) for supports scale*{1,2,6} and scale*{2,3,4}."""
    if type(scale) is not int or scale < 2 or type(depth) is not int or depth < 1:
        raise ValueError('expected integer scale >= 2 and positive integer depth')
    z = 1 << (2*scale)
    cutoff = (4*z*z+10*z+7)//24
    if depth >= cutoff.bit_length():
        return 1
    return 1 if 5**depth > cutoff else -1


def lifted_quadratic(root, depth, work):
    """The band fixes the quadratic coefficient. Use one compatible path to evaluate it."""
    matrix = run_matrix(word_runs(root, work), work)
    for _ in range(depth):
        matrix = child(matrix, child_blocks(matrix, work), 1, work)
    return trace_rows(MARK, matrix, work)[1]
