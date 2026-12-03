"""Reproduce the local obstructions, sibling profiles and costs of two-scope queries."""
from collections import Counter
from hashlib import sha256
from itertools import combinations, permutations, product
from pathlib import Path
from random import Random
import sys

from . import cnf_palette_joint_edit as joint
from . import measure_cnf_palette_single_edit as one

previous = one.previous
generator = one.prior
indexed = joint.indexed
LIMIT = previous.LIMIT
FULL = joint.FULL
COLORS = range(3)
PORTS = [(x,y) for y in range(3,6) for x in range(3)]


def local_audit():
    graph = generator.GADGET
    models = [w for w in product(COLORS,repeat=6)
              if all((w[u],w[v]) != (c,d) for u,c,v,d in graph)]
    universe = (1<<len(models))-1
    killed = {}
    for u,v in PORTS:
        for c,d in product(COLORS,repeat=2):
            edge = (u,c,v,d)
            if edge not in graph:
                killed[edge] = sum(1<<j for j,w in enumerate(models) if (w[u],w[v])==(c,d))
    def survivors(rows):
        dead = 0
        for row in rows:
            dead |= killed[row]
        return (universe ^ dead).bit_count()

    by_size = {}
    for size in range(1,5):
        histogram = Counter()
        for edits in combinations(killed,size):
            if not survivors(edits):
                scopes = len({(u,v) for u,_,v,_ in edits})
                histogram[scopes] += 1
        by_size[size] = dict(histogram)
    if len(models)!=18 or any(by_size[i] for i in (1,2,3)) or set(by_size[4])!={4}:
        raise AssertionError('unexpected minimal destruction on local models')
    witnesses = [
        [e for e in killed if (e[0],e[2])==(0,3)],
        [e for e in killed if e[0]==0 and e[2]==(3 if e[1]==0 else 4)],
        [(0,0,3,1),(0,0,3,2),(0,2,3,1),(0,1,4,2),(2,0,3,0)],
        [(0,0,3,1),(0,2,5,1),(1,0,5,0),(1,2,3,2)]]
    controls = []
    for count,rows in enumerate(witnesses,1):
        repairs = [survivors(rows[:i]+rows[i+1:]) for i in range(len(rows))]
        if survivors(rows) or not min(repairs) or len({(u,v) for u,_,v,_ in rows})!=count:
            raise AssertionError('obstruction or its repairs failed')
        controls.append(dict(scopes=count,edits=rows,models_after_removing_each=repairs))
    return dict(models=len(models),possible_exclusions=len(killed),obstructions_by_size_and_scopes=by_size,
                sharp_witnesses=controls)


def compatible_frames():
    return [tuple(3*p[b]+p[a] if swap else 3*p[a]+p[b] for a,b in product(COLORS,repeat=2))
            for p in permutations(COLORS) for swap in (False,True)]


def arm_census():
    """Exact parent-to-descendant relations at every clean chain length."""
    masks = previous.masks(generator.GADGET)
    frames = compatible_frames()
    transfers = set()
    for u,v in PORTS:
        perm = indexed.blocks.MATCHINGS[masks[u,v]]
        rows = [0]*9
        rest = [e for e in generator.GADGET if (e[0],e[2])!=(u,v)]
        for w in product(COLORS,repeat=6):
            if all((w[x],w[y])!=(c,d) for x,c,y,d in rest):
                terminal = 3*w[0]+w[1]
                child = 3*w[u]+perm.index(w[v])
                rows[terminal] |= 1<<child
        for frame in frames:
            transfers.add(tuple(rows[t] for t in frame))
    actions = [tuple(one.single.union_rows(s,move) for s in range(512)) for move in sorted(transfers)]
    layer = {joint.IDENTITY}
    reached = set(layer)
    layers = []
    while True:
        digest = sha256()
        for table in sorted(layer):
            for row in table:
                digest.update(row.to_bytes(2,'little'))
        layers.append(dict(count=len(layer),sha256=digest.hexdigest()))
        following = {tuple(action[row] for row in table) for table in layer for action in actions}
        if following==layer:
            break
        reached |= following
        layer = following
    return dict(one_step_transfers=len(transfers),distinct_at_any_length=len(reached),layers=layers,
                stable_from=len(layers)-1)


