"""Count quadratic types decorated by up to three point exceptions modulo all shore names."""
from collections import Counter
from itertools import combinations
from math import factorial, prod


def nullity(rows, dimension):
    pivots = {}
    for value in rows:
        while value:
            i = value.bit_length()-1
            if i not in pivots:
                pivots[i] = value
                break
            value ^= pivots[i]
    return dimension-len(pivots)


def integer_partitions(total, smallest=1):
    if not total:
        yield ()
    for part in range(smallest,total+1):
        for rest in integer_partitions(total-part,part):
            yield (part,*rest)


def permute_upper(x, perm):
    k = len(perm)-1
    even = x | ((x.bit_count()%2) << k)
    return sum(((even >> perm[i]) & 1) << i for i in range(k))


def count_types(k):
    """Burnside on the switching class and the translation class of the edit set."""
    n = k+1
    pairs = list(combinations(range(k),2))
    basis = {edge:1 << i for i,edge in enumerate(pairs)}
    total = [0]*4
    for parts in integer_partitions(n):
        perm = []
        for length in parts:
            start = len(perm)
            perm.extend((*range(start+1,start+length),start))
        graph_rows = []
        for i,j in pairs:
            triangle = (perm[i],perm[j],perm[k])
            transformed = sum(basis.get(tuple(sorted(e)),0) for e in combinations(triangle,2))
            graph_rows.append(basis[i,j] ^ transformed)
        graphs = 1 << nullity(graph_rows,len(pairs))

        axes = [1 << i for i in range(k)]
        once = [permute_upper(x,perm) for x in axes]
        twice = [permute_upper(x,perm) for x in once]
        fixed = 1 << nullity([u ^ v for u,v in zip(axes,once)],k)
        fixed_square = 1 << nullity([u ^ w for u,w in zip(axes,twice)],k)
        order_three = 1 << nullity([u ^ v ^ w for u,v,w in zip(axes,once,twice)],k)
        # Ordered independent bases intertwining the permutation with each of
        # the 1 identity, 3 transpositions and 2 three-cycles of GL(2,2).
        bases = (fixed-1)*(fixed-2) + 3*(fixed_square-fixed) + 2*(order_three-1)
        if bases%6:
            raise AssertionError('nonintegral invariant subspace count')
        multiplicity = factorial(n)//prod(length**count*factorial(count)
                                          for length,count in Counter(parts).items())
        for t,marks in enumerate((1,1,fixed-1,bases//6)):
            total[t] += multiplicity*graphs*marks
    valid = min(3,((1 << (k-2))-1)//2)
    if any(v % factorial(n) for v in total):
        raise AssertionError('nonintegral orbit count')
    return dict(inputs=k,types_by_edit_count=[v//factorial(n) for v in total[:valid+1]])


def direct_orbits(k):
    """Independent enumeration by relabeling truth tables and marked upper points."""
    n = 1 << k
    pairs = list(combinations(range(k),2))
    num_graphs = 1 << len(pairs)
    monomials = [sum((((x >> i) & (x >> j)) & 1) << x for x in range(n)) for i,j in pairs]
    truth = [0]*num_graphs
    for g in range(1,num_graphs):
        bit = g & -g
        truth[g] = truth[g ^ bit] ^ monomials[bit.bit_length()-1]
    generators = []
    for i in range(k):
        perm = list(range(k+1))
        perm[i],perm[i+1] = perm[i+1],perm[i]
        move = [permute_upper(x,perm) for x in range(n)]
        graphs = []
        for table in truth:
            values = [(table >> x) & 1 for x in move]
            graphs.append(sum((values[(1 << a)|(1 << b)] ^ values[1 << a] ^ values[1 << b] ^ values[0]) << j
                              for j,(a,b) in enumerate(pairs)))
        generators.append((move,graphs))

    valid = min(3,((1 << (k-2))-1)//2)
    result = []
    for t in range(valid+1):
        if t < 2:
            marks = [()]
        elif t == 2:
            marks = [(x,) for x in range(1,n)]
        else:
            marks = sorted({tuple(sorted((x,y,x ^ y))) for x,y in combinations(range(1,n),2)})
        mark_index = {mark:i for i,mark in enumerate(marks)}
        actions = [(graphs,[mark_index[tuple(sorted(move[x] for x in mark))] for mark in marks])
                   for move,graphs in generators]
        width = len(marks)
        seen = bytearray(num_graphs*width)
        orbits = 0
        for start in range(len(seen)):
            if seen[start]:
                continue
            seen[start] = 1
            orbits += 1
            todo = [start]
            while todo:
                g,m = divmod(todo.pop(),width)
                for graphs,moved_marks in actions:
                    other = graphs[g]*width + moved_marks[m]
                    if not seen[other]:
                        seen[other] = 1
                        todo.append(other)
        result.append(orbits)
    return dict(inputs=k,types_by_edit_count=result)
