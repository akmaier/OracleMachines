"""Measure independent single-scope SAT queries, clean recursive classes and exact limits."""
from collections import Counter
from itertools import permutations, product
from pathlib import Path
from random import Random
import sys

from . import cnf_palette_single_edit as single
from . import measure_cnf_palette_block_stream as previous

prior = previous.prior
indexed = single.indexed
LIMIT = previous.LIMIT


def core_contexts(n, edges):
    """Independent finite oracle on unexpanded ordinary graphs."""
    colors = list(product(range(3), repeat=n))
    return {edge: {(assignment[edge[0]], assignment[edge[1]]) for assignment in colors
                   if all(assignment[u] != assignment[v] for u,v in edges if (u,v) != edge)}
            for edge in edges}


def families(n, edges, depths, seed):
    graph = prior.prior.rectangle_edges(edges)
    contexts = core_contexts(n, edges)
    # The generator transports the predicted leaf class independently of the recognizer.
    labels = {edge: (9 if any(a!=b for a,b in outside) else 3 if outside else 0)
              for edge,outside in contexts.items()}
    for depth in range(1, depths+1):
        inputs = sorted(labels)
        old_n = n
        n,graph = prior.expand(n,graph)
        labels = {(x,y):labels[inputs[(y-old_n)//4]] for x,_,y,_ in graph}
        seed += 1
        names = Random(seed+13).sample(range(n), n)
        expected = {indexed.pair(names[x],names[y]):size for (x,y),size in labels.items()}
        yield depth, n, prior.shuffle(n,graph,seed), expected


def guarded_query(index, model, base_sat, edge, meter):
    # Give the eager competitor a verified base verdict and a checked model when SAT.
    scope, bit = single.named_bit(edge)
    original = index.source[scope]
    remove = bool(original & bit)
    meter.visit('guard_independent_edit', 23)
    u,c,v,d = edge
    if not base_sat and not remove:
        return False, True
    if base_sat and (remove or (model[u],model[v])!=(c,d)):
        return True, True
    with index.trial(edge, not remove, 0, meter):
        result,_ = index.answer(meter, witness=False)
    return result['verdict']=='sat', False


def graph_panel(n, graph, expected, seed):
    meter = indexed.Meter(limits=LIMIT)
    meter.visit('encode_supplied_pairs', 6*len(graph))
    index = indexed.BlockIndex(n, previous.masks(graph), meter)
    acquisition, initial_peak = meter.work, meter.peak
    general_meter = index.request_meter(LIMIT)
    effects = single.RootEffects(index,general_meter)
    effect_work = general_meter.work
    profiles = single.DecisionProfiles(effects,general_meter)
    clean_meter = index.request_meter(LIMIT)
    clean = single.CleanDecisionProfiles(index,clean_meter)
    if clean.scopes != profiles.scopes or clean.baseline != profiles.baseline:
        raise AssertionError('certified specialization differs from general contexts')
    distribution = Counter()
    for scope,(mask,outside) in clean.scopes.items():
        size = expected[scope]
        target = {0:0,3:mask,9:511}[size]
        if outside != target:
            raise AssertionError('constructed original core predicts a different leaf response')
        distribution[size] += 1
    queries = [(u,a,v,b) for u,v in sorted(index.source) for a,b in product(range(3),repeat=2)]
    Random(seed).shuffle(queries)
    flip_histogram = Counter()
    generic_query = profiles.request_meter(LIMIT)
    for edge in queries:
        flip_histogram['sat' if profiles.flip(edge,generic_query) else 'unsat'] += 1
    # Compare exact returned residual masks (including neutral changes) with an
    # independently updated hierarchy. These correctness checks are outside timings.
    for edge in queries[:64]:
        scope, bit = single.named_bit(edge)
        root, changed = effects.flip(edge,effects.request_meter(LIMIT))
        with index.trial(edge, not bool(index.source[scope]&bit), 0, index.request_meter(LIMIT)):
            if index.slots[root].mask != changed:
                raise AssertionError('shortcut predicted an incorrect residual mask')

    eager_meter = index.request_meter(LIMIT)
    base_result,model = index.answer(eager_meter)
    base_sat = base_result['verdict']=='sat'
    if base_sat != clean.baseline:
        raise AssertionError('initial decisions differ')
    eager_words = index.words + (n+4 if model is not None else 0)
    eager_setup = acquisition+eager_meter.work
    general_setup = acquisition+general_meter.work
    clean_setup = acquisition+clean_meter.work
    totals = dict(eager=eager_setup, general=general_setup, clean=clean_setup)
    first = dict(general=None,clean=None)
    count = min(len(queries),3072)
    shortcuts = 0
    peak_eager = max(initial_peak,eager_meter.peak)
    for step,edge in enumerate(queries[:count],1):
        meter = indexed.Meter(history=eager_words,limits=LIMIT)
        correct,shortcut = guarded_query(index,model,base_sat,edge,meter)
        shortcuts += int(shortcut)
        peak_eager = max(peak_eager,meter.peak)
        totals['eager'] += meter.work
        for label,rule in [('general',profiles),('clean',clean)]:
            check = rule.request_meter(LIMIT)
            if rule.flip(edge,check) != correct:
                raise AssertionError('guarded solver disagrees with profile')
            totals[label] += check.work
            if first[label] is None and totals[label] <= totals['eager']:
                first[label] = step

    return dict(vertices=n,source_scopes=len(expected),blocks=len(index.history),
                residual_scopes=len(index.roots),baseline=base_sat,templates=effects.template_count,
                certified_keys=clean.template_count,distinct_profile_records=clean.record_count,
                root_method=clean.root_method,
                residual_solver_calls=clean.root_calls,source_classes=dict(distribution),
                all_single_flips=dict(flip_histogram),verified_profile_bits=9*len(expected),
                checked_root_flips=min(64,len(queries)),matched_distinct_queries=count,
                guarded_shortcuts=shortcuts,first_amortized_query=first,
                setup_work=dict(recognition=acquisition,root_effects=effect_work,
                                general=general_setup,clean=clean_setup,eager=eager_setup),
                resident_words=dict(eager=eager_words,effects=effects.words,decisions=profiles.words,
                                    clean=clean.words),
                peak_words=dict(eager=peak_eager,general=max(initial_peak,general_meter.peak),
                                clean=max(initial_peak,clean_meter.peak)),
                per_profile_flip=generic_query.work//len(queries),total_work=totals)


def raw_panel(n, seed):
    core = prior.original_edges(n,'clique')
    total,graph = prior.expand(n,prior.prior.rectangle_edges(core))
    rel,names = prior.prior.rename(total,graph,seed)
    raw,matrix = previous.base.colors.from_conflicts(total,3,sorted(rel),seed+293)
    raw = tuple(map(tuple,raw))
    meter = indexed.Meter(limits=LIMIT)
    stream = previous.raw_index.RawBlockStream(raw,meter)
    acquisition = meter.work
    queries = single.RawDecisionQueries(stream,meter,clean=True)
    setup = meter.work
    eager_meter = stream.index.request_meter(LIMIT)
    original,_ = stream.answer(eager_meter,witness=False)
    if (original['verdict']=='sat') != queries.profiles.baseline:
        raise AssertionError('base decision differs')
    u,a,v,b = min(graph)
    x,y = 1+3*u+names[u][a],1+3*v+names[v][b]
    existing = (-matrix[2*u][x],-matrix[2*v][y])
    alias = (-matrix[2*u+1][x],-matrix[2*v][y])
    rows = []
    for label,clause,add in [('delete',existing,False),('alias',alias,True),('duplicate',existing,True)]:
        check = queries.request_meter(LIMIT)
        answer = queries.query(clause,add,check)
        expected = n==3 or not add
        trial = stream.index.request_meter(LIMIT)
        cold_target = list(raw)
        if add:
            cold_target.append(clause)
        else:
            position = next(i for i,row in enumerate(raw) if len(row)==2 and set(row)==set(clause))
            cold_target.pop(position)
        cold = prior.prior.rule.solve(cold_target,LIMIT,scheme='block-reuse')
        info,placement = stream.trial_answer(clause,add,0,trial)
        if (info['verdict']=='sat')!=expected or answer!=expected or info['verdict']!=cold['verdict']:
            raise AssertionError('cold, eager and shortcut decisions differ')
        if placement is not None:
            true = {lit if placement[r]==j else -lit for r,row in enumerate(stream.matrix)
                    for j,lit in enumerate(row)}
            if any(not any(lit in true for lit in row) for row in cold_target):
                raise AssertionError('external model failed edited CNF')
        # An application requesting a model routes a positive shortcut to the eager witness path.
        witness_meter = queries.request_meter(LIMIT)
        verdict,checked = queries.checked_answer(clause,add,witness_meter)
        if verdict!=expected or checked!=placement:
            raise AssertionError('checked dispatch differed on a stable source')
        nominal = queries.request_meter(previous.base.NOMINAL)
        try:
            queries.checked_answer(clause,add,nominal)
            nominal_checked = 'sat' if expected else 'unsat'
        except indexed.frontier.packed.LimitReached as exc:
            nominal_checked = 'open-'+exc.resource
        rows.append(dict(operation=label,sat=answer,profile_decision=check.work,
                         profiled_with_checked_model=witness_meter.work,nominal_checked=nominal_checked,
                         eager_with_checked_model=trial.work,cold_with_checked_model=cold['work']))
    if stream.index.revision!=0:
        raise AssertionError('independent raw queries mutated the stream')
    return dict(seed=seed,clauses=len(raw),baseline=original['verdict'],raw_acquisition=acquisition,
                clean_setup_including_acquisition=setup,peak_words=meter.peak,
                retained_words=queries.words,queries=rows)


def finite_audit():
    graph = prior.GADGET
    scopes = previous.masks(graph)
    transitions = Counter()
    for scope, mask in scopes.items():
        fixed = {e for e in graph if (e[0],e[2]) != scope}
        allowed = {equal: set() for equal in (True,False)}
        for assignment in product(range(3),repeat=6):
            if all((assignment[u],assignment[v])!=(c,d) for u,c,v,d in fixed):
                u,v = scope
                allowed[assignment[0]==assignment[1]].add((assignment[u],assignment[v]))
        equal_bits = sum(1<<(3*c+d) for c,d in allowed[True])
        if equal_bits!=mask or len(allowed[False])!=9:
            raise AssertionError('local three-state identity failed direct enumeration')
        transitions[str((len(allowed[True]),len(allowed[False])))] += 1
    equality = 511 ^ indexed.blocks.IDENTITY_MASK
    distinct = set()
    for support in range(512):
        meter = indexed.Meter(limits=LIMIT)
        index = indexed.BlockIndex(3,{(0,1):511,(0,2):511^support,(1,2):equality},meter)
        profiles = single.DecisionProfiles(single.RootEffects(index,meter),meter)
        outcomes = sum(1<<j for j in range(9) if profiles.flip((0,j//3,1,j%3),meter))
        if outcomes!=support:
            raise AssertionError('triple did not realize its nine selected responses')
        distinct.add(outcomes)
    return dict(local_scopes=len(scopes),truth_assignments_per_omission=729,
                equal_unequal_context_sizes=dict(transitions),
                distinguishable_single_scope_profiles=len(distinct),probes=9*len(distinct))


def transported_shape_layers():
    """Exact closure under choosing an edge of a fresh copy and rebinding its two terminal frames."""
    masks = previous.masks(prior.GADGET)
    oriented = [(x,y) for y in range(3,6) for x in range(3)]
    frames = [tuple(3*p[b]+p[a] if swap else 3*p[a]+p[b] for a,b in product(range(3),repeat=2))
              for p in permutations(range(3)) for swap in (False,True)]

    def rename(mask, transform):
        return sum(1<<j for i,j in enumerate(transform) if mask & (1<<i))

    representatives = [min(rename(mask,f) for f in frames) for mask in range(512)]
    key = [tuple(masks[x,y] for x in range(3)) for y in range(3,6)]
    tables = single.local_responses(key,indexed.Meter(limits=LIMIT))
    moves = {r:set() for r in representatives}
    for (u,v),rows in zip(oriented,tables):
        fixed = {e for e in prior.GADGET if (e[0],e[2])!=(u,v)}
        direct = [0]*9
        for assignment in product(range(3),repeat=6):
            if all((assignment[x],assignment[y])!=(a,b) for x,a,y,b in fixed):
                direct[3*assignment[0]+assignment[1]] |= 1<<(3*assignment[u]+assignment[v])
        if tuple(direct)!=rows:
            raise AssertionError('single-hole relation differs from direct enumeration')
        perm = indexed.blocks.MATCHINGS[masks[u,v]]
        # Align the omitted child's right endpoint to its left along its own matching.
        transform = tuple(3*a+perm.index(b) for a,b in product(range(3),repeat=2))
        for parent in range(512):
            child = rename(single.union_rows(parent,rows),transform)
            moves[representatives[parent]].add(representatives[child])
    current = set(representatives)
    layers = []
    while True:
        layers.append(dict(labeled=sum(r in current for r in representatives),
                           classes=len(current),representatives=sorted(current)))
        following = set().union(*(moves[r] for r in current))
        if current==following:
            break
        if not following < current:
            raise AssertionError('all-state reachability must descend to a fixed point')
        current=following
    return dict(layers=layers,stable_transitions={r:sorted(moves[r]) for r in sorted(current)})


def large_cycles():
    rows = []
    for n in (32,128,512):
        graph=prior.prior.rectangle_edges(prior.original_edges(n,'cycle'))
        total,graph=prior.expand(n,graph)
        fixed=prior.shuffle(total,graph,839000+n)
        meter=indexed.Meter(limits=LIMIT)
        meter.visit('encode_supplied_pairs',6*len(fixed))
        index=indexed.BlockIndex(total,previous.masks(fixed),meter)
        recognition=meter.work
        profile=single.CleanDecisionProfiles(index,meter)
        if profile.root_calls!=1 or any(mask!=511 for _,mask in profile.scopes.values()):
            raise AssertionError('cycle did not collapse to a single leaf class')
        rows.append(dict(core_vertices=n,vertices=total,source_scopes=len(profile.scopes),
                         instance_queries_covered=512*len(profile.scopes),root_calls=profile.root_calls,
                         recognition=recognition,total_work=meter.work,peak_words=meter.peak,
                         profile_words=profile.words,distinct_profile_records=profile.record_count))
    return rows


def limits_panel():
    # A long easy cycle has no private block. Its local edge-effect map is
    # available even when arbitrary residual assignment enumeration exhausts work.
    n=20
    graph=prior.prior.rectangle_edges(prior.original_edges(n,'cycle'))
    meter=indexed.Meter(limits=previous.base.NOMINAL)
    index=indexed.BlockIndex(n,previous.masks(graph),meter)
    effects=single.RootEffects(index,meter)
    effect_work=meter.work
    try:
        single.DecisionProfiles(effects,meter)
    except indexed.frontier.packed.LimitReached as exc:
        resource=exc.resource
    else:
        raise AssertionError('expected to exceed nominal cap during residual enumeration')
    cold=index.request_meter(previous.base.NOMINAL)
    result,_=index.answer(cold)
    alternate=index.request_meter(previous.base.NOMINAL)
    clean=single.CleanDecisionProfiles(index,alternate)
    if not clean.baseline or any(support!=511 for _,support in clean.scopes.values()):
        raise AssertionError('cycle equality and inequality should both extend')
    return dict(vertices=n,blocks=len(index.history),effect_setup_with_recognition=effect_work,
                symmetry_profile_work_after_recognition=alternate.work,symmetry_root_calls=clean.root_calls,
                decision_compilation='open',resource=resource,work=meter.work,
                ordinary_verdict=result['verdict'],ordinary_work_after_recognition=cold.work)


def measure():
    panels = {}
    definitions=[('triangle',3,prior.original_edges(3,'clique'),3),
                 ('four-clique',4,prior.original_edges(4,'clique'),3),
                 ('five-clique',5,prior.original_edges(5,'clique'),2),
                 ('clique-with-triangle',6,prior.original_edges(4,'clique')+[(0,4),(0,5),(4,5)],2)]
    for i,(name,n,edges,depths) in enumerate(definitions):
        for depth,total,graph,expected in families(n,edges,depths,831000+100*i):
            panels[f'{name}/{depth}']=graph_panel(total,graph,expected,832000+100*i+depth)
    return dict(graphs=panels,raw=[raw_panel(3,833100),raw_panel(4,833200),raw_panel(4,833201)],
                residual_limit=limits_panel(),finite_audit=finite_audit(),large_cycles=large_cycles(),
                arbitrary_boundaries=transported_shape_layers(),limits=vars(LIMIT))


if __name__=='__main__':
    prior.prior.io.write(Path(sys.argv[1]),measure())
