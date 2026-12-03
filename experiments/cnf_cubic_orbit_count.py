"""Count binary cubic top parts modulo linear substitution by Burnside's lemma."""
from collections import Counter
from itertools import combinations
from math import prod


def polynomial_product(a, b):
    value = 0
    while b:
        if b & 1:
            value ^= a
        b >>= 1
        a <<= 1
    return value


def irreducibles(n):
    """Irreducible monic binary polynomials with nonzero constant coefficient."""
    def divides(divisor,value):
        while value.bit_length() >= divisor.bit_length():
            value ^= divisor << (value.bit_length()-divisor.bit_length())
        return value==0

    result = []
    for degree in range(1, n+1):
        for candidate in range((1 << degree)+1, 1 << (degree+1), 2):
            if not any(divides(divisor,candidate) for divisor in result
                       if 2*(divisor.bit_length()-1)<=degree):
                result.append(candidate)
    return result


def primary_blocks(n):
    # A companion block for p^j has dimension j degree(p). A multiset of
    # these blocks is one rational canonical form for an invertible matrix.
    available = []
    for p in irreducibles(n):
        d = p.bit_length()-1
        power = 1
        for j in range(1, n//d+1):
            power = polynomial_product(power, p)
            available.append((d*j,p,j,power))
    available.sort()

    def extend(remaining, start, blocks):
        if not remaining:
            yield tuple(blocks)
        for i in range(start,len(available)):
            width,p,j,power = available[i]
            if width > remaining:
                break
            blocks.append((p,j,power))
            yield from extend(remaining-width,i,blocks)
            blocks.pop()
    yield from extend(n,0,[])


def centralizer(blocks):
    """Count invertible endomorphisms of the direct sum of primary modules."""
    counts = Counter((p,j) for p,j,_ in blocks)
    exponent = sum((p.bit_length()-1)*min(a,b) for p,a,_ in blocks for q,b,_ in blocks if p==q)
    odd = 1
    for (p,_),multiplicity in counts.items():
        d = p.bit_length()-1
        for j in range(1,multiplicity+1):
            exponent -= d*j
            odd *= (1 << (d*j))-1
    return odd << exponent


def fixed_cubic_dimension(n, blocks):
    columns = []
    for _,_,power in blocks:
        width = power.bit_length()-1
        start = len(columns)
        columns.extend(1 << (start+i) for i in range(1,width))
        columns.append((power ^ (1 << width)) << start)
    supports = [tuple(i for i in range(n) if c & (1 << i)) for c in columns]
    triples = {sum(1 << a for a in t):i for i,t in enumerate(combinations(range(n),3))}
    pivots = {}
    for i,j,k in combinations(range(n),3):
        value = 1 << triples[(1 << i)|(1 << j)|(1 << k)]
        for a in supports[i]:
            for b in supports[j]:
                for c in supports[k]:
                    if a!=b and a!=c and b!=c:
                        value ^= 1 << triples[(1 << a)|(1 << b)|(1 << c)]
        while value:
            pivot = value.bit_length()-1
            if pivot not in pivots:
                pivots[pivot] = value
                break
            value ^= pivots[pivot]
    return len(triples)-len(pivots)


def count_orbits(n):
    order = prod((1 << n)-(1 << i) for i in range(n))
    masses = Counter()
    classes = 0
    for blocks in primary_blocks(n):
        size,remainder = divmod(order,centralizer(blocks))
        if remainder:
            raise AssertionError('nonintegral conjugacy class')
        masses[fixed_cubic_dimension(n,blocks)] += size
        classes += 1
    count,remainder = divmod(sum(size << dim for dim,size in masses.items()),order)
    if remainder or sum(masses.values())!=order:
        raise AssertionError('incomplete conjugacy classes in the Burnside sum')
    return dict(conjugacy_classes=classes,group_order=order,orbits=count,
                fixed_dimension_masses=dict(sorted(masses.items())))
