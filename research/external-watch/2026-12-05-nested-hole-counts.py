"""Count the models of a whole list-pigeonhole CNF after bounded hole deletion."""
from collections import Counter
from itertools import combinations, product
from math import comb
from random import Random


def chart(source, variables):
    """Recognize disjoint positive row clauses and complete negative hole cliques."""
    neighbors = {}
    rows = []
    seen = set()
    for clause in {frozenset(c) for c in source}:
        if any(abs(v) > variables or v == 0 for v in clause):
            return None
        if all(v > 0 for v in clause):
            if seen & clause:
                return None
            seen.update(clause)
            rows.append(clause)
        elif len(clause) == 2 and max(clause) < 0:
            a, b = (-v for v in clause)
            neighbors.setdefault(a, set()).add(b)
            neighbors.setdefault(b, set()).add(a)
        else:
            return None
    if neighbors.keys() - seen:
        return None
    column = {}
    holes = 0
    for v in sorted(seen):
        if v in column:
            continue
        clique = neighbors.get(v, set()) | {v}
        if any(neighbors.get(w, set()) != clique - {w} for w in clique):
            return None
        column.update((w, 1 << holes) for w in clique)
        holes += 1
    domains = []
    for row in rows:
        bits = {column[v] for v in row}
        if len(bits) != len(row):
            return None
        domains.append(sum(bits))
    return tuple(sorted(domains)), variables - len(seen)


def exception_mask(domains, budget, removed=0):
    """Branch on the columns of an induced pair of incomparable row differences."""
    for a, b in combinations(domains, 2):
        x, y = a & ~b & ~removed, b & ~a & ~removed
        if x and y:
            if budget:
                for bit in (x & -x, y & -y):
                    result = exception_mask(domains, budget-1, removed | bit)
                    if result is not None:
                        return result
            return None
    return removed


def subsets(mask):
    part = mask
    while part:
        yield part
        part = (part-1) & mask
    yield 0


def count(domains, exceptions):
    """A state records the ordinary occupancy count and the named exceptional holes."""
    table = {(0, 0): 1}
    peak = 1
    updates = 0
    previous = 0
    for row in sorted(domains, key=lambda a: (a & ~exceptions).bit_count()):
        ordinary = row & ~exceptions
        assert previous & ~ordinary == 0
        previous = ordinary
        following = Counter()
        for (used, mask), ways in table.items():
            free = ordinary.bit_count() - used
            for added in subsets(row & exceptions & ~mask):
                for t in range(int(added == 0), free+1):
                    following[used+t, mask | added] += ways * comb(free, t)
                    updates += 1
        table = following
        peak = max(peak, len(table))
    return sum(table.values()), peak, updates


def literal_count(clauses, n):
    positive = [sum(1 << (x-1) for x in c) for c in clauses if all(x > 0 for x in c)]
    negative = [sum(1 << (-x-1) for x in c) for c in clauses if c and max(c) < 0]
    return sum(all(bits & row for row in positive) and all(bits & pair != pair for pair in negative)
               for bits in range(1 << n))


def encode(domains, holes, rng):
    labels = list(range(1, 1 + sum(row.bit_count() for row in domains)))
    rng.shuffle(labels)
    slots = [[] for _ in range(holes)]
    clauses = []
    for row in domains:
        clause = []
        for h in range(holes):
            if row >> h & 1:
                var = labels.pop()
                clause.append(var)
                slots[h].append(-var)
        rng.shuffle(clause)
        clauses.append(tuple(clause))
    clauses.extend(pair for slot in slots for pair in combinations(slot, 2))
    rng.shuffle(clauses)
    return clauses, sum(map(len, slots))


def explicit_occupancies(domains):
    table = {0: 1}
    peak = 1
    updates = 0
    for row in domains:
        following = Counter()
        for mask, ways in table.items():
            for added in subsets(row & ~mask):
                if added:
                    following[mask | added] += ways
                    updates += 1
        table = following
        peak = max(peak, len(table))
    return sum(table.values()), peak, updates


def main():
    rng = Random(1205)
    histogram = Counter()
    for domains in product(range(16), repeat=3):
        clauses, n = encode(domains, 4, rng)
        rows, free = chart(clauses, n)
        assert free == 0
        # An independent four-hole scan finds the minimum deletion count.
        optimal = min(mask.bit_count() for mask in range(16)
                      if all(not (a & ~b & ~mask and b & ~a & ~mask)
                             for a, b in combinations(domains, 2)))
        if optimal:
            assert exception_mask(rows, optimal-1) is None
        exc = exception_mask(rows, optimal)
        assert exc is not None and exc.bit_count() == optimal
        assert count(rows, exc)[0] == literal_count(clauses, n)
        histogram[optimal] += 1
    print("All 3-by-4 incidence matrices by minimum exceptional holes:", dict(sorted(histogram.items())))
    for bad in ([(1, 2), (2, 3)], [(1,), (2,), (3,), (-1, -2), (-2, -3)],
                [(1, 2), (-1, -2)], [(1,), (-1, 2)]):
        assert chart(bad, 3) is None
    rows, free = chart([(1, 2)], 3)
    assert count(rows, 0)[0] << free == 6
    for holes, rows in ((8, 4), (12, 6), (64, 32)):
        domains = [(1 << holes)-1]*rows
        clauses, n = encode(domains, holes, rng)
        observed, free = chart(clauses, n)
        assert free == 0 and exception_mask(observed, 0) == 0
        value, peak, updates = count(observed, 0)
        reference = sum((-1)**j * comb(rows, j) * (1+rows-j)**holes for j in range(rows+1))
        assert reference == value
        print("complete dimensions, count bits, peak states, updates:", rows, holes, value.bit_length(), peak, updates)
        if holes <= 12:
            full, full_peak, full_updates = explicit_occupancies(observed)
            assert full == value
            print("explicit peak states and updates:", full_peak, full_updates)
    mixed = [(1 << size)-1 | flags << 10 for size, flags in zip((2, 3, 5, 6, 9, 10), (3, 1, 2, 3, 0, 1))]
    clauses, n = encode(mixed, 12, rng)
    rows, free = chart(clauses, n)
    assert free == 0 and exception_mask(rows, 1) is None
    exceptions = exception_mask(rows, 2)
    assert exceptions is not None
    # Give both arms the same row order, including for rows of equal reduced size.
    order = sorted(rows, key=lambda a: (a & ~exceptions).bit_count())
    value, peak, updates = count(order, exceptions)
    full, full_peak, full_updates = explicit_occupancies(order)
    assert value == full
    print("two-exception total, compressed peak/updates, explicit peak/updates:",
          value, peak, updates, full_peak, full_updates)
    # One incomparable pair remains distinguishable even after using a single hole.
    assert [(1 << (6 & ~used).bit_count())-1 for used in (1, 2)] == [3, 1]
    responses = {tuple(int(not used & (1 << j)) for j in range(8)) for used in range(256)}
    assert len(responses) == 256


if __name__ == "__main__":
    main()
