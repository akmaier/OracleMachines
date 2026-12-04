"""Measure joint Frobenius routing, collisions and minimum witness libraries."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from time import perf_counter
import tracemalloc
from zipfile import ZipFile

from . import cnf_palette_cyclic_minor as minor
from . import cnf_palette_cyclic_profiles as cyclic
from . import cnf_palette_subfield_witness as witness
from . import measure_cnf_palette_wide_witness as wide
from . import verify_cnf_palette_wide_witness as verify
from .cnf_palette_block_relations import ExteriorColumns
from .measure_cnf_palette_cubic_profiles import CountProducts, digest, recoding


class BinaryRouter:
    """Reference elimination on every shifted template, with original recipe tags."""
    def __init__(self,period,templates):
        self.period,self.count = period,len(templates)
        self.keys = dict.fromkeys(k for t in templates for k in t)
        self.mask = (1<<period)-1
        columns = (sum(minor.rotate(t.get(key,0),h,period)<<(i*period) for i,key in enumerate(self.keys))
                   for t in templates for h in range(period))
        self.pivots = minor.binary_basis(columns)

    def recognize(self,target):
        if any(v and k not in self.keys for k,v in target.items()):
            return None
        word = sum(target.get(k,0)<<(i*self.period) for i,k in enumerate(self.keys))
        try:
            tag = minor.coordinates(word,self.pivots)
        except KeyError:
            return None
        return [(tag>>(i*self.period))&self.mask for i in range(self.count)]


def update(target,other):
    for k,v in other.items():
        target[k] = target.get(k,0)^v
        if not target[k]:
            del target[k]


def mixture(period,templates,seed,*,router=None):
    """Produce the observation directly from leaves. The router sees only their XOR."""
    rng = Random(seed)
    chain,state = {},[0]*len(templates)
    leaves,states = [],[]
    chain_state = 0
    for _ in range(127):
        j,h = rng.randrange(len(templates)),rng.randrange(period)
        leaf = {k:minor.rotate(v,h,period) for k,v in templates[j].items()}
        update(chain,leaf)
        state[j] ^= 1<<h
        leaves.append(leaf)
        if router is not None:
            code = router.encode(leaf)
            states.append(code)
            chain_state ^= code
    depth = 0
    while len(leaves)>1:
        if len(leaves)%2:
            leaves.append({})
        layer = []
        for left,right in zip(leaves[::2],leaves[1::2]):
            update(left,right)
            layer.append(left)
        leaves = layer
        depth += 1
    if leaves!=[chain] or depth!=7:
        raise AssertionError('chain and tree disagree')
    if router is not None:
        while len(states)>1:
            if len(states)%2:
                states.append(0)
            states = [a^b for a,b in zip(states[::2],states[1::2])]
        if chain_state!=router.encode(chain) or states!=[chain_state]:
            raise AssertionError('canonical states disagree across the two recursion depths')
    return chain,state


def mixing(period,kind):
    if kind=='invertible':
        return [[1,1],[1,3]]
    if kind=='singular':
        # The determinant is (1+z)^e, where e is the power of two dividing s.
        return [[1,1],[1,minor.rotate(1,(period & -period)%period,period)]]
    groups = [cyclic.primary_projector(period,f) for f in cyclic.rotation_factors(period)]
    if kind=='three' and len(groups)>3:
        rest = 0
        for g in groups[2:]:
            rest ^= g
        groups = [*groups[:2],rest]
    if len(groups)<2:
        raise ValueError('at least two primary groups required')
    return [[1,1^minor.rotate(g,1,period)] for g in groups]


def field_routing(period,base,kind):
    recipe = mixing(period,kind)
    original = witness.OrbitTemplates(period,base,require_private=True)
    templates = [original.target(row) for row in recipe]
    router = witness.OrbitTemplates(period,templates)
    if router.joint is None:
        raise AssertionError('overlap control still has private unit coordinates')
    return recipe,templates,router


def inspect(period,base,kind):
    mix,templates,router = field_routing(period,base,kind)
    observed,planted = mixture(period,templates,55313)
    state = router.encode(observed)
    weights = router.weights(state)
    if router.target(weights)!=observed or router.target(planted)!=observed:
        raise AssertionError('withheld mixture was not recovered')
    reduced = router.generator_recipes()
    smaller = witness.OrbitTemplates(period,[router.target(w) for w in reduced])
    if smaller.target(router.generator_weights(state))!=observed:
        raise AssertionError('minimum generator library failed')
    kernel = list(router.collisions())
    if sum(bits for _,bits in kernel)!=router.kernel_bits or any(router.target(w) for w,_ in kernel):
        raise AssertionError('kernel certificate failed')
    difference = [a^b for a,b in zip(weights,planted)]
    if router.target(difference):
        raise AssertionError('recovered and planted recipes differ outside the kernel')
    lost = []
    if kind in ('all','three'):
        for j in range(len(templates)):
            sub = witness.OrbitTemplates(period,templates[:j]+templates[j+1:])
            if sub.encode(base[1]) is not None:
                raise AssertionError('omitting the sole second direction still covers it')
            lost.append(router.image_bits-sub.image_bits)
        expected = [period,period] if len(templates)==2 else [
            period-cyclic.gcd(row[1]^1,(1<<period)|1).bit_length()+1 for row in mix]
        if lost!=expected:
            raise AssertionError('unexpected leave-one-out dimensions')
    if kind=='singular' and router.encode(base[1]) is not None:
        raise AssertionError('accepted the missing direction')
    record = dict(period=period,kind=kind,supplied=len(templates),orbits=len(router.joint.keys),
                  private_units=len(router.anchors),image_bits=router.image_bits,kernel_bits=router.kernel_bits,
                  minimum_generators=len(reduced),leave_one_out_losses=lost,chain_depth=126,tree_depth=7,
                  state=hex(state),different_planted_recipe=any(difference),kernel_digest=digest(kernel),
                  collision_example=[hex(v) for v in kernel[0][0]] if kernel else None,
                  triangular_setup_products=sum(part.products for _,part in router.joint.components),
                  primary=[dict(factor=hex(part.factor),primary=hex(part.modulus),
                                pivot_information_bits=[bits for _,_,_,bits in part.steps])
                           for _,part in router.joint.components])
    return record


def compare(period,templates,queries):
    results = {}
    allocations = {}
    for name,factory in [('joint',witness.OrbitTemplates),('binary',BinaryRouter)]:
        start = perf_counter()
        router = factory(period,templates)
        prepared = perf_counter()
        repeats = 3
        for _ in range(repeats):
            answers = [router.recognize(t) for t in queries]
        end = perf_counter()
        # Charge a separate cold preparation and the same complete query batch.
        tracemalloc.start()
        try:
            cold = factory(period,templates)
            retained = tracemalloc.get_traced_memory()[0]
            for t in queries:
                cold.recognize(t)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        allocations[name] = dict(setup_seconds=prepared-start,query_batch_seconds=(end-prepared)/repeats,
                                 traced_retained_bytes=retained,traced_peak_bytes=peak)
        if peak>32*1024*1024:
            raise AssertionError('router exceeded the common 32 MiB Python allocation budget')
        results[name] = answers
    router = witness.OrbitTemplates(period,templates)
    for t,w,v in zip(queries,results['joint'],results['binary'],strict=True):
        if (w is None)!=(v is None) or (w is not None and (router.target(w)!=t or router.target(v)!=t)):
            raise AssertionError('binary elimination disagrees')
    return allocations


def clean_targets(s):
    """A spare with slope X_j reaches each clean triple once, apart from the two ends."""
    orbits = {}
    for j in range(2,s):
        indices = (0,1,j)
        key,h = min((tuple(sorted((i-k)%s for i in indices)),k) for k in indices)
        orbits.setdefault(key,(j,h))
    if len(orbits)!=s-3:
        raise AssertionError('incorrect clean orbit count')
    return orbits


def clean_control(s,field,labels):
    orbits = clean_targets(s)
    rng = Random(55519+s)
    target = {}
    for _,a,b in orbits:
        v = rng.randrange(1,1<<s)
        target[a,b] = v
    slope = witness.clean_spare_slope(s,target)
    if witness.clean_spare_slope(s,{(2,4):1}) is not None:
        raise AssertionError('clean router accepted a nonclean orbit')
    expected = {(0,a,b):v for (a,b),v in target.items()}
    if witness.trace_polynomial(s,s,[],[slope],{})!=expected:
        raise AssertionError('uniform spare constructor failed full trace expansion')
    sha,answers = verify.evaluate_labels(s,s,field,[],[slope],{},target,labels)
    return dict(width=s,minimum_saved_templates=len(orbits),independent_bits=s*len(orbits),
                slope_digest=sha,target_digest=digest([[a,b,hex(v)] for (a,b),v in sorted(target.items())]),
                checked_labels=len(labels),true_labels=sum(answers),slope_terms=sum(bool(v) for v in slope))


def materialize_generators(s,original,seeds,mix,recipes):
    """Apply each recipe to supplied witness columns without retaining all source witnesses."""
    results = [[0]*len(seeds[0]) for _ in recipes]
    table_reads = [0]*len(recipes)
    unit_xors = [0]*len(recipes)
    for j,row in enumerate(mix):
        supplied = original.compose(row,seeds)
        for r,(coeffs,out) in enumerate(zip(recipes,results)):
            c = coeffs[j]
            if c==1:
                unit_xors[r] += len(supplied)
                for i,v in enumerate(supplied):
                    out[i] ^= v
            elif c:
                table = witness.linear_tables([minor.rotate(c,h,s) for h in range(s)])
                table_reads[r] += len(table)*len(supplied)
                for i,v in enumerate(supplied):
                    out[i] ^= witness.linear_image(v,table)
    return results,table_reads,unit_xors


def physical_case(period,base,seeds,chart,field,labels,previous,kind):
    mix,templates,router = field_routing(period,base,kind)
    record = inspect(period,base,kind)
    observed,_ = mixture(period,templates,55313,router=router)
    original = witness.OrbitTemplates(period,base)
    if kind!='singular':
        # Compare exactly the archived 127-piece observation across new presentations.
        observed = {(a,b):int(v,16) for a,b,v in previous['checked']['target']}
    state = router.encode(observed)
    if state is None:
        raise AssertionError('positive target rejected')
    weights = router.weights(state)
    generators = router.generator_recipes()
    # Generate the supplied witnesses from the archive once. The recognizer
    # and the change to a minimum library get only the new presentation.
    rebuilt,table_reads,unit_xors = materialize_generators(period,original,seeds,mix,[*generators,weights])
    rebased_templates = [router.target(row) for row in generators]
    minimal = witness.OrbitTemplates(period,rebased_templates)
    composed = minimal.compose(router.generator_weights(state),rebuilt[:-1])
    if rebuilt[-1]!=composed:
        raise AssertionError('direct and rebased witnesses differ')
    fit = verify.check_fit(period,period,chart,observed,composed,field,labels)
    if kind!='singular' and fit!=previous['checked']:
        raise AssertionError('new presentation changed the archived physical witness')

    inward = dict(observed)
    for key in templates[0]:
        inward[key] = inward.get(key,0)^1
        if not inward[key]:
            del inward[key]
        if router.encode(inward) is None:
            break
        inward = dict(observed)
    else:
        raise AssertionError('no in-support rejection found')
    outward = dict(observed)
    extra = next(row[:2] for row in chart.layout.orbits if all(row[:2] not in t for t in templates))
    outward[extra] = 1
    queries = [observed,{},inward,outward,base[1]]
    queries.extend(mixture(period,templates,seed)[0] for seed in range(55601,55609))
    timings = compare(period,templates,queries)

    forward,back = recoding(period,55613)
    law = CountProducts(lambda a,b:forward(field[1](back(a),back(b))))
    convert = witness.normal_coordinates(forward(field[2][0]),period,law)
    tables = verify.byte_tables(field[2])
    keys = list(dict.fromkeys(k for t in templates for k in t))+[extra]
    shuffled = list(range(len(keys)))
    Random(55733).shuffle(shuffled)
    renamed = dict(zip(keys,shuffled))
    def hidden(t):
        values = {renamed[k]:forward(verify.expand(v,tables)) for k,v in reversed(list(t.items()))}
        return convert(values)
    presented = [hidden(t) for t in reversed(templates)]
    hidden_router = witness.OrbitTemplates(period,presented)
    hidden_weights = hidden_router.recognize(hidden(observed))
    if hidden_weights is None or router.target(hidden_weights[::-1])!=observed:
        raise AssertionError('hidden coordinates lost the observed mixture')
    if hidden_router.encode(hidden(inward)) is not None or hidden_router.encode(hidden(outward)) is not None:
        raise AssertionError('renaming changed a negative control')
    record.update(checked=fit,physical_hidden_squarings=law.calls,query_count=len(queries),
                  in_support_rejected=key,outside_rejected=extra,heldout_state=hex(state),
                  direct_supplied_witness_check=True,matched_archived_target=kind!='singular',
                  verified_state_joins=126,generator_setup_table_reads=sum(table_reads[:-1]),generator_setup_unit_xors=sum(unit_xors[:-1]),
                  direct_witness_table_reads=table_reads[-1],direct_witness_unit_xors=unit_xors[-1],
                  minimum_witness_table_reads=len(rebased_templates)*len(composed)*((period+7)//8),
                  supplied_recipe_nonzero=sum(bool(v) for v in weights),
                  reduced_witnesses_sha256=[sha256(witness.pack(w,period)).hexdigest() for w in rebuilt[:-1]],
                  generator_recipes=[[hex(v) for v in row] for row in generators],
                  all_orbits_shared_by_every_template=all(set(t)==set(templates[0]) for t in templates),
                  border_applications=0,binary_baseline_columns=period*len(templates))
    return record,timings


def measure():
    s = 785
    prior = json.loads((wide.RESULTS/'width-785-witness.json').read_text())
    physical_chart = json.loads((wide.RESULTS/'width-785.json').read_text())
    chart = witness.SubfieldChart(ExteriorColumns(s,physical_chart['supports']),s)
    base = [{(a,b):int(v,16) for a,b,v in r['target']} for r in prior['checks']]
    with ZipFile(wide.WITNESSES) as archive:
        seeds = []
        for i,r in enumerate(prior['checks']):
            data = archive.read(f'target-{i}.bin')
            if sha256(data).hexdigest()!=r['coordinate_sha256']:
                raise AssertionError('stored seed witness digest mismatch')
            seeds.append([int.from_bytes(data[j:j+99],'little') for j in range(0,len(data),99)])
    field = verify.normal_chart(s,s,generator=int(prior['coefficient_normal_generator'],16))
    labels = [int(v,16) for v in prior['physical_labels']]
    physical,timings = [],{}
    for kind in ('invertible','singular','three','all'):
        record,timings[kind] = physical_case(s,base,seeds,chart,field,labels,prior['composition'],kind)
        physical.append(record)
    scaling = []
    for period in (5,11,22,35,82,191,785,1864):
        base = [{'a':1,'b':2},{'c':1,'d':2}]
        for kind in ('invertible','singular','all'):
            scaling.append(inspect(period,base,kind))
    clean = [clean_control(11,verify.normal_chart(11,11),range(1<<11)),clean_control(s,field,labels)]
    return dict(physical=physical,scaling=scaling,clean=clean,
                clean_counts={str(s):len(clean_targets(s)) for s in (5,11,22,82,191,785,1864)}),timings


def border_baseline(workers):
    previous = json.loads((wide.RESULTS/'width-785-witness.json').read_text())
    reference = previous['composition']['checked']
    target = {(a,b):int(v,16) for a,b,v in reference['target']}
    with TemporaryDirectory() as temp:
        path = Path(temp)
        wide.block.build_native(path)
        minor.build_native(path)
        records = wide.solve_components(785,785,path,workers,wide.CACHE,targets=[target])
        words = wide.crt(785,785,path,records,0)
    chart,_ = wide.setup(785,785)
    field = verify.normal_chart(785,785,generator=int(previous['coefficient_normal_generator'],16))
    labels = [int(v,16) for v in previous['physical_labels']]
    if verify.check_fit(785,785,chart,target,words,field,labels)!=reference:
        raise AssertionError('warm border baseline differs on the identical target')
    return dict(coordinate_sha256=reference['coordinate_sha256'],physical_slope_sha256=reference['physical_slope_sha256'],
                applications=sum(r['solutions'][0]['inverse_applications'] for r in records),
                tape_term_visits=sum(r.get('tape_terms',0)*r['solutions'][0]['inverse_applications'] for r in records),
                factors=records)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--timings',type=Path)
    parser.add_argument('--border-baseline',action='store_true',help='solve the identical held-out target with the cached border')
    parser.add_argument('--workers',type=int,default=2)
    args = parser.parse_args()
    if args.border_baseline:
        if args.timings:
            parser.error('--timings is for the router comparison')
        result,timings = border_baseline(args.workers),{}
    else:
        result,timings = measure()
    for path,record in ((args.output,result),(args.timings,timings)):
        if path is not None:
            path.parent.mkdir(exist_ok=True,parents=True)
            with TemporaryDirectory(dir=path.parent) as tmp:
                temp = Path(tmp)/'result.json'
                temp.write_text(json.dumps(record,sort_keys=True,indent=2)+'\n')
                temp.replace(path)
