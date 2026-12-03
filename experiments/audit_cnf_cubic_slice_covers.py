"""Independently verify the slice inequalities from Boolean truth tables and count the orbits."""
from collections import Counter
from functools import lru_cache
from itertools import combinations
from math import prod

from . import cnf_palette_cubic_transport as transport
from . import cnf_palette_cubic_types as types
from . import measure_cnf_palette_cubic_core as previous


def span(columns):
    points = [0]
    for c in columns:
        points.extend([v^c for v in points])
    return points


def table_of(values):
    return sum(int(v)<<i for i,v in enumerate(values))


def coordinates(d):
    return [1<<i for i in range(d)]


def derivative_twists(truth,rank,pairs,*,essential=True):
    # Use low pivots, independent of the production section, and read every derivative at points.
    pivots = {}
    for b in coordinates(rank):
        derivative = [v^truth[x^b] for x,v in enumerate(truth)]
        vector = table_of(derivative[0]^derivative[a]^derivative[c]^derivative[a|c] for a,c in pairs)
        while vector:
            p = (vector & -vector).bit_length()-1
            if p not in pivots:
                pivots[p] = vector
                break
            vector ^= pivots[p]
    if essential and len(pivots)!=rank:
        raise ValueError('expected an essential cubic')
    return [a|b for i,(a,b) in enumerate(pairs) if i not in pivots]


@lru_cache(maxsize=None)
def characters(d):
    return [table_of((x&a).bit_count()%2 for x in range(1<<d)) for a in range(1<<d)]


def remove_affine(table,d):
    const = table&1
    slope = sum(b for b in coordinates(d) if ((table>>b)&1)^const)
    return table ^ characters(d)[slope] ^ (((1<<(1<<d))-1) if const else 0)


@lru_cache(maxsize=None)
def slice_metrics(table,d):
    n = 1<<d
    vals = [(table>>x)&1 for x in range(n)]
    pairs = [a|b for a,b in combinations(coordinates(d),2) if vals[a|b]]
    if any(v!=sum((p&x)==p for p in pairs)%2 for x,v in enumerate(vals)):
        raise ValueError('nonquadratic slice in the pointwise audit')
    cap = max(abs(n-2*(table^c).bit_count()) for c in characters(d))
    radical = tuple(v for v in range(n) if all((vals[x^v]^e)==vals[v] for x,e in enumerate(vals)))
    return cap,radical


def audit_cover(proof):
    rank = proof['rank']
    n = 1<<rank
    truth = [sum((x&t)==t for t in proof['terms'])%2 for x in range(n)]
    free = derivative_twists(truth,rank,list(combinations(coordinates(rank),2)))
    left = list(range(1<<len(free)))
    optimum = proof['bias']
    for directions in proof['cuts']:
        points = span(directions)
        d = len(directions)
        if len(set(points))!=len(points) or any(x<0 or x>=n for x in points):
            raise ValueError('invalid data subspace')
        todo = set(range(n))
        bases = []
        while todo:
            origin = min(todo)
            coset = [x^origin for x in points]
            todo.difference_update(coset)
            bases.append(remove_affine(table_of(truth[x] for x in coset),d))
        restrictions = span([remove_affine(table_of((x&t)==t for x in points),d) for t in free])
        accepted = {}
        remaining = []
        for code in left:
            twist = restrictions[code]
            if twist not in accepted:
                slices = [slice_metrics(base^twist,d) for base in bases]
                cap = sum(v for v,_ in slices)
                valid = cap<optimum
                if cap==optimum:
                    generated = {0}
                    for _,radical in slices:
                        generated = {a^b for a in generated for b in radical}
                    valid = len(generated)==len(points)
                accepted[twist] = valid
            if not accepted[twist]:
                remaining.append(code)
        left = remaining
    if left:
        raise ValueError(f'pointwise verifier left {len(left)} uncertified twists')
    # Directly check an attaining local quadratic, supplied independently of the cuts.
    error = sum(v^(sum((x&t)==t for t in proof['attaining_quadratic'])%2) for x,v in enumerate(truth))
    if any(t < 0 or t >= n or t.bit_count()>2 for t in proof['attaining_quadratic']) or n-2*error!=optimum:
        raise ValueError('invalid attaining quadratic')
    return dict(local_classes=1<<len(free),attaining_errors=error)


def stabilizer_bound(law):
    """Bound the number of linear maps fixing the tensor by successively fixing a basis."""
    table,colors = transport.contraction_table(law,previous.meter())
    spectrum = sorted(Counter(colors).items())
    rank = len(law.forms)
    n = 1<<rank
    frame,indices = [],[]
    fixed = {0}
    for _ in range(rank):
        palette = {}
        colors = [palette.setdefault((c,tuple((v&table[a][b]).bit_count()%2
                   for a,b in combinations(frame,2))),len(palette)) for v,c in enumerate(colors)]
        while True:
            palette = {}
            refined = []
            for v,c in enumerate(colors):
                neighbors = Counter((s,colors[v^w],table[v][w]==0) for w,s in enumerate(colors))
                key = (c,tuple(sorted(neighbors.items())))
                refined.append(palette.setdefault(key,len(palette)))
            count = len(set(colors))
            colors = refined
            if count==len(palette):
                break
        sizes = Counter(colors)
        point = min(set(range(n))-fixed,key=lambda v:(sizes[colors[v]],v))
        indices.append(sizes[colors[point]])
        frame.append(point)
        colors[point] = len(palette)
        fixed.update([u^point for u in fixed])
    return dict(radical_sizes=spectrum,fixed_basis=frame,index_bounds=indices,order_bound=prod(indices))


def seven_bit_census(catalog):
    order = prod(128-(1<<i) for i in range(7))
    lower = []
    for row in types.tensor_census(6)['classes']:
        r = row['contraction_rank']
        # Lift the unique essential covector space from ambient dimension six to seven.
        numerator = row['named_parts']*prod(128-(1<<i) for i in range(r))
        denominator = prod(64-(1<<i) for i in range(r))
        count,remainder = divmod(numerator,denominator)
        if remainder:
            raise AssertionError('nonintegral embedding count')
        family,matched = 'quadratic',0
        if r:
            local = previous.core.factor(previous.core.anf.Polynomial(7,row['triples']),previous.meter())
            for family,donor in catalog.items():
                matched = transport.tensor_map(donor,local,previous.meter())
                if matched is not None:
                    run = previous.meter()
                    images = transport.symmetry.point_images(matched,r,run)
                    axes = transport.symmetry.minima.truth_axes(r,run)
                    transport.symmetry.quadratic_delta(donor,images,axes,run,other=local)
                    break
            else:
                raise AssertionError('missing slice proof for a lifted six-bit class')
        lower.append(dict(terms=row['triples'],essential_rank=r,named_parts=count,
                          family=family,verified_map=matched))
    high = {}
    spectra = set()
    for name,law in catalog.items():
        if len(law.forms)!=7:
            continue
        data = stabilizer_bound(law)
        profile = tuple(data['radical_sizes'])
        if profile in spectra:
            raise AssertionError('contraction invariants fail to distinguish these two named donors')
        spectra.add(profile)
        count,remainder = divmod(order,data['order_bound'])
        if remainder:
            raise AssertionError('stabilizer upper bound did not give an exact orbit count')
        high[name] = dict(data,named_parts=count)
    total = sum(row['named_parts'] for row in [*lower,*high.values()])
    if total!=1<<35:
        raise AssertionError('disjoint orbit lower bounds do not exhaust the tensor space')
    return dict(GL_order=order,lower_rank_classes=lower,essential_rank_seven=high,named_parts=total)
