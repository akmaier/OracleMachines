"""Run geometry for the single marked pair in a signed cycle."""
from dataclasses import dataclass
from itertools import groupby
from math import factorial, gcd


def marked_runs(word):
    """Lengths from the odd X run immediately after the mark to the odd Y run before it."""
    runs = [sum(1 for _ in group) * 2 for _, group in groupby(word)]
    if not word:
        return (1, 1)
    if word[0] == 0:
        runs[0] += 1
    else:
        runs.insert(0, 1)
    if word[-1] == 1:
        runs[-1] += 1
    else:
        runs.append(1)
    return tuple(runs)


def suffix_from_runs(runs):
    """Remove the two marked half-letters and read the free pairs."""
    return tuple(j % 2 for j, length in enumerate(runs) for _ in range(length//2))


def primitive_suffix(word):
    runs = marked_runs(word)
    scale = gcd(*runs)
    if scale == 1:
        return 1, word
    return scale, suffix_from_runs(tuple(length//scale for length in runs))


def inflate_suffix(word, scale):
    if scale < 1 or scale % 2 == 0:
        raise ValueError('the inflation factor must be positive and odd')
    half = scale//2
    return (0,)*half+tuple(bit for bit in word for _ in range(scale))+(1,)*half


@dataclass(frozen=True)
class RunInventory:
    odd: tuple
    even: tuple

    @property
    def candidate_orbits(self):
        half = len(self.even)//2
        sizes = [sum(1 for _ in group) for _, group in groupby(self.even)]
        orders, palindromes = factorial(2*half), factorial(half)
        for size in sizes:
            orders //= factorial(size)
            palindromes = 0 if size % 2 else palindromes//factorial(size//2)
        return orders if self.odd[0] != self.odd[1] else (orders+palindromes)//2


def isolated_pair_sums(inventory, work):
    """Pair sums identify their summands and cannot equal a sum of any other subset size."""
    lengths = inventory.odd+inventory.even
    work.charge(4*len(lengths))
    if len(lengths) < 4 or len(set(lengths)) != len(lengths) or 2*max(lengths) >= 3*min(lengths):
        return None
    pairs = {}
    for i, a in enumerate(lengths):
        for b in lengths[i+1:]:
            work.charge(3)
            if a+b in pairs:
                return None
            pairs[a+b] = (a, b)
    return pairs


def order_from_interval_row(inventory, pairs, row, work):
    """Recover the cyclic order from isolated pair sums and the signed interval row."""
    neighbors = {length: [] for length in inventory.odd+inventory.even}
    for degree, (a, b) in pairs.items():
        value = row.get(degree, 0)
        work.charge(4)
        if value == 1:
            neighbors[a].append(b)
            neighbors[b].append(a)
        elif value:
            return None
    first, last = inventory.odd
    if any(len(adjacent) != 2 for adjacent in neighbors.values()) or last not in neighbors[first]:
        return None
    ordered = []
    previous, current = last, first
    while True:
        work.charge(5)
        ordered.append(current)
        a, b = neighbors[current]
        previous, current = current, (b if a == previous else a)
        if current == first:
            break
    return tuple(ordered) if len(ordered) == len(neighbors) else None


def signed_interval_row(runs, work):
    """Signed counts of proper cyclic intervals by their sum, with both constant terms."""
    count = len(runs)
    row = {0: count//2, sum(runs): count//2}
    for i in range(count):
        length = 0
        work.charge(6*(count-1))
        for width in range(1, count):
            length += runs[(i+width-1) % count]
            row[length] = row.get(length, 0)+(1 if width % 2 == 0 else -1)
    return {i: v for i, v in row.items() if v}


def separated_band_word(band, n, sign, work):
    """Recognize distinct, isolated two-run sums and verify the whole observed diagonal."""
    count = 2*(n+sign*band[0]//4)
    work.charge(5)
    if count < 4 or count*(count-1)//2 > 2*n:
        return None
    work.charge(12*n)
    row = {}
    previous = older = 0
    for i in range(2*n+1):
        value = 0
        if i < len(band):
            value = (n if i % 2 == 0 else 0)+sign*(band[i] if i % 2 == 0 else -band[i])//4
        weight = value-2*previous+older
        if weight:
            row[i] = weight
        previous, older = value, previous
    minimum = next((i for i in row if i > 0), 2*n)
    short = [i for i in row if 0 < i < 2*minimum]
    if len(short) != count or sum(short) != 2*n or any(row[i] != -1 for i in short):
        return None
    odd = tuple(i for i in short if i % 2)
    if len(odd) != 2:
        return None
    inventory = RunInventory(odd, tuple(i for i in short if i % 2 == 0))
    pairs = isolated_pair_sums(inventory, work)
    if pairs is None:
        return None
    runs = order_from_interval_row(inventory, pairs, row, work)
    if runs is None or signed_interval_row(runs, work) != row:
        return None
    work.charge(n+len(row))
    return suffix_from_runs(runs)
