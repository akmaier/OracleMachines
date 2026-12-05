"""Compile any cyclic word in a balanced four-site tile and its complement."""
from collections import Counter
from dataclasses import dataclass

from .cnf_cubic_cross_components import _nonzero
from .cnf_cubic_marked_cycles import FoldStats
from .cnf_cubic_shore_orbits import ShoreOrbitPlan, _finish_orbits
from .cnf_cubic_tile_substitutions import lift_nesting, recover_nesting


@dataclass(frozen=True)
class TileWord:
    letters: tuple
    sign: int
    offset: int


def tile_word(word, work):
    """Try the four alignments of an already certified alternating-shore cycle."""
    n = len(word)
    work.charge(2)
    if n < 4 or n % 4:
        return None
    for offset in range(4):
        work.charge(5)
        first = word[offset] & 1
        parity = first ^ (word[(offset+1) % n] & 1)
        letters = []
        for i in range(offset, n, 4):
            work.charge(12)
            a, b = word[i] & 1, word[(i+1) % n] & 1
            if (a ^ b) != parity or a == (word[(i+2) % n] & 1) or b == (word[(i+3) % n] & 1):
                break
            letters.append(a ^ first)
        else:
            work.charge(len(letters))
            return TileWord(tuple(letters), 1-2*parity, offset)
    return None


def _accumulate(target, source, move, factor, work):
    work.charge(1 + 3*len(source))
    for key, value in source.items():
        target[key+move] += factor*value


def trace_polynomial(letters, work):
    """Return coefficients of p**(N-2*i-2*j) d**i q**j for the closed word."""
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
    closed = Counter()
    for table, shift, weight in zip(channels, (0,0,0,1), (2,1,1,1)):
        _accumulate(closed, table, shift, weight, work)
    peak = max(peak, sum(map(len, channels)) + 2*len(closed))
    work.charge(len(closed))
    return {divmod(key, stride): value for key, value in closed.items() if value}, peak


def _seeds(radix, sign):
    x, y = radix**3+2*radix, radix**2+2*radix
    p = ((0,1),(2*x,-1),(2*y,-1),(2*x+2*y+4,1))
    # The 17 nonzero terms of tr(AB) from the balanced eight-site seed.
    q = ((0,1),(2*x,-2),(2*y,-2),(4*x,1),(4*y,1),(2*x+2*y+2,4),
         (4*x+2*y+4,-2),(2*x+4*y+4,-2),(4*x+4*y+8,1),
         (x+y,-4*sign),(x+y+1,4*sign),(3*x+y+1,4*sign),(3*x+y+2,-4*sign),
         (x+3*y+1,4*sign),(x+3*y+2,-4*sign),(3*x+3*y+4,-4*sign),(3*x+3*y+5,4*sign))
    return x+y, p, q


@dataclass
class Expansion:
    calls: int = 0
    probes: int = 0
    products: int = 0
    live_slots: int = 0


def expand_trace(terms, n, sign, work):
    """Homogeneous Horner evaluation in q then p², inserting powers of d directly."""
    radix = 1 << (8*n).bit_length()
    xy, p, q = _seeds(radix, sign)
    high = radix//2
    bounds = (high-1-n)*(radix**3+radix**2)
    overflow = high*(radix**3+radix**2)
    stats = Expansion()
    work.charge(30 + 2*len(terms))

    def multiply(table, stencil, retained=0):
        out = Counter()
        stats.calls += 1
        for delta, weight in stencil:
            work.charge(1 + 3*len(table))
            stats.probes += len(table)
            for key, value in table.items():
                target = key+delta
                if (target+bounds) & overflow:
                    continue
                work.charge(2)
                stats.products += 1
                out[target] += weight*value
        stats.live_slots = max(stats.live_slots, retained+len(table)+2*len(out))
        return _nonzero(out, work)

    result = {}
    for j in range(max(j for i,j in terms), -1, -1):
        if result:
            result = multiply(result, q)
        row = {}
        for i in range(n//2-j+1):
            work.charge(2)
            if row:
                row = multiply(row, p, len(result))
                row = multiply(row, p, len(result))
            coefficient = terms.get((i,j), 0)
            if coefficient:
                # d^i = x^(2i) y^(2i) (z-1)^(4i).
                start = 2*i*xy
                value = coefficient
                for k in range(4*i+1):
                    work.charge(6)
                    key = start+k
                    row[key] = row.get(key, 0) + value
                    value = -value*(4*i-k)//(k+1)
        work.charge(2*len(row))
        for key, value in row.items():
            result[key] = result.get(key, 0) + value
        stats.live_slots = max(stats.live_slots, 2*len(result)+len(row))
        result = _nonzero(result, work)
        del row
    if n % 2:
        result = multiply(result, p)
    return result, radix, stats


@dataclass(frozen=True)
class TileWordPlan(ShoreOrbitPlan):
    route = 'tile_word_weights'
    tile_count: int
    switches: int
    trace_terms: int
    formal_steps: int
    formal_slots: int
    expansion: Expansion
    substitution_depth: int = 0


def tile_word_plan(word, background, common, work, *, minimum_switches=0, nested_tiles=False):
    frame = tile_word(word, work)
    if frame is None:
        return None
    letters = frame.letters
    work.charge(2*len(letters)+1)
    switches = sum(letter != letters[i-1] for i, letter in enumerate(letters))
    if switches < minimum_switches:
        return None
    nesting = None
    if nested_tiles and len(letters) >= 6 and len(letters) % 2 == 0:
        nesting = recover_nesting(letters,work)
    search = work.steps
    terms, slots = trace_polynomial(nesting.root if nesting else letters, work)
    if nesting is not None:
        terms, slots = lift_nesting(nesting,terms,slots,work)
    formal_steps = work.steps-search
    table, radix, stats = expand_trace(terms, len(letters), frame.sign, work)
    shore_sign = (-1)**len(letters)
    plan = _finish_orbits(table, len(word), radix, shore_sign, shore_sign, background, common,
                          work, FoldStats(), search, True)
    return TileWordPlan(**vars(plan), tile_count=len(letters), switches=switches, trace_terms=len(terms),
                        formal_steps=formal_steps, formal_slots=slots, expansion=stats,
                        substitution_depth=len(nesting.offsets) if nesting else 0)


def switched_tile_plan(word, phase, clique, background, common, work, *, nested_tiles=False):
    n = len(word)
    work.charge(4 + 3*((n+63)//64))
    if n < 16 or n % 4 or phase.bit_count() != n//2 or (phase & clique).bit_count() != n//4:
        return None
    return tile_word_plan(word, background, common, work, minimum_switches=4, nested_tiles=nested_tiles)
