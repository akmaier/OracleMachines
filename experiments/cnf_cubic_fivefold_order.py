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


def permanent_order(left, right):
    """Compare log-trace intervals at every positive depth. Zero is inconclusive."""
    if left.pairs != right.pairs:
        raise ValueError('root circumferences differ')
    determinant = 1 << (2*(left.pairs-1))
    mark = (right.mark-left.mark)*determinant
    slope = (right.separators-left.separators)*determinant
    error = 20*(left.inverse_radius**4+right.inverse_radius**4)*left.denominator
    for orientation in (1, -1):
        # Center difference minus the two radii is affine in copies.
        # A nonnegative slope and a positive value at five suffice.
        if orientation*slope >= 2*error and orientation*(mark+2*slope) > 5*error:
            return orientation
    return 0


def lifted_quadratic(root, depth, work):
    """The band fixes the quadratic coefficient. Use one compatible path to evaluate it."""
    matrix = run_matrix(word_runs(root, work), work)
    for _ in range(depth):
        matrix = child(matrix, child_blocks(matrix, work), 1, work)
    return trace_rows(MARK, matrix, work)[1]
