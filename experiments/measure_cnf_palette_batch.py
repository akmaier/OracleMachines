"""Measure multi-scope edits on recovered ternary hierarchies and certify a hidden matching."""
from contextlib import ExitStack
from itertools import combinations, permutations, product
from math import comb, factorial
from pathlib import Path
from random import Random
import sys

from . import cnf_palette_batch as batch
from . import measure_cnf_palette_joint_edit as previous

indexed = batch.indexed
source = previous.previous
generator = previous.generator
LIMIT = previous.LIMIT
FULL = batch.FULL
COLORS = range(3)


def extensions():
    return [w for w in product(COLORS,repeat=6)
            if all((w[x],w[y])!=(a,b) for x,a,y,b in generator.GADGET)]


def local_matching_certificate():
    original = extensions()
    twisted = [(u,v,(center-1)%3,(first-1)%3,second,third)
               for u,v,center,first,second,third in original]
    common = (0,2,1,1,1,2)
    if common not in original or common not in twisted:
        raise AssertionError('the two local variants need a common model')
    rows = {}
    for label,models in [('blocking',original),('free',twisted)]:
        port_pairs = sorted({((w[2],w[3]),(w[0],w[4])) for w in models if w[:2]==(0,2)})
        pins = ((1,1),(0,2))
        simultaneous = sum((w[2:4],(w[0],w[4]))==pins for w in models)
        if not all(any(pair[i]==pin for pair in port_pairs) for i,pin in enumerate(pins)):
            raise AssertionError('a single pin failed at the common boundary')
        if (simultaneous>0)!=(label=='free') or (pins in port_pairs)!=(label=='free'):
            raise AssertionError('the joint pin did not distinguish the two site types')
        rows[label] = dict(models=len(models), boundary_02_port_pairs=port_pairs,
                           both_pins_over_all_boundaries=simultaneous)
    return dict(common_model=common, sites=rows)


def expand_model(n, graph, model):
    local = {}
    for w in extensions():
        local.setdefault(w[:2],w[2:])
    out = list(model)
    for (u,v),mask in sorted(source.masks(graph).items()):
        perm = indexed.blocks.MATCHINGS[mask]
        out.extend(local[model[u],perm.index(model[v])])
    total,expanded = generator.expand(n,graph)
    if len(out)!=total or any((out[u],out[v])==(a,b) for u,a,v,b in expanded):
        raise AssertionError('generated model failed the expanded source')
    return total,expanded,out


def matching_family(m):
    """A fixed triangle core, pairwise disjoint clean sites and a common full model."""
    n = 3
    graph = generator.prior.rectangle_edges(generator.original_edges(n,'clique'))
    model = [0,1,2]
    depth = 2
    while len(graph)//3 < m:
        n,graph,model = expand_model(n,graph,model)
        depth += 1
    mid,graph,model = expand_model(n,graph,model)
    sites = [(n+4*i,n+4*i+1) for i in range(m)]
    masks = source.masks(graph)
    palette = [tuple(COLORS) for _ in range(mid)]
    for u,v in sites:
        perm = indexed.blocks.MATCHINGS[masks[u,v]]
        a,b = model[u],perm.index(model[v])
        # Make the matching the identity and the chosen boundary (0,2).
        left = [1]*3
        left[a],left[b] = 0,2
        palette[u] = tuple(left)
        palette[v] = tuple(left[perm.index(c)] for c in COLORS)
    graph = {(u,palette[u][a],v,palette[v][b]) for u,a,v,b in graph}
    model = [palette[v][c] for v,c in enumerate(model)]
    offsets = {scope:mid+4*i for i,scope in enumerate(sorted(masks))}
    total,graph,model = expand_model(mid,graph,model)
    left,right = [],[]
    for site in sites:
        start = offsets[site]
        left.append(((start,start+1),4))       # local (2,3) pinned to (1,1)
        right.append(((site[0],start+2),2))   # local (0,4) pinned to (0,2)
    if len({v for port,_ in left+right for v in port})!=4*m:
        raise AssertionError('query endpoints collided')
    return total,graph,model,left,right,depth


def rewire(n, graph, right, mate):
    names = list(range(n))
    for ((u,v),_),j in zip(right,mate):
        names[u],names[v] = right[j][0]
    return {generator.canonical(names[x],a,names[y],b) for x,a,y,b in graph}


def pin_masks(left, right, flags):
    return {scope:FULL^(1<<code) for ports,chosen in zip((left,right),flags)
            for (scope,code),flag in zip(ports,chosen) if flag}