def sibling_census():
    masks = previous.masks(generator.GADGET)
    perms = {p:indexed.blocks.MATCHINGS[masks[p]] for p in PORTS}
    matrices = []
    for first,second in combinations(PORTS,2):
        rows = [0]*9
        for w in product(COLORS,repeat=6):
            if any(mask & (1<<(3*w[u]+w[v])) for (u,v),mask in masks.items()
                   if (u,v) not in (first,second)):
                continue
            x,y = (3*w[u]+perms[u,v].index(w[v]) for u,v in (first,second))
            rows[3*w[0]+w[1]] |= 1<<(9*x+y)
        matrices.append((bool(set(first)&set(second)),rows))

    frames = compatible_frames()
    representatives = [min(sum(1<<j for i,j in enumerate(f) if mask & (1<<i)) for f in frames)
                       for mask in range(512)]
    def counts(contexts):
        profiles = {True:set(), False:set()}
        for shared,rows in matrices:
            for boundary in contexts:
                profiles[shared].add(one.single.union_rows(boundary,rows))
        return dict(parent_contexts=len(contexts),sharing_vertex=len(profiles[True]),
                    disjoint_vertices=len(profiles[False]),union=len(profiles[False]|profiles[True]))
    layers = []
    for layer in one.transported_shape_layers()['layers']:
        contexts = [s for s,r in enumerate(representatives) if r in layer['representatives']]
        if len(contexts)!=layer['labeled']:
            raise AssertionError('incorrect parent-frame orbit count')
        layers.append(counts(contexts))
    return dict(port_pairs=len(matrices),arbitrary_parent_depths=layers)


def selector_audit():
    assignments = list(product(COLORS,repeat=4))
    checked = 0
    for target in assignments:
        for supplied in assignments:
            active = any((root==1 and left!=0 or root==2 and right!=0)
                         and (left==0 or supplied[left-1]!=target[left-1])
                         and (right==0 or supplied[1+right]!=target[1+right])
                         for root,left,right in product(COLORS,repeat=3))
            if active!=(target!=supplied):
                raise AssertionError('ternary selector did not project to the intended nogood')
            checked += 1
    return dict(point_assignments=len(assignments),forbidden_point_queries=checked)


def choose_pairs(index):
    scopes = sorted(index.base.source)
    first = scopes[0]
    def path(scope):
        meter = index.request_meter(LIMIT)
        return index._path(scope,meter)
    path_a = path(first)
    found = {}
    for second in scopes[1:]:
        path_b = path(second)
        shared = next((node for node in path_a if node in path_b),None)
        if shared is None:
            relation = 'residual'
        elif isinstance(shared,indexed.Edge):
            relation = 'conjunction'
        elif shared is path_a[1] and shared is path_b[1]:
            relation = 'siblings'
        else:
            relation = 'separate-branches'
        found.setdefault(relation,(first,second))
    return found


def query_panel(index, pairs, scopes, baseline_model, acquisition, eager_setup, seed):
    a,b = scopes
    left,right = index.source[a],index.source[b]
    setup = pairs.request_meter(LIMIT)
    profile = pairs.compile_pair(a,b,setup)
    rng = Random(seed)
    queries = [(left^(1<<x),right^(1<<y)) for x,y in product(range(9),repeat=2)]
    queries += [(FULL^(1<<x),FULL^(1<<y)) for x,y in product(range(9),repeat=2)]
    queries += [(rng.randrange(512),rng.randrange(512)) for _ in range(32)]
    rng.shuffle(queries)
    work = dict(compiled=0,on_demand=0,guarded_eager=0)
    fast = positives = 0
    first_amortized = dict(on_demand=None,guarded_eager=None)
    higher_peak = setup.peak
    eager_words = index.words + (index.n+4 if baseline_model is not None else 0)
    for i,(f,g) in enumerate(queries,1):
        meter = indexed.Meter(history=eager_words,limits=LIMIT)
        meter.visit('guard_full_pair_replacements',36)
        if baseline_model is None and (left & ~f)==(right & ~g)==0:
            answer = False
            fast += 1
        elif baseline_model is not None and all(
                not mask & (1<<(3*baseline_model[u]+baseline_model[v])) for (u,v),mask in ((a,f),(b,g))):
            answer = True
            fast += 1
        else:
            with index.trial_mask(a,f,0,meter), index.trial_mask(b,g,1,meter):
                answer = index.answer(meter,witness=False)[0]['verdict']=='sat'
        work['guarded_eager'] += meter.work
        call = pairs.request_meter(LIMIT)
        table_call = indexed.Meter(history=20,limits=LIMIT)
        if pairs.decide(a,b,f,g,call)!=answer or profile.allows(f,g,table_call)!=answer:
            raise AssertionError('compiled and eager pair decisions differed')
        work['compiled'] += table_call.work
        work['on_demand'] += call.work
        positives += answer
        higher_peak = max(higher_peak,meter.peak,call.peak)
        for label,initial in [('on_demand',acquisition),('guarded_eager',eager_setup)]:
            if first_amortized[label] is None and acquisition+setup.work+work['compiled'] <= initial+work[label]:
                first_amortized[label] = i
    return dict(join=profile.join,scopes=scopes,queries=len(queries),sat=positives,
                supported_joint_points=sum(row.bit_count() for row in profile.rows),
                profile_compilation=setup.work,query_work=work,guarded_shortcuts=fast,
                first_amortized_query=first_amortized,peak_after_recognition=higher_peak)


