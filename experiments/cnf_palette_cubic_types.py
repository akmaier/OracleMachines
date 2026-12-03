"""Count degree-bounded corrections under even translations, affine low terms and shore relabeling."""
from collections import Counter
from itertools import combinations
from math import factorial, prod

from . import cnf_palette_edit_types as orbit


def nonlinear_basis(k, degree):
    return [sum(1 << i for i in indices) for weight in range(2,min(k,degree)+1)
            for indices in combinations(range(k),weight)]


def substitution_columns(k, basis, permutation, translation):
    """Substitute one shore permutation and a translation, modulo all affine monomials."""
    index = {x:i for i,x in enumerate(basis)}
    coordinates = []
    for i,source in enumerate(permutation[:k]):
        terms = [1 << source] if source < k else [1 << j for j in range(k)]
        if translation & (1 << i):
            terms.append(0)
        coordinates.append(terms)
    columns = []
    for support in basis:
        expansion = {0}
        while support:
            bit = support & -support
            support ^= bit
            following = set()
            for a in expansion:
                for b in coordinates[bit.bit_length()-1]:
                    term = a | b
                    if term in following:
                        following.remove(term)
                    else:
                        following.add(term)
            expansion = following
        columns.append(sum(1 << index[term] for term in expansion if term in index))
    return columns


def count_types(k,degree=3):
    """Burnside average using conjugate translations modulo the image of I+permutation."""
    n = k+1
    basis = nonlinear_basis(k,degree)
    total = representatives = 0
    for parts in orbit.integer_partitions(n):
        permutation = []
        for length in parts:
            start = len(permutation)
            permutation.extend((*range(start+1,start+length),start))
        image = {0}
        for i in range(k):
            delta = (1 << i) ^ orbit.permute_upper(1 << i,permutation)
            image.update({x ^ delta for x in image})
        remaining = set(range(1 << k))
        multiplicity = factorial(n)//prod(length**count*factorial(count)
                                          for length,count in Counter(parts).items())
        while remaining:
            translation = min(remaining)
            remaining.difference_update(x ^ translation for x in image)
            columns = substitution_columns(k,basis,permutation,translation)
            nullity = orbit.nullity([v ^ (1 << i) for i,v in enumerate(columns)],len(basis))
            total += multiplicity*len(image)*(1 << nullity)
            representatives += 1
    order = factorial(n)*(1 << k)
    if total%order:
        raise AssertionError('nonintegral degree-bounded type count')
    return dict(inputs=k,degree_cap=degree,types=total//order,
                named_mod_affine=1 << len(basis),affine_actions_checked=representatives)


def direct_types_four():
    """Enumerate truth-table orbits with the existing signed-swap reference."""
    from . import measure_cnf_palette_block_counts as counters
    k = 4
    n = 1 << k
    forms = [sum(((x & a).bit_count()%2) << x for x in range(n)) for a in range(n)]
    degrees = {}
    for table in range(1 << n):
        if table != counters.previous.affine_normalize(table,k,forms):
            continue
        coefficients = [(table >> x) & 1 for x in range(n)]
        for i in range(k):
            for x in range(n):
                if x & (1 << i):
                    coefficients[x] ^= coefficients[x ^ (1 << i)]
        degrees[table] = max((x.bit_count() for x,v in enumerate(coefficients) if v),default=0)
    return counters.types_by_minimum(k,forms,degrees)


def contraction_rank(k, triples):
    """Dimension of the essential linear space of the homogeneous cubic modulo quadratics."""
    pairs = {a|b:1 << i for i,(a,b) in enumerate(combinations((1 << j for j in range(k)),2))}
    rows = [0]*k
    for term in triples:
        bits = term
        while bits:
            bit = bits & -bits
            bits ^= bit
            rows[bit.bit_length()-1] ^= pairs[term ^ bit]
    return k-orbit.nullity(rows,k)


def lookup(columns):
    values = [0]*(1 << len(columns))
    for x in range(1,len(values)):
        bit = x & -x
        values[x] = values[x ^ bit] ^ columns[bit.bit_length()-1]
    return values


def coefficients_from_values(values,k):
    values = values.copy()
    for i in range(k):
        for x in range(1 << k):
            if x & (1 << i):
                values[x] ^= values[x ^ (1 << i)]
    return values