def sequential(index, masks, meter, witness):
    with ExitStack() as trials:
        blocks = 0
        for scope,mask in masks.items():
            info = trials.enter_context(index.trial_mask(scope,mask,index.revision,meter))
            blocks += info['blocks_visited']
        info,model = index.answer(meter,witness=witness)
    return info['verdict'],model,blocks


def simultaneous(index, masks, meter, witness):
    with index.trial_masks(masks,index.revision,meter) as routing:
        info,model = index.answer(meter,witness=witness)
    return info['verdict'],model,routing


def flags_for(m, bits):
    return tuple(bool(bits&(1<<i)) for i in range(m))


def profile_audit(m, variants, seed, exhaustive_flags=False):
    n,graph,common,left,right,depth = matching_family(m)
    rng = Random(seed)
    signatures = set()
    total_queries = max_setup = max_peak = direct_checks = 0
    original_masks = source.masks(graph)
    for mate in variants:
        variant = rewire(n,graph,right,mate)
        masks = source.masks(variant)
        if any(masks[s]!=original_masks[s] for s,_ in left+right):
            raise AssertionError('port masks leaked the hidden permutation')
        if any((common[x],common[y])==(a,b) for x,a,y,b in variant):
            raise AssertionError('common full witness failed')
        setup = indexed.Meter(limits=LIMIT)
        setup.visit('encode_supplied_pairs',6*len(variant))
        index = indexed.BlockIndex(n,masks,setup)
        kernel = batch.compile_matching_queries(index,left,right,setup)
        if kernel is None or kernel.mate!=mate:
            raise AssertionError('recognizer failed to recover the withheld permutation')
        max_setup = max(max_setup,setup.work)
        max_peak = max(max_peak,setup.peak)
        signature = []
        controls = [(1<<i,1<<j) for i in range(m) for j in range(m)]
        if exhaustive_flags:
            controls += list(product(range(1<<m), repeat=2))
        else:
            controls += [(rng.randrange(1<<m),rng.randrange(1<<m)) for _ in range(12)]
        for t,(a,b) in enumerate(controls):
            flags = flags_for(m,a),flags_for(m,b)
            meter = indexed.Meter(history=kernel.words,limits=LIMIT)
            verdict = kernel.decide(*flags,meter)
            expected = not any(flags[0][i] and flags[1][j] for i,j in enumerate(mate))
            if verdict != expected:
                raise AssertionError('compiled flags differed from the planted control')
            # Independently solve the actual replacements on every probe in small
            # families, and at least one matched, one random query at larger widths.
            if m<=4 or t in (mate[0],m*m,m*m+1):
                ans,_,_ = simultaneous(index,pin_masks(left,right,flags),index.request_meter(LIMIT),False)
                if (ans=='sat')!=verdict:
                    raise AssertionError('block solver disagreed with the compact response')
                direct_checks += 1
            if t<m*m:
                signature.append(verdict)
            total_queries += 1
        signatures.add(tuple(signature))
    return dict(pairs=m,vertices=n,edges=len(original_masks),depth=depth,distinct_probed_responses=len(signatures),
                predicted_responses=str(factorial(m)),required_bits=(factorial(m)-1).bit_length(),
                queries=total_queries,direct_checks=direct_checks,worst_cold_work=max_setup,
                worst_peak_words=max_peak,standalone_words=6+m)


def branch_order(index):
    def address(scope):
        path = []
        block = index.slots[scope].reader
        while block is not None:
            path.append(block.nodes)
            block = block.output.reader
        return tuple(reversed(path)),scope
    return sorted(index.source,key=address)


def check_model(model, target):
    return all(not mask & (1<<(3*model[x]+model[y])) for (x,y),mask in target.items())


def twist_free_sites(graph, left, free):
    shifted = {v for i in free for v in left[i][0]}
    return {(u,(a-1)%3 if u in shifted else a, v,(b-1)%3 if v in shifted else b)
            for u,a,v,b in graph}


