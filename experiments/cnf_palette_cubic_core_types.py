"""Count rank-three cubic top parts under the physical shore permutations."""
from collections import Counter
from itertools import permutations

from . import cnf_palette_cubic_types as types


def affine_cycles(d):
    n = 1 << d
    classes = Counter()
    for columns in permutations(range(1,n),d):
        images = types.lookup(columns)
        if len(set(images))!=n:
            continue
        for offset in range(n):
            seen = set()
            lengths = []
            for x in range(n):
                if x in seen:
                    continue
                length = 0
                while x not in seen:
                    seen.add(x)
                    length += 1
                    x = images[x] ^ offset
                lengths.append(length)
            classes[tuple(sorted(lengths))] += 1
    return classes


def multiset_orbits(d,limit):
    cycles = affine_cycles(d)
    totals = [0]*(limit+1)
    for lengths,multiplicity in cycles.items():
        fixed = [1]+[0]*limit
        for length in lengths:
            for n in range(length,limit+1):
                fixed[n] += fixed[n-length]
        for n,value in enumerate(fixed):
            totals[n] += multiplicity*value
    order = sum(cycles.values())
    if any(v%order for v in totals):
        raise AssertionError('nonintegral orbit count')
    return [v//order for v in totals]


def rank_three_counts(limit):
    all_types = multiset_orbits(3,limit)
    proper = multiset_orbits(2,limit)
    return [a-b for a,b in zip(all_types,proper)]


def direct_physical(k):
    """Build the GL orbit of one product, then split it using actual shore actions."""
    n = 1 << k
    basis = [t for t in types.nonlinear_basis(k,3) if t.bit_count()==3]
    def action(move):
        columns = []
        for term in basis:
            coeff = types.coefficients_from_values([int(x & term == term) for x in move],k)
            columns.append(sum(coeff[t] << i for i,t in enumerate(basis)))
        return [types.lookup(columns[i:i+8]) for i in range(0,len(columns),8)]
    def walk(start,actions):
        visited = {start}
        todo = [start]
        while todo:
            x = todo.pop()
            for tables in actions:
                moved = 0
                for i,table in enumerate(tables):
                    moved ^= table[(x >> (8*i)) & 255]
                if moved not in visited:
                    visited.add(moved)
                    todo.append(moved)
        return visited
    general = [action([((x << 1) & (n-1)) | (x >> (k-1)) for x in range(n)]),
               action([x ^ ((x & 1) << 1) for x in range(n)])]
    shores = list(range(k+1))
    swap = shores.copy()
    swap[0],swap[1] = swap[1],swap[0]
    physical = [action([types.orbit.permute_upper(x,p) for x in range(n)])
                for p in (shores[1:]+[0],swap)]
    remaining = walk(1,general)
    named = len(remaining)
    count = 0
    while remaining:
        group = walk(next(iter(remaining)),physical)
        if not group <= remaining:
            raise AssertionError('physical orbit escaped')
        count += 1
        remaining.difference_update(group)
    return dict(inputs=k,named=named,types=count)
