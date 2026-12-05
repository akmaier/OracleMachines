"""Open and closed products of two tile matrices of equal trace and determinant."""
from collections import Counter

from .cnf_cubic_cross_components import _nonzero


def _accumulate(target, source, move, factor, work):
    work.charge(1 + 3*len(source))
    for key, value in source.items():
        target[key+move] += factor*value


def open_channels(letters, work):
    """Reduce an ordered product in the I, A, B, AB basis, with packed (i,j) keys."""
    stride = len(letters)+1
    # Coordinates are I, A/p, B/p, AB/p². Formal shifts are d/p² and q/p².
    # Entries give (destination, shift, weight) for each old basis element.
    step_a = (((1,0,1),), ((0,stride,-1),(1,0,1)),
              ((0,1,1),(0,0,-1),(1,0,1),(2,0,1),(3,0,-1)),
              ((0,stride,-1),(1,1,1),(2,stride,1)))
    step_b = (((2,0,1),), ((3,0,1),), ((0,stride,-1),(2,0,1)), ((1,stride,-1),(3,0,1)))
    channels = ({0: 1}, {}, {}, {})
    peak = 1
    for letter in letters:
        output = [Counter() for _ in channels]
        for table, moves in zip(channels, step_b if letter else step_a):
            for dest, shift, weight in moves:
                _accumulate(output[dest], table, shift, weight, work)
        peak = max(peak, sum(map(len, channels)) + 2*sum(map(len, output)))
        channels = tuple(_nonzero(table, work) for table in output)
        del output, table
    return channels, peak


def trace_polynomial(letters, work):
    """Return coefficients of p**(N-2*i-2*j) d**i q**j for the closed word."""
    channels, peak = open_channels(letters, work)
    stride = len(letters)+1
    closed = Counter()
    for table, shift, weight in zip(channels, (0,0,0,1), (2,1,1,1)):
        _accumulate(closed, table, shift, weight, work)
    peak = max(peak, sum(map(len, channels)) + 2*len(closed))
    work.charge(len(closed))
    return {divmod(key, stride): value for key, value in closed.items() if value}, peak