def partial_matching_audit(m):
    n,graph,model,left,right,_ = matching_family(m)
    expected_masks = source.masks(graph)
    catalog = []
    rng = Random(878500+m)
    direct_checks = flag_checks = 0
    for rank in range(m+1):
        seen = set()
        for active in combinations(range(m),rank):
            free = sorted(set(range(m))-set(active))
            twisted = twist_free_sites(graph,left,free)
            for assigned in permutations(range(m),rank):
                # The free labels fill the rest of a permutation in a fixed order.
                mate = [None]*m
                for i,j in zip(active,assigned):
                    mate[i] = j
                names = mate.copy()
                for i,j in zip(free,sorted(set(range(m))-set(assigned))):
                    names[i] = j
                variant = rewire(n,twisted,right,names)
                masks = source.masks(variant)
                if any(masks[s]!=expected_masks[s] for s,_ in left+right) or not check_model(model,masks):
                    raise AssertionError('partial matching lost a common local mask or witness')
                setup = indexed.Meter(limits=LIMIT)
                index = indexed.BlockIndex(n,masks,setup)
                kernel = batch.compile_matching_queries(index,left,right,setup)
                if kernel is None or kernel.mate!=tuple(mate):
                    raise AssertionError('partial matching failed acquisition')
                signature = []
                for i,j in product(range(m),repeat=2):
                    flags = flags_for(m,1<<i),flags_for(m,1<<j)
                    ok = kernel.decide(*flags,indexed.Meter(history=kernel.words,limits=LIMIT))
                    if ok!=(mate[i]!=j):
                        raise AssertionError('incorrect singleton-pair response')
                    signature.append(ok)
                seen.add(tuple(signature))
                flag_checks += m*m
                flags = flags_for(m,rng.randrange(1<<m)),flags_for(m,rng.randrange(1<<m))
                ans,_,_ = simultaneous(index,pin_masks(left,right,flags),index.request_meter(LIMIT),False)
                if (ans=='sat')!=kernel.decide(*flags,indexed.Meter()):
                    raise AssertionError('direct graph solve disagreed on a mixed flag word')
                direct_checks += 1
        if len(seen)!=comb(m,rank)**2 * factorial(rank):
            raise AssertionError('partial matching count differed at fixed rank')
        catalog.append(len(seen))
    return dict(pairs=m,distinct_by_rank=catalog,distinct_total=sum(catalog),common_full_witness=True,
                singleton_pair_probes=flag_checks,mixed_direct_graph_checks=direct_checks)


def draw_masks(originals, t, rng):
    mode = t%6
    if mode==0:
        masks = [old ^ (1<<rng.randrange(9)) for old in originals]
    elif mode==1:
        masks = [FULL ^ (1<<rng.randrange(9)) for _ in originals]
    elif mode==2:
        masks = [old & ~(1<<rng.choice([i for i in range(9) if old&(1<<i)])) for old in originals]
    elif mode==3:
        masks = [rng.randrange(512) for _ in originals]
    elif mode==4:
        masks = [old | (1<<rng.randrange(9)) for old in originals]
    else:
        masks = [old if rng.random()<0.75 else rng.randrange(512) for old in originals]
    return masks


