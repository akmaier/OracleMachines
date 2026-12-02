"""Audit the fixed-order residual lower bound on three-coloring of square grids."""
from itertools import permutations
from math import factorial
from pathlib import Path
from random import Random
import sys

from .measure_cnf_palette_frontier import grid, io


def residual_widths(w, length):
    """Enumerate proper full colorings, then group prefixes by their exact suffix sets."""
    n = w*length
    edges = grid(w, length)
    earlier = [[u for u,v in edges if v == i] for i in range(n)]
    assignments = [()]
    for neighbors in earlier:
        assignments = [(*prefix, c) for prefix in assignments for c in range(3)
                       if all(prefix[u] != c for u in neighbors)]
    # Two bits per vertex. A masked integer is an injective encoding of the
    # coloring on that fixed subset, including color zero.
    models = [sum(c << (2*i) for i,c in enumerate(p)) for p in assignments]
    full = (1 << (2*n))-1
    widths, best, last = [], [], []
    for subset in range(1 << n):
        vertices = [i for i in range(n) if subset & (1 << i)]
        bits = sum(3 << (2*i) for i in vertices)
        relations = {}
        for model in models:
            relations.setdefault(model & bits, set()).add(model & (full ^ bits))
        width = len({frozenset(suffixes) for suffixes in relations.values()})
        widths.append(width)
        # Each ordering of this prefix ends in one of these vertices.
        if vertices:
            v = min(vertices, key=lambda u: best[subset ^ (1 << u)])
            last.append(v)
            best.append(max(width, best[subset ^ (1 << v)]))
        else:
            last.append(None)
            best.append(width)
    order = []
    subset = (1 << n)-1
    while subset:
        v = last[subset]
        order.append(v)
        subset ^= 1 << v
    order.reverse()

    def peak(sequence):
        prefix, result = 0, 1
        for v in sequence:
            prefix |= 1 << v
            result = max(result, widths[prefix])
        return result

    if peak(order) != best[-1]:
        raise ValueError('optimal witness ordering disagrees')
    if n <= 6 and min(peak(p) for p in permutations(range(n))) != best[-1]:
        raise ValueError('direct order enumeration disagrees')
    if w == length and best[-1] < (1 << (w//2)):
        raise ValueError('optimal peak violates the grid lower bound')
    return dict(models=len(models), cuts=len(widths), orders=factorial(n),
                minimum_peak_nonempty_residuals=best[-1], optimal_order=order)


def crossing_matching(side, order):
    """Construct the crossing induced matching at the first finished row."""
    done = set()
    counts = [0]*side
    for v in order:
        done.add(v)
        counts[v//side] += 1
        if counts[v//side] == side:
            break
    edges = grid(side, side)
    # When a row is untouched, every column crosses. Otherwise all other
    # rows are partial. Keep parallel crossing edges on alternating lines.
    vertical = 0 in counts
    by_line = {}
    for u,v in edges:
        if (u in done) == (v in done) or (v-u == side) != vertical:
            continue
        line = u % side if vertical else u//side
        by_line[line] = (u,v) if u in done else (v,u)
    evens = [e for line,e in by_line.items() if line % 2 == 0]
    odds = [e for line,e in by_line.items() if line % 2 == 1]
    chosen = max((evens, odds), key=len)
    endpoints = {v for pair in chosen for v in pair}
    induced = {(u,v) for u,v in edges if u in endpoints and v in endpoints}
    if (len(chosen) < side//2 or len(endpoints) != 2*len(chosen)
            or induced != {tuple(sorted(pair)) for pair in chosen}):
        raise ValueError('insufficient or non-induced crossing matching')
    # Exercise the distinguishing suffixes on all codewords when small.
    if len(chosen) <= 5:
        base = [(v//side + v%side) % 2 for v in range(side*side)]
        for mask in range(1 << len(chosen)):
            coloring = base.copy()
            for i,(u,_) in enumerate(chosen):
                if mask & (1 << i):
                    coloring[u] = 2
            for i,(_,v) in enumerate(chosen):
                coloring[v] = 2
                valid = all(coloring[a] != coloring[b] for a,b in edges)
                if valid != (not (mask & (1 << i))):
                    raise ValueError('suffix fails to read the selected prefix bit')
                coloring[v] = base[v]
    return len(chosen)


def measure():
    exact = {f'{w}x{l}':residual_widths(w,l) for w,l in ((2,2),(2,3),(3,3),(3,4))}
    checks = {}
    for side in (2,3,4,8,16,32,64):
        order = list(range(side*side))
        counts = [crossing_matching(side, order)]
        for seed in range(16):
            Random(521000+seed).shuffle(order)
            counts.append(crossing_matching(side, order))
        checks[str(side)] = dict(orders=len(counts), smallest_matching=min(counts),
                                 largest_matching=max(counts), guaranteed_bits=side//2)
    return dict(exact=exact, crossing_witnesses=checks)


if __name__ == '__main__':
    io.write(Path(sys.argv[1]), measure())