def panel(n, graph, seed, chosen=None):
    meter = indexed.Meter(limits=LIMIT)
    meter.visit('encode_supplied_pairs',6*len(graph))
    base = indexed.BlockIndex(n,previous.masks(graph),meter)
    acquisition = meter.work
    eager = base.request_meter(LIMIT)
    result,model = base.answer(eager)
    # Pair acquisition is priced independently of the competitor's checked witness.
    pairs = joint.PairIndex(base,meter)
    if pairs.baseline != (model is not None):
        raise AssertionError('joint preparation disagreed on the original verdict')
    chosen = choose_pairs(pairs) if chosen is None else chosen
    rows = {kind:query_panel(base,pairs,pair,model,meter.work,acquisition+eager.work,seed)
            for kind,pair in chosen.items()}
    rotation = rotation_panel(base,seed+57) if model is not None else None
    return dict(rotation=rotation,vertices=n,source_scopes=len(base.source),blocks=len(base.history),
                templates=pairs.templates,baseline=result['verdict'],root_calls=pairs.root_calls,
                root_method=pairs.root_method,
                setup_work=dict(recognition=acquisition,guarded_eager=acquisition+eager.work,pair_index=meter.work),
                pair_index_words=pairs.words,setup_peak=meter.peak,queries=rows)


def rotation_panel(base, seed):
    setup = base.request_meter(LIMIT)
    guard = joint.RotationGuard(base,setup)
    if not guard.profiles.baseline:
        raise AssertionError('positive symmetry control expected')
    rng = Random(seed)
    scopes = sorted(base.source)
    accepted = 0
    work = eager_work = 0
    for _ in range(128):
        a,b = rng.sample(scopes,2)
        masks = {s:base.source[s] for s in (a,b)}
        fresh = [(s,i) for s in masks for i in range(9) if not masks[s] & (1<<i)]
        for s,i in rng.sample(fresh,5):
            masks[s] |= 1<<i
        query = guard.request_meter(LIMIT)
        if guard.decide(masks,query) is not True:
            raise AssertionError('clean five-addition theorem failed on transported scopes')
        work += query.work
        eager = base.request_meter(LIMIT)
        with base.trial_mask(a,masks[a],0,eager), base.trial_mask(b,masks[b],1,eager):
            if base.answer(eager,witness=False)[0]['verdict']!='sat':
                raise AssertionError('rotation disagreed with full replacements')
        accepted += 1
        eager_work += eager.work
    return dict(queries=accepted,guard_setup_after_recognition=setup.work,guard_words=guard.words,
                guard_query_work=work,tentative_query_work=eager_work)


