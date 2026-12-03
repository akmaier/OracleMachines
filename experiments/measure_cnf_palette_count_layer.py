"""Verify anonymous counting laws, their identifiable parameters, and signed SAT costs."""
from argparse import ArgumentParser
from itertools import product
from pathlib import Path
from random import Random

from . import cnf_palette_count_layer as counting
from . import measure_cnf_palette_latin_tree as earlier

base = earlier.previous
meter = earlier.prior.meter
SCHEMES = ('explicit', 'latin-tree', 'count-layer')
SIGNED = [(3,0),(3,1),(4,1),(4,2),(4,3),(4,'parity'),
          (4,'one flip'),(4,'two flips'),(4,'one row'),(5,0),(5,2),(5,4),(5,'two flips')]


def fixture(k, kind, seed):
    rng = Random(seed)
    labels = rng.sample(range(4*(k+1)), 4*(k+1))
    rows = []
    for data in product(range(4), repeat=k):
        upper = [v//2 for v in data]
        weight = sum(upper)
        low = sum(v%2 for v in data) % 2
        if kind != 'parity':
            target = kind if isinstance(kind,int) else k//2
            low ^= weight == target
        if kind in ('one flip','two flips'):
            low ^= weight == 0 or (kind == 'two flips' and weight == 1 and upper[0])
        if kind == 'one row' and not any(data):
            low ^= 1
        y = 2*(weight%2) + low
        rows.append(tuple(sorted(labels[4*i+v] for i,v in enumerate((*data,y)))))
    rng.shuffle(rows)
    return rows, labels


def signed_fixture(b,kind,seed,*,blind_queries=False):
    scopes,planted = fixture(b-1,kind,seed)
    raw, choices = base.encode_signed_scopes(4*b,scopes,Random(2356231+seed))
    # Only the query generator sees this order, to produce known-extendible
    # shore colorings and genuine single-tuple probes in the established workload.
    return raw, choices if blind_queries else [choices[v] for v in planted]


def direct(k, kind, seed):
    scopes, planted = fixture(k,kind,seed)
    setup = meter()
    result = counting.recover(scopes,k+1,setup)
    row = dict(inputs=k, family=kind, seed=seed, scopes=len(scopes),
               work=setup.work, peak=setup.peak)
    if result is None:
        return dict(row, recognized=False)
    names, law = result
    binding = {v:divmod(i,4) for i,v in enumerate(names)}
    for edge in scopes:
        observed = [None]*(k+1)
        for v in edge:
            axis,digit = binding[v]
            observed[axis] = digit
        weight = sum(x//2 for x in observed[:-1])
        if sum(x//2 for x in observed)%2 or sum(x%2 for x in observed)%2 != (weight == law.radius):
            raise AssertionError('descriptor changed a listed row')
    return dict(row,recognized=True,radius=law.radius,
                planted_output=set(names[-4:])==set(planted[-4:]))


def brute_ambiguity(k):
    """Generate layer indicators on every projection; remove affine parts by interpolation."""
    n = 1 << k
    plane = [x | ((x.bit_count()%2)<<k) for x in range(n)]
    affine = [sum(((x & a).bit_count()%2)<<x for x in range(n)) for a in range(n)]
    full = (1 << n)-1
    def normalized(truth):
        constant = truth & 1
        slope = sum((((truth >> (1 << i)) & 1) ^ constant) << i for i in range(k))
        return truth ^ affine[slope] ^ (full if constant else 0)
    orbits = {0}  # Include the pure affine case.
    families = {r: [int(x.bit_count()==r) for x in range(n)] for r in range(k//2+1)}
    for label,flips in [('one flip',(0,)),('two flips',(0,1))]:
        families[label] = [bit ^ (x in flips) for x,bit in enumerate(families[k//2])]
    target = {}
    for bits in families.values():
        key = normalized(sum(v << x for x,v in enumerate(bits)))
        target.setdefault(key, set())
        if key == 0:
            target[key].add((k,-1))
    for omitted in range(k+1):
        keep = (2*n-1) ^ (1 << omitted)
        for center in plane:
            layers = [0]*(k+1)
            for x, word in enumerate(plane):
                distance = ((word ^ center) & keep).bit_count()
                layers[distance] |= 1 << x
            for r in range(k//2+1):
                key = normalized(layers[r])
                orbits.add(key)
                if key in target:
                    target[key].add((omitted,r))
    reports = []
    for r,bits in families.items():
        raw = sum(v << x for x,v in enumerate(bits))
        descriptions = list(counting.layer_descriptions(bits,k,meter()))
        options = {(j,-1 if s is None else s) for j,_,s,_,_ in descriptions}
        if options != target[normalized(raw)]:
            raise AssertionError(('independent output/radius census disagrees',k,r))
        if k >= 4 and isinstance(r,int) and r and options != {(k,r)}:
            raise AssertionError(('unexpected second description',k,r))
        reports.append(dict(inputs=k, planted=r, descriptions=len(descriptions), output_radius=sorted(options)))
    expected_count = (2*n) * (1 + n*(k*k+1)//2)
    truth_tables = len(orbits)*2*n
    if k >= 9 and truth_tables != expected_count:
        raise AssertionError(('incorrect count of residual functions',k,truth_tables))
    if k == 4:
        for truth in range(1 << n):
            bits = [(truth >> x) & 1 for x in range(n)]
            actual = next(counting.layer_descriptions(bits,k,meter()),None) is not None
            if actual != (normalized(truth) in orbits):
                raise AssertionError(('false recognition or false decline',truth))
    return dict(inputs=k, possible_tables=truth_tables, cases=reports)


def raw_limit(fixture=signed_fixture, parameter=3, schemes=SCHEMES):
    raw, names = fixture(7,parameter,118623)
    routes = {}
    for scheme in schemes:
        run = meter()
        try:
            profile = base.signed.compile_signed_nae(raw,run,scheme=scheme)
        except earlier.groups.LIMIT_REACHED as stop:
            routes[scheme] = dict(outcome='unresolved',resource=stop.resource,required=stop.required,
                                  work=run.work,peak=run.peak)
        else:
            routes[scheme] = dict(outcome='compiled',words=profile.words,work=run.work,peak=run.peak)
    return dict(inputs=6, clauses=len(raw), variables=3*len(names),seed=118623,routes=routes)


def interface_widths(k, radius):
    """Distinct output continuations and optimal read-once tree by subtree size."""
    widths = [0]
    for size in range(1,k):
        signatures = {tuple(2*((w+j)%2) + (low ^ (w+j==radius)) for j in range(k-size+1))
                      for w in range(size+1) for low in (0,1)}
        widths.append(len(signatures))
    widths.append(0)  # Only messages on proper edges count.
    best = [0,widths[1]]
    balanced = best.copy()
    for size in range(2,k+1):
        best.append(min(max(widths[size],best[i],best[size-i]) for i in range(1,size)))
        balanced.append(max(widths[size],balanced[size//2],balanced[size-size//2]))
    q = (k+2)//3
    scale = 2*min(radius,k-radius,q)
    if not scale+2 <= best[k] <= scale+6:
        raise AssertionError(('cut bounds failed',k,radius,best[k]))
    return dict(inputs=k,radius=radius,optimal_peak=best[k],chain_peak=max(widths),
                balanced_peak=balanced[k],by_size=widths[1:-1])


def single_flip_census(k):
    """Keep the quotient structure and change the correction on exactly one upper tuple."""
    truth = [int(x.bit_count()==k//2) for x in range(1<<k)]
    accepted = []
    for x in range(len(truth)):
        truth[x] ^= 1
        if next(counting.layer_descriptions(truth,k,meter()),None) is not None:
            accepted.append(x)
        truth[x] ^= 1
    if k >= 9 and accepted:
        raise AssertionError('single-site obstruction failed')
    return dict(inputs=k,neighbors=len(truth),accepted=accepted)


def measure():
    shapes = []
    for k in (3,4,5,6):
        for r in range(k+1):
            for seed in range(51864,51868):
                result = direct(k,r,seed)
                if not result['recognized'] or (k>=4 and 0<r<k and
                   (result['radius']!=min(r,k-r) or not result['planted_output'])):
                    raise AssertionError(('lost a hidden count law',result))
                shapes.append(result)
    signed = []
    for i,(k,kind) in enumerate(SIGNED):
        case = base.signed_panel(k+1,kind,493421+i,fixture=signed_fixture,schemes=SCHEMES)
        rules = case['routes']['count-layer']['rules']
        expected = [] if kind == 'one row' or (k,kind) == (5,'two flips') else ['CountLayer']
        if rules != expected:
            raise AssertionError((k,kind,rules))
        signed.append(case)
    # Scaling the quotient here supplies the table of 2^k bits; the raw decoder is separate.
    large = []
    for k in (9,10,12,16):
        for r in (0,1,k//2):
            run = meter()
            bits = [int((x ^ 117).bit_count()==r) ^ ((x & 59).bit_count()%2) ^ 1
                    for x in range(1<<k)]
            options = list(counting.layer_descriptions(bits,k,run))
            if not options or any(s!=r or (r and j!=k) for j,_,s,_,_ in options):
                raise AssertionError(('lost a large quotient',k,r))
            large.append(dict(inputs=k,radius=r,descriptions=len(options),work=run.work,peak=run.peak))
    def blind_fixture(b,kind,seed):
        return signed_fixture(b,kind,seed,blind_queries=True)
    blind = base.signed_panel(6,2,493421+SIGNED.index((5,2)),fixture=blind_fixture,schemes=SCHEMES)
    return dict(limits=dict(work=earlier.prior.prior.LIMIT.work, storage=earlier.prior.prior.LIMIT.storage),
                ambiguity=[brute_ambiguity(k) for k in range(2,10)],
                hidden=shapes,signed=signed,blind_queries=blind,raw_limit=raw_limit(),supplied_quotients=large,
                widths=[interface_widths(k,r) for k in (6,8,12,16,24,32) for r in range(k//2+1)],
                single_flips=[single_flip_census(k) for k in range(3,10)])


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--timings',action='store_true')
    args = parser.parse_args()
    args.destination.parent.mkdir(parents=True,exist_ok=True)
    if args.timings:
        records = [base.raw_timings(k+1,r,493421+SIGNED.index((k,r)),fixture=signed_fixture,
                                   schemes=SCHEMES) for k,r in [(4,2),(5,2),(4,'one flip')]]
        base.write(args.destination,records)
    else:
        base.write(args.destination,measure())