def fixed_port_workload(index, scopes, model, base_cost, rng):
    k = len(scopes)
    setup = index.request_meter(LIMIT)
    profile = batch.compile_marked(index,scopes,setup)
    if len(profile.steps)>3*k-2:
        raise AssertionError('compressed expression exceeds the all-size node bound')
    originals = [index.source[s] for s in scopes]
    witness_bits = None if model is None else [1<<(3*model[x]+model[y]) for x,y in scopes]
    before = index.revision
    keys = ('sequential','batched','profile')
    totals = dict.fromkeys(keys,0)
    guarded = dict.fromkeys(keys,0)
    peaks = dict.fromkeys(keys,0)
    sat = fast = marks = compiled = sequential_visits = lifted = 0
    witness_cost = dict(sequential=0,batched=0)
    first = None
    for t in range(24):
        masks = draw_masks(originals,t,rng)
        guard_cost = 7*k+4
        shortcut = (all((old & ~new)==0 for old,new in zip(originals,masks)) if model is None else
                    all(not mask & bit for mask,bit in zip(masks,witness_bits)))
        fast += shortcut
        verdicts = []
        for method in keys:
            if method=='profile':
                meter = indexed.Meter(history=profile.words,limits=LIMIT)
                ok = profile.decide(masks,meter)
            else:
                meter = index.request_meter(LIMIT)
                meter.reserve(8*k+8)
                meter.visit('bind_supplied_batch_order',7*k+3)
                updates = dict(zip(scopes,masks))
                if method=='batched':
                    verdict,_,r = simultaneous(index,updates,meter,False)
                    marks += r['marked_blocks']
                    compiled += r['compiled_blocks']
                else:
                    verdict,_,visits = sequential(index,updates,meter,False)
                    sequential_visits += visits
                ok = verdict=='sat'
            verdicts.append(ok)
            totals[method] += meter.work
            guarded[method] += guard_cost + (0 if shortcut else meter.work)
            peaks[method] = max(peaks[method],meter.peak)
        if len(set(verdicts))!=1 or (shortcut and verdicts[0]!=(model is not None)):
            raise AssertionError('guarded/eager/compiled query disagreement')
        sat += verdicts[0]
        if first is None and setup.work+guarded['profile'] <= guarded['sequential']:
            first = t+1
        if t<6:
            # Positive answers must actually reconstruct the changed model even
            # when all residual masks and the cached verdict stayed the same.
            for name,query in [('sequential',sequential),('batched',simultaneous)]:
                meter = index.request_meter(LIMIT)
                meter.visit('bind_supplied_batch_order',7*k+3)
                meter.reserve(8*k+8)
                verdict,w,_ = query(index,dict(zip(scopes,masks)),meter,True)
                if (verdict=='sat')!=verdicts[0] or (w is not None and not check_model(w,{**index.source,**dict(zip(scopes,masks))})):
                    raise AssertionError('checked model differs from joint decision')
                witness_cost[name] += meter.work
            lifted += verdicts[0]
    if max(peaks.values())+k+4>LIMIT.storage:
        raise AssertionError('guard metadata exceeded the common storage cap')
    if before!=index.revision:
        raise AssertionError('batch workload changed the source revision')
    return dict(width=k,queries=24,sat=sat,guarded_shortcuts=fast,compiled_steps=len(profile.steps),
                profile_words=profile.words,guard_words=k+4,guard_setup=12*k+3,compilation_after_recognition=setup.work,compile_peak=setup.peak,
                query_work=totals,guarded_query_work=guarded,query_peaks=peaks,
                first_amortized_vs_guarded_sequential=first,
                guarded_end_to_end={name:base_cost+12*k+3+v+(setup.work if name=='profile' else 0)
                                    for name,v in guarded.items()},
                sequential_block_visits=sequential_visits,marked_blocks=marks,batch_block_compiles=compiled,
                checked_requests=6,checked_sat=lifted,checked_query_cost=witness_cost)


def graph_panels():
    panels = {}
    for core in (3,4):
        n = core
        graph = generator.prior.rectangle_edges(generator.original_edges(n,'clique'))
        for depth in (1,2,3):
            n,graph = generator.expand(n,graph)
            seed = 878000+100*core+depth
            actual = generator.shuffle(n,graph,seed)
            meter = indexed.Meter(limits=LIMIT)
            meter.visit('encode_supplied_pairs',6*len(actual))
            index = indexed.BlockIndex(n,source.masks(actual),meter)
            recognition = meter.work
            info,model = index.answer(meter)
            rng = Random(seed)
            ordered = branch_order(index)
            rows = {}
            for k in (3,4,9,27,81,243):
                if k>len(ordered):
                    continue
                start = rng.randrange(1+len(ordered)-k)
                for shape,ports in [('near',ordered[start:start+k]),('spread',rng.sample(ordered,k))]:
                    rows[f'{shape}/{k}'] = fixed_port_workload(index,ports,model,meter.work,rng)
            panels[f'clique-{core}/depth-{depth}'] = dict(vertices=n,source_scopes=len(ordered),
                blocks=len(index.history),core_vertices=len(index.live),baseline=info['verdict'],
                recognition=recognition,recognition_and_witness=meter.work,acquisition_peak=meter.peak,rows=rows)
    return panels