def raw_panel(core, seed):
    if core=='pinned':
        n,graph,changes = previous.interacting_family(1,*previous.edit_catalog()[:2])
    else:
        n,graph = generator.expand(4,generator.prior.rectangle_edges(generator.original_edges(4,'clique')))
        first = min(graph)
        changes = (first,next(e for e in sorted(graph) if (e[0],e[2])!=(first[0],first[2])))
    rel,names = generator.prior.rename(n,graph,seed)
    raw,matrix = previous.base.colors.from_conflicts(n,3,sorted(rel),seed+293)
    raw = tuple(map(tuple,raw))
    def clause(edge, alias=False):
        u,a,v,b = edge
        return (-matrix[2*u+int(alias)][1+3*u+names[u][a]],-matrix[2*v][1+3*v+names[v][b]])
    first,second = map(clause,changes)
    if core=='pinned':
        # The second operation can be neutral by duplicating an already-present clause.
        old = [next(e for e in sorted(graph) if (e[0],e[2])==(x[0],x[2])) for x in changes]
        cases = [('first-alone',(first,True),(clause(old[1]),True),True),
                 ('second-alone',(clause(old[0]),True),(second,True),True),
                 ('both',(first,True),(second,True),False)]
    else:
        cases = [('two-deletions',(first,False),(second,False),True),
                 ('two-redundant-copies',(clause(changes[0],True),True),(second,True),False)]
    meter = indexed.Meter(limits=LIMIT)
    stream = previous.raw_index.RawBlockStream(raw,meter)
    acquisition = meter.work
    queries = joint.RawPairQueries(stream,first,second,meter)
    rows = []
    for label,left,right,expected in cases:
        target = list(raw)
        for binary,add in (left,right):
            if add:
                target.append(binary)
            else:
                position = next(i for i,row in enumerate(target) if row==binary or row==binary[::-1])
                target.pop(position)
        cold = generator.prior.rule.solve(target,LIMIT,scheme='block-reuse')
        direct = stream.index.request_meter(LIMIT)
        with stream.trial(*left,0,direct),stream.trial(*right,1,direct):
            answer,_ = stream.answer(direct)
        warm = queries.request_meter(LIMIT)
        simple = queries.decide(left,right,warm)
        checked = queries.request_meter(LIMIT)
        decision,model = queries.checked_answer(left,right,checked)
        if cold['verdict']!=('sat' if expected else 'unsat') or answer['verdict']!=cold['verdict']:
            raise AssertionError('cold rebuild differs from nested trial')
        if simple!=expected or decision!=expected or (model is not None)!=expected:
            raise AssertionError('raw decisions differ from independent expected answer')
        if model is not None:
            true = {lit if model[i]==j else -lit for i,row in enumerate(stream.matrix)
                    for j,lit in enumerate(row)}
            if any(not any(lit in true for lit in row) for row in target):
                raise AssertionError('lift failed the edited source')
        nominal = queries.request_meter(previous.base.NOMINAL)
        try:
            queries.checked_answer(left,right,nominal)
            bounded = cold['verdict']
        except indexed.frontier.packed.LimitReached as exc:
            bounded = 'open-'+exc.resource
        rows.append(dict(operation=label,verdict=cold['verdict'],decision=warm.work,
                         raw_checked=checked.work,nominal_checked=bounded,cold_checked=cold['work'],
                         tentative_checked=direct.work))
    if stream.index.revision!=0:
        raise AssertionError('raw queries altered base revision')
    return dict(vertices=n,clauses=len(raw),seed=seed,acquisition=acquisition,profile_setup=meter.work,
                profile_words=queries.words,peak=meter.peak,queries=rows)


def residual_limits():
    results = []
    for n in (20,80,128,168):
        graph = generator.prior.rectangle_edges(generator.original_edges(n,'cycle'))
        setup = indexed.Meter(limits=LIMIT)
        base = indexed.BlockIndex(n,previous.masks(graph),setup)
        pairs = joint.PairIndex(base,setup)
        a,b = (0,1),(n//2,n//2+1)
        query = pairs.request_meter(previous.base.NOMINAL)
        if not pairs.decide(a,b,base.source[a],base.source[b],query):
            raise AssertionError('the even cycle has a two-color witness')
        trial = pairs.request_meter(previous.base.NOMINAL)
        try:
            profile = pairs.compile_pair(a,b,trial)
            if profile.rows!=(FULL,)*9:
                raise AssertionError('omitting opposite edges permits all 81 endpoint tuples')
            pinned = '81-points'
        except indexed.frontier.packed.LimitReached as exc:
            pinned = 'open-'+exc.resource
        row = dict(vertices=n,setup=setup.work,pinned_result=pinned,pinned_work=trial.work,
                   on_demand='sat',on_demand_work=query.work)
        if n==20:
            enumeration = pairs.request_meter(previous.base.NOMINAL)
            try:
                joint.joint_residual(base.roots,base.slots[a],base.slots[b],enumeration,force_enumeration=True)
            except indexed.frontier.packed.LimitReached as exc:
                row.update(assignment_enumeration='open-'+exc.resource,enumeration_work=enumeration.work)
            else:
                raise AssertionError('unexpected completion of brute residual enumeration')
        results.append(row)
    return results

def measure():
    graphs = {}
    for core in (3,4):
        n = core
        graph = generator.prior.rectangle_edges(generator.original_edges(n,'clique'))
        for depth in (1,2,3):
            n,graph = generator.expand(n,graph)
            seed = 854000+100*core+depth
            graphs[f'clique-{core}/depth-{depth}'] = panel(n,generator.shuffle(n,graph,seed),seed)
    graph = generator.damage.composed_graph(2,[(0,1)]*2,generator.GADGET)
    graph.update((0,c,1,d) for c,d in product(COLORS,repeat=2) if c!=d)
    graphs['parallel-with-direct-constraint'] = panel(10,graph,854500,{'conjunction':((0,3),(0,7))})
    return dict(local=local_audit(),selectors=selector_audit(),sibling_census=sibling_census(),arm_census=arm_census(),
                graphs=graphs,raw={kind:raw_panel(kind,seed) for kind,seed in [('pinned',855100),('K4',855200)]},
                residual_limits=residual_limits(),limits=vars(LIMIT))


if __name__=='__main__':
    generator.prior.io.write(Path(sys.argv[1]),measure())
