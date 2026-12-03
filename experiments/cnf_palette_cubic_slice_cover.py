"""Certify strict separation using different quadratic slices for different local twists."""
from itertools import combinations

from . import cnf_palette_cubic_phase_certificate as phase

core = phase.core
minima = phase.sums.minima
workspace = phase.sums.workspace


def linear_images(columns):
    values = [0]
    for column in columns:
        values += [v ^ column for v in values]
    return values


def polar_table(d, meter):
    """For every polar matrix on a slice, compute its correlation cap and radical basis."""
    bits = [1 << i for i in range(d)]
    pairs = [a|b for a,b in combinations(bits,2)]
    table = []
    size = 1 << len(pairs)
    meter.reserve(size*(d+6)+(1<<d)*5+16)
    for code in range(size):
        rows = [0]*d
        for i,pair in enumerate(pairs):
            if code & (1<<i):
                a = pair & -pair
                b = pair ^ a
                rows[a.bit_length()-1] ^= b
                rows[b.bit_length()-1] ^= a
        kernel = {}
        for vector,image in enumerate(linear_images(rows)):
            if not image:
                core.insert_row(kernel,vector,meter,1)
        meter.visit('tabulate_slice_radicals',len(pairs)*9+(1<<d)*6+d*3)
        table.append((1 << ((d+len(kernel))//2),tuple(kernel.values())))
    return table


def cut_data(truth, rank, directions, free_pairs, meter):
    """Validate the entire first slice, then obtain all coset polars and twist restrictions."""
    d = len(directions)
    if not 0 < d < rank or any(not 0 < v < 1<<rank for v in directions):
        raise ValueError('invalid slice directions')
    basis = {}
    for v in directions:
        core.insert_row(basis,v,meter,1)
    if len(basis)!=d:
        raise ValueError('dependent slice directions')
    complements = []
    for i in range(rank):
        before = len(basis)
        core.insert_row(basis,1<<i,meter,1)
        if len(basis)>before:
            complements.append(1<<i)
    points = linear_images(directions)
    coeff = [truth[x] for x in points]
    for i in range(d):
        bit = 1<<i
        for j in range(len(points)):
            if j&bit:
                coeff[j] ^= coeff[j^bit]
    meter.visit('verify_quadratic_slice',(1<<d)*(6+d*4))
    if any(v and j.bit_count()>2 for j,v in enumerate(coeff)):
        return None
    # Translating a cubic changes it by a quadratic, so all cosets have degree at most two.
    pairs = [(directions[i],directions[j]) for i,j in combinations(range(d),2)]
    polars = []
    for x in linear_images(complements):
        meter.visit('read_coset_polar',len(pairs)*13+4)
        polars.append(sum((truth[x]^truth[x^a]^truth[x^b]^truth[x^a^b])<<j
                          for j,(a,b) in enumerate(pairs)))
    columns = []
    for f in free_pairs:
        meter.visit('restrict_quadratic_twist',len(pairs)*12+3)
        columns.append(sum((int((a&f)==f)^int((b&f)==f)^int(((a^b)&f)==f))<<j
                           for j,(a,b) in enumerate(pairs)))
    return polars,columns


def slice_bound(code, polars, table, dimension, optimum, meter):
    rows = [table[code^p] for p in polars]
    meter.visit('bound_quadratic_slices',len(rows)*8+3)
    bound = sum(cap for cap,_ in rows)
    if bound!=optimum:
        return bound,bound<optimum
    span = {}
    for _,kernel in rows:
        for v in kernel:
            core.insert_row(span,v,meter,1)
    return bound,len(span)==dimension


def compile_cover(law, certificate, meter):
    """Check every local twist and recover all nearest errors modulo input translations."""
    rank = len(law.forms)
    n = 1<<rank
    optimum = certificate['bias']
    if certificate['rank']!=rank or set(law.triples)!=set(certificate['terms']) or not 0<optimum<=n:
        raise ValueError('invalid cubic slice certificate')
    with workspace(meter):
        meter.reserve(12*n+64)
        axes,_,pairs,cubic = phase.quadratic_coordinates(law,meter)
        free = [(1<<i)|(1<<j) for i,j in pairs]
        size = 1<<len(free)
        meter.reserve(4*size)
        truth = [(cubic>>v)&1 for v in range(n)]
        left = list(range(size))
        tight = []
        tables = {}
        records = []
        for directions in certificate['cuts']:
            d = len(directions)
            with workspace(meter):
                meter.reserve(n*(rank+9)+len(free)*8)
                data = cut_data(truth,rank,directions,free,meter)
            if data is None:
                raise ValueError('slice has nonzero cubic part')
            if d not in tables:
                tables[d] = polar_table(d,meter)
            polars,columns = data
            mid = len(columns)//2
            with workspace(meter):
                meter.reserve((1<<mid)+(1<<(len(columns)-mid))+5*len(tables[d])+n*(rank+9))
                low,high = linear_images(columns[:mid]),linear_images(columns[mid:])
                meter.visit('tabulate_twist_restrictions',6*(len(low)+len(high)))
                bounds = {}
                remaining = []
                first_tight = 0
                for code in left:
                    j = low[code & (len(low)-1)] ^ high[code>>mid]
                    meter.visit('cover_one_local_twist',12)
                    if j not in bounds:
                        bounds[j] = slice_bound(j,polars,tables[d],d,optimum,meter)
                    value,proved = bounds[j]
                    if not proved:
                        remaining.append(code)
                    elif value==optimum:
                        tight.append(code)
                        first_tight += 1
                records.append(dict(dimension=d,certified=len(left)-len(remaining),tight=first_tight))
                left = remaining
        if left:
            raise ValueError(f'{len(left)} local twists lack a strict separation proof')
        slopes = phase.symmetry.parity_tables(axes,meter)
        seeds = []
        whole = (1<<n)-1
        for code in sorted(tight):
            base = phase.representative_truth(code,cubic,pairs,axes,meter)
            meter.visit('extract_slice_optima',n*(8+3*((n+63)//64)))
            for linear in slopes:
                error = base ^ linear
                correlation = n-2*error.bit_count()
                if abs(correlation)==optimum:
                    meter.reserve(3+(n+63)//64)
                    seeds.append(error if correlation>0 else whole^error)
        if not seeds:
            raise ValueError('the claimed optimum is unattained')
        distance = ((n-optimum)//2) << (law.arity-1-rank)
        return minima.NearestQuadratics(law,distance,tuple(seeds),0),dict(
            classes=size,possible_tight=len(tight),cuts=records)