def raw_workload(kind, seed, *, core_scheme='residual'):
    if kind=='pinned':
        n,graph,changes = source.interacting_family(1,*source.edit_catalog()[:2])
        extra = next(e for e in sorted(graph) if (e[0],e[2]) not in [(x[0],x[2]) for x in changes])
        cases = [('both-plus-duplicate',[(e,True,False) for e in changes]+[(extra,True,False)],False),
                 ('cancel-one',[(e,True,False) for e in changes]+[(changes[0],False,False)],True)]
    elif kind=='four-scopes':
        n,graph = 6,generator.GADGET
        four = [(0,0,3,1),(0,2,5,1),(1,0,5,0),(1,2,3,2)]
        cases = [('four',[(e,True,False) for e in four],False)]
        cases.extend((f'remove-{i}',[(e,True,False) for j,e in enumerate(four) if j!=i],True)
                     for i in range(4))
    else:
        n,graph = generator.expand(4,generator.prior.rectangle_edges(generator.original_edges(4,'clique')))
        one_each = {}
        for e in sorted(graph):
            one_each.setdefault((e[0],e[2]),e)
        selected = list(one_each.values())[::6][:8]
        cases = [('eight-deletions',[(e,False,False) for e in selected],True),
                 ('eight-alias-additions',[(e,True,True) for e in selected],False)]
    rel,names = generator.prior.rename(n,graph,seed)
    raw,matrix = source.base.colors.from_conflicts(n,3,sorted(rel),seed+293)
    raw = tuple(map(tuple,raw))
    setup = indexed.Meter(limits=LIMIT)
    stream = source.raw_index.RawBlockStream(raw,setup)
    original,_ = stream.answer(setup,witness=False)
    addresses = {}
    for _,ops,_ in cases:
        for (u,a,v,b),_,alias in ops:
            addresses[u,v] = (-matrix[2*u+int(alias)][1+3*u+names[u][a]],-matrix[2*v][1+3*v+names[v][b]])
    compilation = stream.index.request_meter(LIMIT)
    raw_profile = batch.RawMarkedQueries(stream,addresses.values(),compilation,core_scheme=core_scheme)
    rows = []
    for label,ops,expected in cases:
        edits = [((-matrix[2*u+int(alias)][1+3*u+names[u][a]],-matrix[2*v][1+3*v+names[v][b]]),add)
                 for (u,a,v,b),add,alias in ops]
        target = list(raw)
        for clause,add in edits:
            if add:
                target.append(clause)
            else:
                i = next(i for i,row in enumerate(target) if row==clause or row==clause[::-1])
                target.pop(i)
        cold = generator.prior.rule.solve(target,LIMIT,scheme='block-reuse')
        costs = {}
        for route in ('sequence','batch'):
            for witness in (False,True):
                meter = stream.index.request_meter(LIMIT)
                with ExitStack() as stack:
                    if route=='sequence':
                        for clause,add in edits:
                            stack.enter_context(stream.trial(clause,add,stream.index.revision,meter))
                    else:
                        stack.enter_context(stream.trial_many(edits,0,meter))
                    info,w = stream.answer(meter,witness=witness)
                if info['verdict']!=('sat' if expected else 'unsat') or cold['verdict']!=info['verdict']:
                    raise AssertionError('raw batch and cold edited source disagree')
                if expected and witness:
                    truth = {lit if w[i]==j else -lit for i,row in enumerate(stream.matrix)
                             for j,lit in enumerate(row)}
                    if any(not any(lit in truth for lit in row) for row in target):
                        raise AssertionError('raw lifted model misses a materialized clause')
                costs[route+('-checked' if witness else '-decision')] = meter.work
        for witness in (False,True):
            meter = raw_profile.request_meter(LIMIT)
            answer,w = raw_profile.answer(iter(edits),meter,witness=witness)
            if answer!=expected or (w is not None)!=(expected and witness):
                raise AssertionError('compiled raw dispatch failed')
            if w is not None:
                truth = {lit if w[i]==j else -lit for i,row in enumerate(stream.matrix)
                         for j,lit in enumerate(row)}
                if any(not any(lit in truth for lit in row) for row in target):
                    raise AssertionError('compiled positive answer failed the edited CNF')
            costs['profile'+('-checked' if witness else '-decision')] = meter.work
        nominal = stream.index.request_meter(source.base.NOMINAL)
        try:
            with stream.trial_many(edits,0,nominal):
                bounded = stream.answer(nominal)[0]['verdict']
        except indexed.frontier.packed.LimitReached as exc:
            bounded = 'open-'+exc.resource
        rows.append(dict(operation=label,width=len(ops),expected=cold['verdict'],cost=costs,
                         cold_checked=cold['work'],warm_nominal_checked=bounded))
    result = dict(clauses=len(raw),baseline=original['verdict'],setup_including_verdict=setup.work,
                  acquisition_peak=setup.peak,profile_extra_setup=compilation.work,
                  profile_peak_including_base=compilation.peak,profile_words_including_base=raw_profile.words,rows=rows)
    if core_scheme!='residual':
        core = raw_profile.profile.core_table
        result['selected_core'] = type(getattr(core,'table',core)).__name__
    return result