def nearest_quadratics(k, top_terms):
    n = 1 << k
    terms = [0]+[1 << i for i in range(k)]+nonlinear_basis(k,2)
    def truth(term):
        return sum(((x & term) == term) << x for x in range(n))
    changes = [truth(term) for term in terms]
    residual = 0
    for term in top_terms:
        residual ^= truth(term)
    best = residual.bit_count()
    nearest = {residual}
    for i in range(1,1 << len(changes)):
        residual ^= changes[(i & -i).bit_length()-1]
        weight = residual.bit_count()
        if weight < best:
            best = weight
            nearest = {residual}
        elif weight == best:
            nearest.add(residual)

    # Translation preserves the cubic's degree-two coset and Hamming weight.
    # Partition all minimizers by actual truth-table shifts, including inactive axes.
    count = len(nearest)
    orbits = Counter()
    shifts = [(1 << i, truth(1 << i)) for i in range(k)]
    while nearest:
        seed = next(iter(nearest))
        translated = {seed}
        for step,upper in shifts:
            translated |= {((value & upper) >> step) | ((value << step) & upper)
                           for value in translated}
        if not translated <= nearest:
            raise AssertionError('translated minimizer escaped its class')
        nearest.difference_update(translated)
        orbits[len(translated)] += 1
    return best,count,orbits


def tensor_census(k):
    """Explicit GL(k,2) orbits of cubic parts. Lower-degree additions are identified."""
    n = 1 << k
    basis = [x for x in nonlinear_basis(k,3) if x.bit_count()==3]
    size = 1 << len(basis)
    split = len(basis)//2
    low = (1 << split)-1
    # A cyclic axis permutation and one transvection generate GL(k,2). Their
    # conjugates give adjacent additions on a directed cycle; commutators give
    # arbitrary coordinate additions, which generate binary Gaussian elimination.
    actions = []
    for move in ([((x << 1) & (n-1)) | (x >> (k-1)) for x in range(n)],
                 [x ^ ((x & 1) << 1) for x in range(n)]):
        columns = []
        for term in basis:
            coeff = coefficients_from_values([int(x & term == term) for x in move],k)
            columns.append(sum(coeff[t] << i for i,t in enumerate(basis)))
        actions.append((lookup(columns[:split]),lookup(columns[split:])))
    seen = bytearray(size)
    result = []
    for start in range(size):
        if seen[start]:
            continue
        seen[start] = 1
        todo = [start]
        members = 0
        while todo:
            x = todo.pop()
            members += 1
            for left,right in actions:
                moved = left[x & low] ^ right[x >> split]
                if not seen[moved]:
                    seen[moved] = 1
                    todo.append(moved)
        terms = [t for i,t in enumerate(basis) if start & (1 << i)]
        rank = contraction_rank(k,terms)
        distance,count,orbits = nearest_quadratics(k,terms)
        if set(orbits) != {1 << rank}:
            raise AssertionError('translation orbit size disagrees with contraction rank')
        result.append(dict(triples=terms,contraction_rank=rank,named_parts=members,
                           distance=distance,nearest=count,translation_seeds=sum(orbits.values())))
    return dict(inputs=k,classes=result,named_parts=size,
                within_quadratic_edit_radius=sum(row['named_parts'] for row in result if 8*row['distance']<=n))


def direct_shore_orbits(k):
    """Traverse normalized ANFs using generators obtained by acting on truth tables."""
    basis = nonlinear_basis(k,3)
    n = 1 << k
    split = len(basis)//2
    low = (1 << split)-1
    cycle = list(range(1,k+1))+[0]
    swap = list(range(k+1))
    swap[0],swap[1] = swap[1],swap[0]
    actions = []
    for move in ([x ^ 1 for x in range(n)],[orbit.permute_upper(x,cycle) for x in range(n)],
                 [orbit.permute_upper(x,swap) for x in range(n)]):
        columns = []
        for term in basis:
            coeff = coefficients_from_values([int(x & term == term) for x in move],k)
            columns.append(sum(coeff[t] << i for i,t in enumerate(basis)))
        actions.append((lookup(columns[:split]),lookup(columns[split:])))
    seen = bytearray(1 << len(basis))
    count = 0
    for start in range(len(seen)):
        if seen[start]:
            continue
        count += 1
        seen[start] = 1
        todo = [start]
        while todo:
            x = todo.pop()
            for left,right in actions:
                moved = left[x & low] ^ right[x >> split]
                if not seen[moved]:
                    todo.append(moved)
                    seen[moved] = 1
    return dict(inputs=k,normalized_tables=len(seen),types=count)
