"""Measure exact acquisition and queries for a quadratic with sparse point exceptions."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations, product
from pathlib import Path
from random import Random

from . import cnf_palette_edit_types as types
from . import cnf_palette_quadratic_edits as edits
from . import measure_cnf_palette_quadratic as prior

meter = prior.prior.meter
base = prior.base
SCHEMES = (*prior.SCHEMES,'quadratic-edits')
SIGNED = [(4,'one flip',712512),(5,'one flip',819535),(6,'one flip',118623),
          (5,'cluster',891450),(5,'scatter',891451),(6,'cluster',891452),(6,'scatter',891453),
          (5,'cycle',512645),(6,'halfway',891454),(6,'two cubics',891455),
          (6,'grid',118623),(4,'one row',712501)]


def positions(k,family,seed):
    n = 1 << k
    radius = n//8-1
    if family == 'one flip':
        return (1,)
    if family == 'cluster':
        return range(radius)
    if family == 'scatter':
        return Random(seed+73).sample(range(n),radius)
    if family == 'halfway':
        return range(7,n,8)
    if family == 'two backgrounds':
        return (*range(n//8-1),n//8)
    if family == 'two cubics':
        return [x for x in range(n) if ((x & 7) == 7) != ((x & 56) == 56)]
    return ()


def correction(k,family,seed):
    if family == 'grid':
        return prior.truth_table(k,'grid')
    table = prior.truth_table(k,'cycle')
    for x in positions(k,family,seed):
        table[x] ^= 1
    return table


def fixture(k,family,seed):
    if family == 'one row':
        return prior.fixture(k,family,seed)
    table = correction(k,family,seed)
    return prior.prior.previous.scopes_from_correction(k,seed,lambda x,_: table[x])


def signed_fixture(b,family,seed):
    return prior.prior.previous.signed_fixture(b,family,seed,make_scopes=fixture)


def hidden(k,family,seed):
    rows,original_names = fixture(k,family,seed)
    run = meter()
    result = edits.recover(rows,k+1,run)
    expected = family in ('one flip','cluster','scatter','cycle','halfway')
    if expected != (result is not None):
        raise AssertionError(('shuffled admission',k,family,seed))
    summary = dict(inputs=k,family=family,seed=seed,listed_rows=len(rows),accepted=expected,
                   work=run.work,peak=run.peak)
    if result is None:
        return summary
    binding,law = result
    locations = {v:divmod(i,4) for i,v in enumerate(binding)}
    flipped = set(getattr(law,'exceptions',()))
    if len(flipped) != len(positions(k,family,seed)):
        raise AssertionError('equivalent binding changed the distance to the unique background')
    for row in rows:
        upper = lower = 0
        for v in row:
            i,d = locations[v]
            upper |= (d//2) << i
            lower ^= d%2
        induced = sum((neighbors & upper).bit_count() for i,neighbors in enumerate(law.neighbors)
                      if upper & (1 << i))//2
        if upper.bit_count()%2 or lower != ((induced%2) ^ ((upper % (1 << k)) in flipped)):
            raise AssertionError('recovered description fails a source row')
    return dict(summary,exceptions=len(flipped),words=law.words,
                selected_output=original_names.index(binding[-1])//4)


def monomials(k):
    terms = [0]+[1 << i for i in range(k)]+[(1 << i)|(1 << j) for i,j in combinations(range(k),2)]
    return [sum(((x & term) == term) << x for x in range(1 << k)) for term in terms]


def geometric_error_masks(law,k):
    origin,flats = law.alternative_flats(meter(law.words))
    initial = sum(1 << x for x in law.exceptions)
    masks = {initial}
    for a,b in flats:
        plane = sum(1 << x for x in range(1 << k)
                    if ((x ^ origin) & a).bit_count()%2 == ((x ^ origin) & b).bit_count()%2 == 0)
        masks.add(initial ^ plane)
    return masks


def census_four():
    k = 4
    n = 1 << k
    quadratics = {0}
    for term in monomials(k):
        quadratics.update({q ^ term for q in quadratics})
    balls = {}
    for q in quadratics:
        for flip in range(-1,n):
            target = q if flip < 0 else q ^ (1 << flip)
            if target in balls:
                raise AssertionError('overlapping radius-one balls')
            balls[target] = q
    pair_errors = [(1 << a)|(1 << b) for a,b in combinations(range(n),2)]
    two_away = {}
    for q in quadratics:
        for error in pair_errors:
            two_away.setdefault(q ^ error,set()).add(error)
    if {len(v) for v in two_away.values()} != {8} or balls.keys() & two_away.keys() or len(balls)+len(two_away) != 1 << n:
        raise AssertionError('unexpected covering radius or ambiguity on four inputs')
    counts = Counter()
    basis = monomials(k)
    for truth in range(1 << n):
        table = [(truth >> x) & 1 for x in range(n)]
        strict = next(edits.descriptions(table,k,meter(),closed=False),None)
        if (strict is not None) != (truth in balls):
            raise AssertionError('strict admission differs from enumerated codebook')
        options = list(edits.descriptions(table,k,meter(),all_backgrounds=True))
        recovered = set()
        for _,_,law,slope,offset in options:
            error_mask = sum(1 << x for x in getattr(law,'exceptions',()))
            reconstructed = error_mask ^ (basis[0] if offset else 0)
            for i in range(k):
                if slope & (1 << i):
                    reconstructed ^= basis[1+i]
            for i,(u,v) in enumerate(combinations(range(k),2)):
                if law.neighbors[u] & (1 << v):
                    reconstructed ^= basis[1+k+i]
            if reconstructed != truth:
                raise AssertionError('incorrect decoded polynomial or edits')
            recovered.add(error_mask)
        expected = {truth ^ balls[truth]} if truth in balls else two_away[truth]
        if recovered != expected or len(recovered) != len(options):
            raise AssertionError('incomplete or duplicated list at half distance')
        if truth in two_away and geometric_error_masks(options[0][2],k) != expected:
            raise AssertionError('four-input geometric descriptions disagree with nearest codewords')
        counts['exact' if truth in quadratics else 'strictly edited' if truth in balls else 'at boundary'] += 1
    forms = [sum(((x & a).bit_count()%2) << x for x in range(n)) for a in range(n)]
    joint = {}
    for truth in range(1 << n):
        if truth != prior.prior.previous.affine_normalize(truth,k,forms):
            continue
        table = [(truth >> x) & 1 for x in range(n)]
        groups,_,_ = prior.prior.blocks.exchangeable_groups(table,k,meter())
        distance = 0 if truth in quadratics else 1 if truth in balls else 2
        joint[truth] = (distance,prior.prior.minimum(groups))
    orbits = prior.prior.types_by_minimum(k,forms,joint)
    return dict(inputs=k,tables=1 << n,counts=dict(counts),backgrounds_at_distance_two=8,
                types_by_distance_and_minimum_counters=[[orbits.get((d,c),0) for c in range(1,k+1)]
                                                       for d in range(3)])


def nearest(k,family,seed):
    """Enumerate all named quadratics independently using a Gray walk of their basis."""
    basis = monomials(k)
    residual = sum(v << x for x,v in enumerate(correction(k,family,seed)))
    distance = residual.bit_count()
    nearest_errors = {residual}
    for i in range(1,1 << len(basis)):
        residual ^= basis[(i & -i).bit_length()-1]
        weight = residual.bit_count()
        if weight < distance:
            distance,nearest_errors = weight,{residual}
        elif weight == distance:
            nearest_errors.add(residual)
    run = meter()
    options = list(edits.descriptions(correction(k,family,seed),k,run,all_backgrounds=True))
    decoded = {sum(1 << x for x in getattr(law,'exceptions',())) for _,_,law,_,_ in options}
    if decoded != (nearest_errors if distance <= 1 << (k-3) else set()) or len(decoded) != len(options):
        raise AssertionError('majority list differs from full nearest-background search')
    if decoded and distance == 1 << (k-3):
        if geometric_error_masks(options[0][2],k) != nearest_errors:
            raise AssertionError('affine hull missed an alternative background')
    return dict(inputs=k,family=family,seed=seed,quadratics=1 << len(basis),distance=distance,
                nearest_backgrounds=len(nearest_errors),listed=len(decoded),list_work=run.work,list_peak=run.peak,
                probes=run.counts['probe_tied_quadratic_face']//(5*(((1 << k)+63)//64)+4))


def exhaustive_masks():
    k = 4
    rows = (6,1,1,0,0)
    error = 9
    law = edits.EditedQuadratic(rows,(error,))
    # Encode the forbidden source tuples independently as 256 distinct bit positions.
    digits = [[0]*4 for _ in rows]
    for index,data in enumerate(product(range(4),repeat=k)):
        x = sum((d//2) << i for i,d in enumerate(data))
        q = (x & 1)*(((x >> 1) ^ (x >> 2)) & 1)
        low = (sum(data)%2) ^ q ^ (x == error)
        for i,d in enumerate((*data,2*(x.bit_count()%2)+low)):
            digits[i][d] |= 1 << index
    allowed = [[sum(col[d] for d in range(4) if mask & (1 << d)) for mask in range(16)] for col in digits]
    total = feasible = 0
    full = (1 << (4**k))-1
    for masks in product(range(16),repeat=k+1):
        possible = full
        for i,mask in enumerate(masks):
            possible &= allowed[i][mask]
        if law.has_scope(masks,meter()) != bool(possible):
            raise AssertionError(('incorrect edited restriction',masks))
        total += 1
        feasible += bool(possible)
    return dict(inputs=k,restrictions=total,feasible=feasible)


def targeted_signed(k,family,seed,*,scheme='quadratic-edits',fixture=signed_fixture,truth=correction):
    raw,names = fixture(k+1,family,seed)
    background = prior.truth_table(k,'cycle')
    table = truth(k,family,seed)
    setup = meter()
    profile = base.signed.compile_signed_nae(raw,setup,scheme=scheme)
    reference = base.signed.compile_signed_nae(raw,meter(),scheme='explicit')
    decisions = positive = different = work = 0
    for x in range(1 << k):
        for y in range(2):
            digits = [2*((x >> i) & 1) for i in range(k)]+[2*(x.bit_count()%2)+y]
            pins = tuple(names[4*i+d][0 if d == selected else (2 if i == k else 1)]
                         for i,selected in enumerate(digits) for d in range(4))
            run = meter(profile.words)
            answer,model = profile.answer(pins,run,witness=True)
            correct,_ = reference.answer(pins,meter(reference.words),witness=False)
            if answer != correct or answer != (y != table[x]):
                raise AssertionError('singleton coloring did not isolate the requested value')
            if answer and (not set(pins) <= model or not all(any(v in model for v in row) for row in raw)):
                raise AssertionError('invalid signed witness on isolated tuple')
            decisions += 1
            positive += answer
            different += (answer != (y != background[x]))
            work += run.work
    return dict(inputs=k,family=family,seed=seed,pins_per_query=len(names),decisions=decisions,
                checked_models=positive,decisions_changed_from_background=different,checked_work=work)


def quotient(k,family,seed):
    table = correction(k,family,seed)
    history = len(table)+4
    run = meter(history)
    try:
        candidate = next(edits.descriptions(table,k,run),None)
    except prior.prior.previous.single.earlier.groups.LIMIT_REACHED as stop:
        return dict(inputs=k,family=family,seed=seed,outcome='unresolved',resource=stop.resource,
                    required=stop.required,history=history,work=run.work,peak=run.peak)
    if not candidate:
        raise AssertionError('missed a positive supplied quotient')
    _,_,law,slope,offset = candidate
    expected = set(positions(k,family,seed))
    if family != 'halfway' and set(law.exceptions) != expected:
        raise AssertionError('failed to recover the planted sparse differences')
    # Check every background value against an independent reconstruction in the input coordinates.
    for x,v in enumerate(table):
        if law.value(x,meter()) ^ ((x & slope).bit_count()%2) ^ offset != v:
            raise AssertionError('large supplied-quotient description is not exact')
    if len(law.exceptions) != len(expected):
        raise AssertionError('incorrect quotient distance')
    record = dict(inputs=k,family=family,seed=seed,outcome='recovered',entries=len(table),words=law.words,
                  exceptions=len(expected),history=history,work=run.work,peak=run.peak)
    if family == 'halfway':
        geometry = meter(history+law.words+8)
        geometry.visit('prior_quotient_fit',run.work)
        origin,flats = law.alternative_flats(geometry)
        geometry.reserve(4 + (1+(k+63)//64)*(1+3*len(flats)))
        if len(flats) != 7:
            raise AssertionError('missed a boundary flat')
        # The eight cubic explanations each miss exactly one fiber of the low three bits.
        # The chosen origin and both normals for each flat must describe those fibers.
        chosen = sum(1 << v for v in {x%8 for x in law.exceptions})
        patterns = {chosen}
        if chosen.bit_count() != 1:
            raise AssertionError('unexpected midpoint exception set')
        for a,b in flats:
            if (a | b) >= 8:
                raise AssertionError('an alternative flat depends on an extraneous coordinate')
            mask = sum(1 << x for x in range(8)
                       if ((x ^ origin) & a).bit_count()%2 == ((x ^ origin) & b).bit_count()%2 == 0)
            patterns.add(chosen ^ mask)
        if patterns != {1 << x for x in range(8)}:
            raise AssertionError('generated descriptions do not match the eight cubic fibers')
        record['compact_full_list'] = dict(backgrounds=1+len(flats),normal_pairs=len(flats),
                                           additional_work=geometry.work-run.work,work=geometry.work,
                                           peak=max(run.peak,geometry.peak))
        if record['compact_full_list']['work'] > geometry.limits.work:
            raise AssertionError('fitting and generating the list exceed the per-request budget')
        audit = meter(history)
        try:
            options = list(edits.descriptions(table,k,audit,all_backgrounds=True))
        except prior.prior.previous.single.earlier.groups.LIMIT_REACHED as stop:
            record['full_list'] = dict(outcome='unresolved',resource=stop.resource,required=stop.required,
                                       work=audit.work,peak=audit.peak)
        else:
            if len({r[2].exceptions for r in options}) != 8:
                raise AssertionError('incomplete cubic midpoint list')
            record['full_list'] = dict(outcome='complete',backgrounds=len(options),work=audit.work,peak=audit.peak)
    return record


def support_boundary(k,s):
    # On a free s-cube, exactly its x0*x1=1 quarter supplies the required low one.
    rows = (2,1)+(0,)*(k-1)
    points = tuple(range(3,1 << s,4))
    law = edits.EditedQuadratic(rows,points)
    result = {}
    for dimension in (s,s+1):
        masks = [5]*dimension+[1]*(k-dimension)+[10]
        run = meter(law.words)
        hit = law.has_scope(masks,run)
        if hit != (dimension > s):
            raise AssertionError('missed the minimum-weight support boundary')
        result[dimension] = dict(hit=hit,work=run.work,peak=run.peak,
                                 enumeration_work=run.counts['check_small_quadratic_cube'])
    return dict(inputs=k,exceptions=len(points),words=law.words,by_free_dimension=result)


def measure():
    signed = [base.signed_panel(k+1,f,seed,fixture=signed_fixture,schemes=SCHEMES) for k,f,seed in SIGNED]
    distances = [nearest(k,f,seed) for k,f,seed in SIGNED if k <= 6 and f != 'one row']
    distances.extend(nearest(k,'two backgrounds',891456) for k in (5,6))
    for case in signed:
        k,family,seed = case['arity']-1,case['factors'],case['seed']
        summary = next((d for d in distances if (d['inputs'],d['family'],d['seed']) == (k,family,seed)),None)
        expected = []
        if summary and 2*summary['distance'] <= 1 << (k-2):
            expected = ['EditedQuadratic'] if summary['distance'] else ['Quadratic']
        if expected != case['routes']['quadratic-edits']['rules']:
            raise AssertionError(('incorrect raw classification',k,family,expected))
    orbit_counts = [types.count_types(k) for k in (3,4,5,6,7,8,12,16)]
    direct = [types.direct_orbits(k) for k in (3,4,5)]
    if direct != orbit_counts[:3]:
        raise AssertionError('Burnside differs from explicit joint orbits')
    return dict(signed=signed,distances=distances,census=census_four(),restrictions=exhaustive_masks(),
                unlabeled_types=orbit_counts,direct_orbit_checks=direct,
                hidden=[hidden(k,f,seed) for k in (4,5,6)
                        for f in ('one flip','cluster','scatter','cycle','halfway','one row')
                        for seed in range(9350,9354)],
                targeted=[targeted_signed(k,f,seed) for k,f,seed in SIGNED if f in ('cluster','scatter','halfway')],
                quotients=[quotient(k,f,749020) for k in (8,12,16,18) for f in ('one flip','scatter','halfway')],
                support=[support_boundary(k,s) for k,s in [(8,2),(32,5),(128,8),(1024,12)]],
                limits=dict(work=meter().limits.work,storage=meter().limits.storage))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--timings',action='store_true')
    args = parser.parse_args()
    args.destination.parent.mkdir(parents=True,exist_ok=True)
    if args.timings:
        result = [base.raw_timings(k+1,f,seed,fixture=signed_fixture,schemes=SCHEMES)
                  for k,f,seed in SIGNED if (k,f) in ((6,'one flip'),(6,'scatter'),(6,'halfway'))]
    else:
        result = measure()
    base.write(args.destination,result)