def local_points(index, ports, meter):
    """Sparse explicit joint table on a single innermost block at a residual root."""
    reader = index.slots[ports[0]].reader
    if not reader or any(index.slots[s].reader is not reader for s in ports):
        raise ValueError('expected scopes in one block')
    roots = list(index.roots)
    root_position = next(i for i,(_,_,slot) in enumerate(roots) if slot is reader.output)
    u,v,slot = roots[root_position]
    other = sum(1<<j for j,n in enumerate(slot.counts) if n>((reader.mask>>j)&1))
    outside = 0
    with indexed.workspace(meter):
        meter.reserve(8*len(roots)+12)
        meter.visit('prepare_sparse_outside',10*len(roots)+40)
        for t in range(9):
            if other & (1<<t):
                continue
            roots[root_position] = (u,v,indexed.Edge((),FULL^(1<<t)))
            with indexed.workspace(meter):
                if indexed.residual_model(len(index.live),roots,meter) is not None:
                    outside |= 1<<t
    fixed = []
    named = {scope:i for i,scope in enumerate(ports)}
    coords = [None]*len(ports)
    for j,row in enumerate(reader.edges):
        for i,(edge,reverse) in enumerate(row):
            a,b = (j+3,i) if reverse else (i,j+3)
            key = reader.nodes[a],reader.nodes[b]
            meter.visit('bind_sparse_block_scope',20)
            if key in named:
                coords[named[key]] = a,b
                if edge.counts!=tuple((index.source[key]>>p)&1 for p in range(9)):
                    raise ValueError('sparse control expects one direct producer at a queried input')
            else:
                fixed.append((a,b,edge.mask))
    tuples = {}
    meter.reserve(12)
    for w in product(COLORS,repeat=6):
        meter.visit('enumerate_sparse_block',8+5*len(fixed))
        if not outside&(1<<(3*w[0]+w[1])) or any(mask&(1<<(3*w[a]+w[b])) for a,b,mask in fixed):
            continue
        meter.visit('record_sparse_point',5*len(ports)+9)
        point = tuple(1<<(3*w[a]+w[b]) for a,b in coords)
        if point not in tuples:
            meter.reserve(len(point)+16)
        tuples[point] = None
    # Charge both containers during conversion, then discard the construction index.
    meter.reserve(len(tuples)+4)
    meter.release(8*len(tuples)+8)
    return tuple(tuples)


def explicit_panel():
    n,g = generator.expand(3,generator.prior.rectangle_edges(generator.original_edges(3,'clique')))
    graph = generator.shuffle(n,g,878992)
    setup = indexed.Meter(limits=LIMIT)
    setup.visit('encode_supplied_pairs',6*len(graph))
    index = indexed.BlockIndex(n,source.masks(graph),setup)
    reader = index.history[0]
    candidates = sorted(s for s in index.source if index.slots[s].reader is reader)
    rng = Random(878993)
    rows = []
    for k in (3,4,6,9):
        ports = rng.sample(candidates,k)
        ext = index.request_meter(LIMIT)
        table = local_points(index,ports,ext)
        words = ext.live-index.words-512
        compiled = index.request_meter(LIMIT)
        profile = batch.compile_marked(index,ports,compiled)
        cost = {'sparse':0,'profile':0}
        sat = 0
        # The three-port table is checked on every possible point, including
        # points inconsistent on a shared vertex. Wider panels include sampled pins.
        pins = list(product(range(9),repeat=k)) if k==3 else [tuple(rng.randrange(9) for _ in ports) for _ in range(48)]
        queries = [[FULL^(1<<v) for v in point] for point in pins]
        queries.extend([rng.randrange(512) for _ in ports] for _ in range(64))
        for masks in queries:
            meter = indexed.Meter(history=words,limits=LIMIT)
            ok = False
            meter.visit('bind_sparse_query',5*k)
            for point in table:
                meter.visit('try_sparse_point',2)
                for mask,bit in zip(masks,point):
                    meter.visit('read_sparse_coordinate',4)
                    if mask & bit:
                        break
                else:
                    ok = True
                    break
            cost['sparse'] += meter.work
            check = indexed.Meter(history=profile.words,limits=LIMIT)
            if profile.decide(masks,check)!=ok:
                raise AssertionError('factorized and explicit local table disagree')
            cost['profile'] += check.work
            sat += ok
        rows.append(dict(width=k,joint_points=len(table),queries=len(queries),sat=sat,query_work=cost,
                         recognition=setup.work,explicit_compilation=ext.work,compiled_setup=compiled.work,
                         explicit_words=words,profile_words=profile.words))
    return rows


