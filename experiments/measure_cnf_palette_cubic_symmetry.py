"""Measure generating and transferring affine orbits of nearest quadratic explanations."""
from argparse import ArgumentParser
from collections import Counter
from math import ceil
from pathlib import Path
from random import Random

from . import cnf_palette_cubic_symmetry as symmetry
from . import cnf_palette_cubic_transport as transport
from . import cnf_palette_cubic_types as types
from . import measure_cnf_palette_cubic_core as previous

core = previous.core
minima = symmetry.minima
meter = previous.meter


def record(run):
    return dict(work=run.work,peak_words=run.peak)


def build(family):
    rank,terms,_,_ = previous.FAMILIES[family]
    polynomial = core.anf.Polynomial(rank+1,terms)
    factoring = meter(polynomial.words)
    law = core.factor(polynomial,factoring)
    search = meter(law.words)
    nearest = minima.nearest(law,search)
    packing = meter(nearest.words)
    packed = symmetry.compress(nearest,packing)
    cover = packed.cover
    if nearest.count!=sum(cover.sizes) << rank:
        raise AssertionError('orbit size mismatch')
    full = meter(cover.words)
    generated = [seed for i in range(len(cover.roots)) for seed in cover.seeds(i,full)]
    if set(generated)!=set(nearest.seeds) or len(generated)!=len(nearest.seeds):
        raise AssertionError('orbit closure failed')
    depths = Counter()
    replay_costs = []
    baseline_costs = []
    flattening = meter(packed.words)
    flat = packed.flatten(flattening)
    flat_costs = []
    for i,expected in enumerate(nearest.seeds):
        replay = meter(packed.words)
        if packed.error(i,replay)!=expected:
            raise AssertionError('indexed route failed')
        index = i
        depth = 0
        while packed.routes[index]>=0:
            index,_,_ = packed.edge(index)
            depth += 1
        depths[depth] += 1
        at = i%(1 << rank)
        baseline = meter(nearest.words)
        query = meter(packed.words)
        flat_query = meter(flat.words)
        expected_lift = nearest.lift(i,at,baseline)
        if packed.lift(i,at,query)!=expected_lift or flat.lift(i,at,flat_query)!=expected_lift:
            raise AssertionError('indexed lift failed')
        flat_costs.append(flat_query.work)
        replay_costs.append(query.work)
        baseline_costs.append(baseline.work)
    hyperplanes = []
    if rank:
        for e in cover.roots:
            spectrum = symmetry.walsh(e,rank,meter())
            hyperplanes.append((spectrum[0]+max(map(abs,spectrum[1:])))//2)
    result = dict(family=family,rank=rank,terms=terms,distance=nearest.distance,
                  minimizers=nearest.count,translation_classes=len(nearest.seeds),
                  prototypes=cover.roots,linear_generators=cover.actions,orbit_sizes=cover.sizes,
                  max_hyperplane_occupancy=hyperplanes,route_depths=dict(depths),
                  unsuccessful_transporters=packed.rejected_transporters,
                  factor=record(factoring),search=record(search),compress=record(packing),
                  closure=record(full),translation_words=nearest.words,cover_words=cover.words,
                  random_access_words=packed.words,indexed_lift_range=[min(replay_costs),max(replay_costs)],
                  flat_words=flat.words,flatten=record(flattening),flat_lift_range=[min(flat_costs),max(flat_costs)],
                  translation_lift_range=[min(baseline_costs),max(baseline_costs)])
    return cover,result


def route(catalog,law,run):
    """Scan all donors in catalog order. The caller retains the full catalog."""
    attempts = []
    for family,donor in catalog.items():
        run.visit('inspect_cubic_donor',4)
        match = transport.transfer(donor,law,run)
        attempts.append(family)
        if match is not None:
            return attempts,match
    return attempts,None


def compare(catalog,law,retained):
    catalog_words = sum(c.words+3 for c in catalog.values())
    warm = meter(catalog_words+retained)
    attempts,match = route(catalog,law,warm)
    if match is None:
        raise AssertionError('no equivalent donor in catalog')
    cover,matrix,delta = match
    cold = meter(retained)
    fresh = minima.nearest(law,cold)
    closure = meter(catalog_words+cover.words+retained-law.words)
    # Materialize the complete output using the same logical seed and index
    # layout as the cold search. Keep this output live across generator frames.
    rank = len(law.forms)
    chunks = ((1<<rank)+63)//64
    count = sum(cover.sizes)
    closure.reserve(count*(chunks+3)+8)
    closure.visit('materialize_transferred_seeds',count*(5+chunks)+4)
    seeds = [e for i in range(len(cover.roots)) for e in cover.seeds(i,closure)]
    if set(seeds)!=set(fresh.seeds) or len(seeds)!=len(fresh.seeds) or cover.distance!=fresh.distance:
        raise AssertionError('wrong transferred nearest family')
    return cover,seeds,dict(donors_tried=attempts,linear_map=matrix,quadratic_correction=delta,
                            cold=record(cold),warm=record(warm),regenerate_seeds=record(closure),
                            distance=cover.distance,orbits=cover.sizes,cover_words=cover.words,
                            translation_words=fresh.words)


def supplied(k,family,seed,catalog,exhaustive):
    values,_ = previous.planted(k,family,seed)
    extracting = meter(len(values)+4)
    _,_,law,affine,constant = next(core.descriptions(values,k,extracting))
    cover,seeds,result = compare(catalog,law,law.words+len(values)+4)
    if result['donors_tried'][-1]!=family:
        raise AssertionError('unexpected equivalence between donor families')
    rank = len(law.forms)
    coords = previous.axes(k)
    truth = previous.packed_table(values)
    whole = (1 << len(values))-1
    outputs = set()
    rng = Random(seed+1)
    lift_max = audit_max = 0
    for i,error in enumerate(seeds):
        shifts = range(1<<rank) if exhaustive else [rng.randrange(1<<rank)]
        for shift in shifts:
            run = meter(cover.words+len(values)+4)
            q = minima.lift_error(law,error,shift,run)
            table = previous.packed_edges(q.edges.neighbors,q.slope ^ affine,
                                          q.constant ^ constant,coords,whole)
            if table in outputs or (table ^ truth).bit_count()!=cover.distance:
                raise AssertionError('incorrect physical explanation')
            outputs.add(table)
            lift_max = max(lift_max,run.work)
            if shift==shifts[0]:
                audit = meter(len(values)+4+cover.words+q.edges.words+5)
                previous.check_physical_distance(values,q,affine,constant,cover.distance,audit)
                audit_max = max(audit_max,audit.work)
    if exhaustive and outputs!=previous.reference_nearest(truth,k,coords):
        raise AssertionError('disagreement with independent physical enumeration')
    return dict(inputs=k,family=family,seed=seed,acquisition=record(extracting),**result,
                physical_lifts=len(outputs),independent_exhaustion=exhaustive,
                largest_sampled_lift=lift_max,original_table_check=audit_max)


def signed(k,family,seed,catalog):
    result = previous.signed(k,family,seed)
    if family in catalog:
        raw,_ = previous.signed_fixture(k+1,family,seed)
        setup = meter()
        profile = previous.base.signed.compile_signed_nae(raw,setup,scheme='cubic-core')
        law = profile.table.factors[0][2]
        _,_,cost = compare(catalog,law,profile.words)
        if cost['donors_tried'][-1]!=family:
            raise AssertionError('raw donor mismatch')
        result['explanation_setup'] = cost
    return result


def transfer_controls(catalog):
    # A missing donor and a resource-limited search have different outcomes.
    missing_terms = (7,25,97,42)
    missing = core.factor(core.anf.Polynomial(8,missing_terms),meter())
    run = meter(missing.words+sum(c.words+3 for c in catalog.values()))
    tried,match = route(catalog,missing,run)
    if match is not None or len(missing.forms)!=7:
        raise AssertionError('spurious catalog match')
    terms = (7,56,448)
    donor = core.factor(core.anf.Polynomial(10,terms),meter())
    # Replace the first coordinate in the first triple by x0 + x3.
    target = core.factor(core.anf.Polynomial(10,terms+(14,)),meter())
    large = meter(donor.words+target.words)
    try:
        transport.tensor_map(donor,target,large)
    except previous.LimitReached as exc:
        unresolved = dict(resource=exc.resource,required=exc.required,**record(large))
    else:
        raise AssertionError('expected dense tensor search to exceed its storage cap')
    return dict(absent=dict(terms=missing_terms,rank=7,tried=tried,**record(run)),
                equivalent_but_unresolved=dict(source_terms=terms,target_terms=terms+(14,),
                                               rank=9,**unresolved))


def six_input_census(catalog):
    census = types.tensor_census(6)
    verified = []
    for row in census['classes']:
        law = core.factor(core.anf.Polynomial(7,tuple(row['triples'])),meter())
        attempted,match = route(catalog,law,meter())
        if match is None:
            raise AssertionError('missing six-input tensor')
        cover,_,_ = match
        if (len(cover.roots)!=1 or cover.distance!=row['distance']
                or cover.sizes!=(row['translation_seeds'],)):
            raise AssertionError('wrong six-input affine classification')
        verified.append(dict(donor=attempted[-1],prototype_count=1,**row))
    if len(verified)!=6 or sum(row['named_parts'] for row in verified)!=1<<20:
        raise AssertionError('incomplete six-input cubic census')
    return verified


def measure():
    catalog = {}
    donors = []
    for family in previous.FAMILIES:
        cover,data = build(family)
        catalog[family] = cover
        donors.append(data)
    cases = []
    for family,(rank,_,_,_) in previous.FAMILIES.items():
        for i,k in enumerate([max(3,rank),max(4,rank+2),max(5,rank+4)]):
            cases.append(supplied(k,family,79001+i,catalog,exhaustive=i==0))
    panels = [signed(k,f,s,catalog) for k,f,s in previous.SIGNED
              if f in ('disjoint','56 seeds','quartic','corrupt row')]
    setup = sum(row[key]['work'] for row in donors for key in ('factor','search','compress'))
    for row in cases:
        saving = row['cold']['work']-row['warm']['work']-row['regenerate_seeds']['work']
        row['work_saved_for_full_seed_set'] = saving
        row['catalog_payback_targets_at_this_cost'] = ceil(setup/saving) if saving>0 else None
    return dict(donors=donors,supplied=cases,signed=panels,six_input_census=six_input_census(catalog),
                limits=previous.limits(),transfer_controls=transfer_controls(catalog),
                catalog_words=sum(c.words+3 for c in catalog.values()),catalog_setup_work=setup,
                per_request_limits=dict(work=meter().limits.work,storage=meter().limits.storage))


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    args = parser.parse_args()
    args.destination.parent.mkdir(parents=True,exist_ok=True)
    previous.base.write(args.destination,measure())