def dense_flags(mate, meter):
    """Materialize one verdict bit per flag vector using the already certified wiring."""
    m = len(mate)
    alphabet = 1<<m
    words = (alphabet*alphabet+63)//64
    meter.reserve(words+4)
    meter.visit('initialize_dense_flag_table',words)
    table = [0]*words
    with indexed.workspace(meter):
        meter.reserve(alphabet+4)
        paired = [0]*alphabet
        for a in range(alphabet):
            meter.visit('bind_dense_left_flags',8)
            if a:
                bit = a & -a
                partner = mate[bit.bit_length()-1]
                paired[a] = paired[a^bit] | (0 if partner is None else 1<<partner)
            allowed = (alphabet-1)^paired[a]
            b = allowed
            while True:
                address = (a<<m)|b
                meter.visit('write_dense_flag_bit',8)
                table[address//64] |= 1<<(address%64)
                if not b:
                    break
                b = (b-1)&allowed
    return table


def matching_costs(m, seed):
    n,g,_,left,right,_ = matching_family(m)
    rng = Random(seed)
    mate = tuple(rng.sample(range(m),m))
    graph = rewire(n,g,right,mate)
    meter = indexed.Meter(limits=LIMIT)
    meter.visit('encode_supplied_pairs',6*len(graph))
    index = indexed.BlockIndex(n,source.masks(graph),meter)
    acquisition = meter.work
    cal = index.request_meter(LIMIT)
    compact = batch.compile_matching_queries(index,left,right,cal)
    if compact.mate!=mate:
        raise AssertionError('failed to acquire cost-panel wiring')
    controls = index.request_meter(LIMIT)
    _,model = index.answer(controls)
    ports = [s for s,_ in left+right]
    gen = index.request_meter(LIMIT)
    general = batch.compile_marked(index,ports,gen)
    explicit = indexed.Meter(history=compact.words,limits=LIMIT)
    required = ((1<<(2*m))+63)//64
    try:
        table = dense_flags(compact.mate,explicit)
    except indexed.frontier.packed.LimitReached as exc:
        table = None
        dense_result = 'open-'+exc.resource
    else:
        dense_result = 'complete'
        if sum(word.bit_count() for word in table)!=3**m:
            raise AssertionError('wrong number of admissible flag vectors')
    work = dict(source_guarded_batch=0,compact=0,arbitrary_masks=0)
    if table is not None:
        work['dense_flags'] = 0
    sat = fast = 0
    first_amortized = None
    baseline_masks = [index.source[s] for s in ports]
    for t in range(512):
        if t%4==0:
            i = rng.randrange(m)
            a,b = 1<<i,1<<mate[i]
        elif t%4==1:
            a,b = 1<<rng.randrange(m),1<<rng.randrange(m)
        elif t%4==2:
            a,b = rng.randrange(1<<m),0
        else:
            a,b = rng.randrange(1<<m),rng.randrange(1<<m)
        flags = flags_for(m,a),flags_for(m,b)
        query = indexed.Meter(history=compact.words,limits=LIMIT)
        answer = compact.decide(*flags,query)
        work['compact'] += query.work
        if table is not None:
            # Inputs are Boolean flag arrays on every route; charge packing before lookup.
            x,y = (sum(1<<i for i,f in enumerate(side) if f) for side in flags)
            address = (x<<m)|y
            work['dense_flags'] += 8*m+6
            if bool(table[address//64]&(1<<(address%64)))!=answer:
                raise AssertionError('explicit flag lookup disagreed')
        updates = pin_masks(left,right,flags)
        dispatch = index.request_meter(LIMIT)
        dispatch.visit('bind_flags_and_test_saved_witness',12*m+4)
        dispatch.reserve(24*m+12)
        if check_model(model,updates):
            other = 'sat'
            fast += 1
        else:
            other = simultaneous(index,updates,dispatch,False)[0]
        if (other=='sat')!=answer:
            raise AssertionError('source guard or fallback disagreed')
        work['source_guarded_batch'] += dispatch.work
        arbitrary = indexed.Meter(history=general.words+2*m+4,limits=LIMIT)
        arbitrary.visit('bind_flags_to_general_masks',8*m+4)
        masks = [updates.get(s,old) for s,old in zip(ports,baseline_masks)]
        if general.decide(masks,arbitrary)!=answer:
            raise AssertionError('general masks disagreed with flag specialization')
        work['arbitrary_masks'] += arbitrary.work
        if first_amortized is None and cal.work+work['compact'] <= controls.work+work['source_guarded_batch']:
            first_amortized = t+1
        sat += answer
    return dict(pairs=m,vertices=n,queries=512,sat=sat,source_guard_hits=fast,recognition=acquisition,
                compact_setup=cal.work,general_setup=gen.work,source_guard_setup=controls.work,
                dense_result=dense_result,dense_words_required=required,dense_extra_setup=explicit.work,
                compact_words=compact.words,general_words=general.words,query_work=work,
                first_amortized_compact_vs_guarded_batch=first_amortized)


def measure():
    small = [profile_audit(m,permutations(range(m)),875000+m,m<=3) for m in (1,2,3,4,5)]
    for m in (12,27):
        rng = Random(875200+m)
        mates = {tuple(range(m)),tuple(reversed(range(m)))}
        mates.update(tuple(rng.sample(range(m),m)) for _ in range(6))
        small.append(profile_audit(m,sorted(mates),875300+m))
    return dict(local_matching_certificate=local_matching_certificate(),
                matching_family=small,partial_matchings=[partial_matching_audit(m) for m in (1,2,3,4)],
                graphs=graph_panels(),explicit_single_block=explicit_panel(),
                flag_workloads=[matching_costs(m,879350+m) for m in (3,5,8,12,16,27)],
                raw={kind:raw_workload(kind,879000+j) for j,kind in enumerate(("pinned","four-scopes","K4"))},
                work_limit=LIMIT.work,storage_limit=LIMIT.storage)



def timings():
    """Wall time on matched projected sources, separate from the deterministic ledger."""
    import platform
    from statistics import median
    from time import perf_counter_ns

    n = 4
    graph = generator.prior.rectangle_edges(generator.original_edges(n,'clique'))
    for _ in range(3):
        n,graph = generator.expand(n,graph)
    graph = generator.shuffle(n,graph,880991)
    design = indexed.BlockIndex(n,source.masks(graph),indexed.Meter(limits=LIMIT))
    ordered = branch_order(design)
    rows = []
    rng = Random(880992)
    for shape,ports in [('near',ordered[510:510+243]),('spread',rng.sample(ordered,3))]:
        original = [design.source[s] for s in ports]
        requests = [draw_masks(original,t,rng) for t in range(24)]
        elapsed = {key:[] for key in ('sequential','batched','profile')}
        expected = None
        for repetition in range(5):
            methods = list(elapsed)
            rng.shuffle(methods)
            for method in methods:
                start = perf_counter_ns()
                setup = indexed.Meter(limits=LIMIT)
                setup.visit('encode_supplied_pairs',6*len(graph))
                base = indexed.BlockIndex(n,source.masks(graph),setup)
                verdict,model = base.answer(setup)
                initial = [base.source[s] for s in ports]
                if method=='profile':
                    profile = batch.compile_marked(base,ports,base.request_meter(LIMIT))
                sample = []
                for masks in requests:
                    if model is None and all((old & ~new)==0 for old,new in zip(initial,masks)):
                        ok = False
                    elif model is not None and all(not mask&(1<<(3*model[u]+model[v]))
                                                   for (u,v),mask in zip(ports,masks)):
                        ok = True
                    elif method=='profile':
                        ok = profile.decide(masks,indexed.Meter(history=profile.words,limits=LIMIT))
                    else:
                        run = base.request_meter(LIMIT)
                        run.reserve(8*len(ports)+8)
                        run.visit('bind_supplied_batch_order',7*len(ports)+3)
                        operation = simultaneous if method=='batched' else sequential
                        ok = operation(base,dict(zip(ports,masks)),run,False)[0]=='sat'
                    sample.append(ok)
                elapsed[method].append(round((perf_counter_ns()-start)/1_000_000,3))
                if expected is not None and sample!=expected:
                    raise AssertionError('timed methods returned different results')
                expected = sample
        rows.append(dict(shape=shape,width=len(ports),requests=len(requests),sat=sum(expected),
                         samples_ms=elapsed,median_ms={k:median(v) for k,v in elapsed.items()}))
    return dict(python=platform.python_version(),system=platform.system(),machine=platform.machine(),
                repeats=5,rows=rows)


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--timings':
        generator.prior.io.write(Path(sys.argv[2]),timings())
    else:
        generator.prior.io.write(Path(sys.argv[1]),measure())
