"""Audit color-orbit realizability, test forest compression and compare metered queries."""
from itertools import combinations, permutations, product
from math import factorial
from pathlib import Path
from random import Random

from . import cnf_palette_boundary as boundary
from . import measure_cnf_palette_batch as prior

indexed = boundary.indexed
COLORS = boundary.DIGITS
LIMIT = prior.LIMIT


def path_lists(target):
    """Jaffke--Jansen Lemma 15 specialized to three colors, numbered 0, 1, 2."""
    width = len(target)
    length = 6*width+2
    lists = [2]+[(1<<(j%3)) | (1<<((j+1)%3)) for j in range(1,length-1)]+[2]
    taps = []
    for i,c in enumerate(target):
        tap = next(j for j in range(6*i+2,6*i+6) if not lists[j] & (1<<c))
        lists[tap] = 7
        taps.append(tap)
    return lists,taps


def path_extends(lists, taps, word):
    domains = lists.copy()
    for tap,c in zip(taps,word):
        domains[tap] &= ~(1<<c)
    reached = domains[0]
    for allowed in domains[1:]:
        reached = sum(1<<d for d in COLORS if allowed & (1<<d) and reached & ~(1<<d))
    return bool(reached)


def exterior_graph(width, allowed):
    """One anonymous reference triangle and a private path per excluded labeled tuple."""
    excluded = (w for w in product(COLORS,repeat=width) if not allowed & (1<<boundary.orbit_index(w)))
    return rejecting_graph(width,excluded)


def rejecting_graph(width, excluded):
    size = width+3
    anchor = tuple(range(width,size))
    edges = list(combinations(anchor,2))
    for target in excluded:
        lists,taps = path_lists(target)
        edges.extend((size+j,size+j+1) for j in range(len(lists)-1))
        edges.extend((a,size+j) for j,mask in enumerate(lists)
                     for c,a in enumerate(anchor) if not mask & (1<<c))
        edges.extend((i,size+tap) for i,tap in enumerate(taps))
        size += len(lists)
    return size,edges


def orbit_tester(word):
    """An ordinary graph that enforces exactly the equality pattern of its terminals."""
    size = len(word)
    first,edges = {},[]
    for i,c in enumerate(word):
        if c in first:
            # Adjacent auxiliary vertices force their two common neighbors to agree.
            u = first[c]
            edges.extend(((u,size),(u,size+1),(i,size),(i,size+1),(size,size+1)))
            size += 2
        else:
            first[c] = i
    edges.extend(combinations(first.values(),2))
    return size,edges


class GraphOracle:
    """Independent ordinary-graph encoding with one Boolean per vertex/color."""
    def __init__(self, size, edges):
        import z3
        self.z3 = z3
        self.solver = z3.Solver()
        self.vertex = [[z3.Bool(f'c{v}_{c}') for c in COLORS] for v in range(size)]
        self.edges = edges
        clauses = []
        for row in self.vertex:
            clauses.append(z3.Or(row))
            clauses.extend(z3.Or(z3.Not(a),z3.Not(b)) for a,b in combinations(row,2))
        for u,v in edges:
            clauses.extend(z3.Or(z3.Not(a),z3.Not(b)) for a,b in zip(self.vertex[u],self.vertex[v]))
        self.solver.add(clauses)

    def extends(self, colors):
        return self.pinned(tuple(enumerate(colors)))

    def pinned(self, pins):
        status = self.solver.check(*(self.vertex[i][c] for i,c in pins))
        if status == self.z3.unsat:
            return False
        if status != self.z3.sat:
            raise AssertionError('unresolved independent SAT query')
        model = self.solver.model()
        w = [next(c for c,literal in enumerate(row) if self.z3.is_true(model.eval(literal)))
             for row in self.vertex]
        if any(w[i]!=c for i,c in pins) or any(w[u]==w[v] for u,v in self.edges):
            raise AssertionError('invalid independent coloring witness')
        return True


def path_audit():
    rows = []
    for width in range(5):
        words = list(product(COLORS, repeat=width))
        for target in words:
            lists,taps = path_lists(target)
            if any(path_extends(lists,taps,w) != (target!=w) for w in words):
                raise AssertionError('tuple rejection failed on its actual path lists')
        rows.append(dict(width=width,tuples=len(words),comparisons=len(words)**2))
    return rows


def graph_audit():
    import z3
    rows = []
    rng = Random(880615)
    for width in range(5):
        words = list(product(COLORS,repeat=width))
        patterns = list(boundary.representatives(width))
        count = boundary.orbit_count(width)
        if [boundary.orbit_index(w) for w in patterns] != list(range(count)):
            raise AssertionError('orbit indices are not contiguous')
        for i,w in enumerate(patterns):
            size,edges = orbit_tester(w)
            ref = GraphOracle(size,edges)
            if any(ref.extends(c) != (boundary.orbit_index(c)==i) for c in words):
                raise AssertionError('ordinary gluing test did not isolate its orbit')
        full = (1<<count)-1
        catalogs = range(full+1) if width<=3 else sorted(
            {full^(1<<i) for i in range(count)} | {0,full,1,rng.getrandbits(count),rng.getrandbits(count)})
        accepted = negatives = max_size = gluing = 0
        for bits in catalogs:
            size,edges = exterior_graph(width,bits)
            max_size = max(max_size,size)
            ref = GraphOracle(size,edges)
            queries = words if width<=3 else patterns+[rng.choice(words) for _ in range(6)]
            for w in queries:
                result = ref.extends(w)
                if result != bool(bits & (1<<boundary.orbit_index(w))):
                    raise AssertionError('ordinary graph differs from its promised relation')
                accepted += result
                negatives += not result
            # One completely unpinned future context, glued at the named vertices.
            probe = rng.randrange(count)
            n,testing = orbit_tester(patterns[probe])
            rename = lambda v: v if v<width else size+v-width
            combined = edges+[(rename(u),rename(v)) for u,v in testing]
            if GraphOracle(size+n-width,combined).extends(()) != bool(bits & (1<<probe)):
                raise AssertionError('two uncolored graphs failed the gluing identity')
            gluing += 1
        rows.append(dict(width=width,orbits=count,possible_responses=str(1<<count),
                         graphs_checked=len(catalogs),sat_pins=accepted,unsat_pins=negatives,
                         actual_gluings=gluing,tester_queries=count*len(words),max_vertices=max_size))
    return dict(z3=z3.get_version_string(),rows=rows)


def matching_tree(m, mate, free=()):
    edges = []
    size = 2*m
    for i,j in enumerate(mate):
        if i in free:
            edges.extend(((i,size),(size,m+j)))
            size += 1
        else:
            edges.append((i,m+j))
        if i:
            edges.extend(((i-1,size),(size,i)))
            size += 1
    return size,edges


def forest_audit():
    rows = []
    for m in (1,2,3,4,5):
        variants = 0
        signatures = set()
        for mate in permutations(range(m)):
            size,edges = matching_tree(m,mate)
            meter = indexed.Meter(limits=LIMIT)
            ext = boundary.ColorExterior(size,edges,range(2*m),meter)
            forest = ext.compile_forest(meter)
            signature = []
            for i,j in product(range(m),repeat=2):
                domains = [2]*m+[4]*m
                domains[i] = domains[m+j] = 1
                ans = forest.allows(domains,meter)
                if ans == (mate[i]==j):
                    raise AssertionError('tree did not separate the chosen pair')
                signature.append(ans)
            signatures.add(tuple(signature))
            variants += 1
        if len(signatures)!=factorial(m):
            raise AssertionError('tree matching signatures collided')
        rows.append(dict(pairs=m,distinct_signatures=len(signatures),probes=variants*m*m))
    return rows


def cubic_tree(width):
    neighbors = [(0,i) for i in (1,2,3)]
    leaves = [1,2,3]
    size = 4
    while len(leaves)<width:
        old = leaves.pop(0)
        leaves.extend((size,size+1))
        neighbors.extend(((old,size),(old,size+1)))
        size += 2
    return size,neighbors,leaves


def profile_costs(size, edges, named, seed, *, methods_to_run=None):
    setup = indexed.Meter(limits=LIMIT)
    graph = boundary.ColorExterior(size,edges,named,setup)
    width = len(named)
    methods = {}
    stats = {}
    base_orbit = None
    for key in ('direct','lazy-guarded','lazy-orbit','orbit','forest','full-tree','factors','structure'):
        if methods_to_run is not None and key not in methods_to_run:
            continue
        prep = indexed.Meter(history=graph.words,limits=LIMIT)
        try:
            if key=='lazy-guarded':
                profile = None
                model = graph.extension((7,)*width,prep)
                prep.visit('project_base_coloring',12*width+5)
                if model is not None:
                    base_orbit = boundary.orbit_index(tuple(model[v] for v in named))
            elif key=='orbit':
                profile = graph.compile_orbits(prep)
            elif key in ('factors','structure'):
                profile = graph.compile_structure(prep) if key=='structure' else graph.compile_factors(prep)
            elif key in ('forest','full-tree'):
                profile = graph.compile_forest(prep,prune=key=='forest')
                if profile is None:
                    stats[key] = dict(outcome='declined',prepare=prep.work,prepare_peak=prep.peak)
                    continue
            else:
                profile = None
        except indexed.frontier.packed.LimitReached as exc:
            stats[key] = dict(outcome='open-'+exc.resource,prepare=prep.work,prepare_peak=prep.peak,
                              residual_calls=prep.counts['solve_pinned_exterior'])
            continue
        resident = profile.words if profile is not None else graph.words
        if key=='lazy-guarded':
            resident += 4
        methods[key] = profile
        stats[key] = dict(outcome='complete',prepare=prep.work,prepare_peak=prep.peak,
                          resident_words=resident,query_work=0,query_peak=0,
                          work_at_request={},residual_calls=prep.counts['solve_pinned_exterior'],guard_hits=0,
                          representative_probes=prep.counts['orbit_representatives_probed'])
    rng = Random(seed)
    caches = {'lazy-orbit':{},'lazy-guarded':{}}
    queries = []
    for i in range(96):
        if i%4==0 and queries:
            previous = rng.choice(queries)
            perm = rng.choice(boundary.RELABELINGS)
            colors = tuple(perm[c] for c in previous)
        else:
            colors = tuple(rng.choice(COLORS) for _ in named)
        queries.append(colors)
    hits = sat = 0
    decisions = []
    for i,colors in enumerate(queries):
        verdicts = []
        domains = tuple(1<<c for c in colors)
        for key,p in methods.items():
            row = stats[key]
            meter = indexed.Meter(history=row['resident_words'],limits=LIMIT)
            if key=='direct' or isinstance(p,boundary.ForestTable):
                meter.visit('convert_point_to_domains', 3*width+2)
            if key=='direct':
                verdict = graph.extension(domains,meter) is not None
            elif key in caches:
                cache = caches[key]
                meter.visit('index_sparse_orbit', 12*width+10)
                orbit = boundary.orbit_index(colors)
                if key=='lazy-guarded' and (base_orbit is None or base_orbit==orbit):
                    row['guard_hits'] += 1
                    verdict = base_orbit is not None
                elif orbit not in cache:
                    meter.reserve(8+2*width)
                    meter.visit('normalize_lazy_query', 7*width+12)
                    rel = {}
                    canonical = [rel.setdefault(c,len(rel)) for c in colors]
                    cache[orbit] = graph.extension(tuple(1<<c for c in canonical),meter) is not None
                    row['resident_words'] += 8
                    verdict = cache[orbit]
                else:
                    hits += key=='lazy-orbit'
                    verdict = cache[orbit]
            elif isinstance(p,(boundary.OrbitTable,boundary.FactorTable)):
                verdict = p.point(colors,meter)
            else:
                verdict = p.allows(domains,meter)
            verdicts.append(verdict)
            row['residual_calls'] += meter.counts['solve_pinned_exterior']
            row['query_work'] += meter.work
            row['query_peak'] = max(row['query_peak'],meter.peak)
            if i+1 in (1,8,32,len(queries)):
                row['work_at_request'][str(i+1)] = setup.work+row['prepare']+row['query_work']
        if len(set(verdicts))!=1:
            raise AssertionError('point-query strategies disagree')
        sat += verdicts[0]
        decisions.append('1' if verdicts[0] else '0')
    return dict(vertices=size,edges=len(edges),width=width,acquisition=setup.work,
                acquisition_peak=setup.peak,queries=len(queries),sat=sat,decisions=''.join(decisions),
                cache_hits=hits,methods=stats)


def cost_panel():
    examples = {}
    for m in (2,3,4,8):
        size,edges = matching_tree(m,tuple(reversed(range(m))))
        # A long private tail increases source size and leaves all boundary answers unchanged.
        tail = 5*m
        edges.extend([(0,size)]+[(v,v+1) for v in range(size,size+tail-1)])
        examples[f'paired-tree-{m}'] = (size+tail,edges,list(range(2*m)))
    for r in (3,6,9):
        examples[f'cubic-tree-{r}'] = cubic_tree(r)
    size,edges = hypergraph(3,2,[(0,2,4),(1,3,5),(1,2,5),(0,3,4)])
    examples['odd-cycles'] = (size,edges,list(range(6)))
    examples['cycle'] = (8,[(i,(i+1)%8) for i in range(8)],list(range(0,8,2)))
    examples['four-clique'] = (4,list(combinations(range(4),2)),list(range(3)))
    return {key:profile_costs(*case,881450+i) for i,(key,case) in enumerate(examples.items())}


def expand_ports(size, graph, ports):
    """Choose one descendant incident to the same exposed endpoint of each original edge."""
    offset = {s:size+4*i for i,s in enumerate(sorted(prior.source.masks(graph)))}
    selected = [(u,offset[u,v]+1) for u,v in ports]
    size,graph = prior.generator.expand(size,graph)
    return size,graph,selected


def marked_workload(size, edge_list, ports, depth, seed):
    graph = {(min(u,v),c,max(u,v),c) for u,v in edge_list for c in COLORS}
    for _ in range(depth):
        size,graph,ports = expand_ports(size,graph,ports)
    rel,frames = prior.generator.prior.rename(size,graph,seed)
    names = Random(seed+13).sample(range(size),size)
    actual = {prior.generator.canonical(names[x],c,names[y],d) for x,c,y,d in rel}
    scopes = [indexed.pair(names[u],names[v]) for u,v in ports]
    setup = indexed.Meter(limits=LIMIT)
    setup.visit('encode_supplied_pairs',6*len(actual))
    index = indexed.BlockIndex(size,prior.source.masks(actual),setup)
    base,model = index.answer(setup)
    original = [index.source[s] for s in scopes]
    rng = Random(seed+17)
    cases = [prior.draw_masks(original,t,rng) for t in range(30)]
    cases.extend([[511]*len(scopes),original])
    # Preserve each edge's original restriction and pin its exposed endpoint.
    for colors in product(COLORS,repeat=len(ports)):
        masks = []
        for (u,v),old,c in zip(ports,original,colors):
            starts_left = names[u]<names[v]
            pin = frames[u][c]
            masks.append(old | sum(1<<j for j in range(9) if (j//3 if starts_left else j%3)!=pin))
        cases.append(masks)
    expected = []
    direct_work = 0
    guarded_source = setup.work+12*len(scopes)+3
    shortcuts = []
    for masks in cases:
        run = index.request_meter(LIMIT)
        run.reserve(8*len(scopes)+8)
        run.visit('bind_supplied_batch_order',7*len(scopes)+3)
        verdict,_,_ = prior.simultaneous(index,dict(zip(scopes,masks)),run,False)
        expected.append(verdict=='sat')
        direct_work += run.work
        shortcut = (all((old & ~mask)==0 for old,mask in zip(original,masks)) if model is None else
                    all(not mask & (1<<(3*model[u]+model[v])) for (u,v),mask in zip(scopes,masks)))
        shortcuts.append(shortcut)
        guarded_source += 7*len(scopes)+4+(0 if shortcut else run.work)
    routes = {}
    for scheme in ('residual','orbit','forest','factors','structure'):
        prep = index.request_meter(LIMIT)
        try:
            profile = prior.batch.compile_marked(index,scopes,prep,core_scheme=scheme)
        except indexed.frontier.packed.LimitReached as exc:
            routes[scheme] = dict(status='open-'+exc.resource,setup=prep.work,peak=prep.peak)
            continue
        selected = getattr(profile.core_table,'table',profile.core_table)
        peak = work = guard_hits = guarded_work = searched = 0
        for masks,correct,shortcut in zip(cases,expected,shortcuts):
            run = indexed.Meter(history=profile.words,limits=LIMIT)
            ok = profile.decide(masks,run)
            if ok!=correct:
                raise AssertionError('marked exterior decision differs from tentative source edits')
            if shortcut and ok!=(model is not None):
                raise AssertionError('invalid base-model guard')
            guard_hits += shortcut
            work += run.work
            searched += run.counts['boundary_search_candidates']
            guarded_work += 7*len(scopes)+4+(0 if shortcut else run.work)
            peak = max(peak,run.peak)
        routes[scheme] = dict(status='complete',selected=type(selected).__name__,prepare=prep.work,
                              prepare_peak=prep.peak,standalone_words=profile.words,
                              boundary=getattr(selected,'width',None),query_work=work,query_peak=peak,
                              query_search_candidates=searched,prepare_residual_calls=prep.counts['solve_pinned_exterior'],
                              recognized_cycles=prep.counts['recognized_tapped_cycles'],guarded_hits=guard_hits,guarded_total=setup.work+prep.work+
                              12*len(scopes)+3+guarded_work)
    return dict(vertices=size,depth=depth,ports=len(scopes),residual_vertices=len(index.live),
                acquisition_and_baseline=setup.work,baseline=base['verdict'],routes=routes,
                requests=len(expected),sat=sum(expected),batched_query_work=direct_work,guarded_batched_total=guarded_source,
                pinned_response=''.join('1' if ok else '0' for ok in expected[-3**len(ports):]))


def marked_panel():
    cycle = [(i,(i+1)%10) for i in range(10)]
    rows = {}
    for h in (1,2,3):
        for depth in (0,1,2):
            rows[f'cycle-{h}-depth-{depth}'] = marked_workload(
                10,cycle,[(2*i,2*i+1) for i in range(h)],depth,882020+10*h+depth)
        if len({rows[f'cycle-{h}-depth-{d}']['pinned_response'] for d in (0,1,2)})!=1:
            raise AssertionError('expansion changed a probe-only boundary response')
    # A fixed collar at each named vertex preserves its chosen color through every layer.
    size,edges = hypergraph(3,1,[(0,1,2)])
    probes = []
    for u in range(3):
        edges.extend(((u,size),(u,size+1),(size,size+1)))
        probes.append((u,size))
        size += 2
    for d in (0,1,2):
        row = marked_workload(size,edges,probes,d,882160+d)
        expected = ''.join('1' if len(set(w))>1 else '0' for w in product(COLORS,repeat=3))
        if row['pinned_response']!=expected:
            raise AssertionError('deep probe lost the nonmonochromatic boundary')
        rows[f'odd-cycle-depth-{d}'] = row
    k4 = list(combinations(range(4),2))
    rows['clique-unsat'] = marked_workload(4,k4,[(0,1),(2,3)],1,882100)
    return rows


def tap_cycle(edges, start, ports):
    """Forbid a monochromatic tuple using one private odd cycle."""
    contacts = tuple(ports) if len(ports)%2 else (*ports,ports[0])
    for i,port in enumerate(contacts):
        edges.extend(((start+i,start+(i+1)%len(contacts)),(port,start+i)))
    return start+len(contacts)


def hypergraph(width, group_size, selected):
    size = width*group_size
    edges = []
    for row in selected:
        size = tap_cycle(edges,size,row)
    return size,edges


def hypergraph_audit():
    rows = []
    rng = Random(880701)
    for arity in (2,3,4,5,6):
        group_size = 2
        width = arity*group_size
        scopes = list(product(*(range(i*group_size,(i+1)*group_size) for i in range(arity))))
        full = (1<<len(scopes))-1
        variants = (list(range(full+1)) if arity<=3 else
                    sorted({0,full,*(full^(1<<i) for i in range(len(scopes))),rng.getrandbits(len(scopes))}))
        queries = []
        for scope in scopes:
            colors = [1]*group_size+[2]*(width-group_size)
            for v in scope:
                colors[v] = 0
            queries.append(tuple(colors))
        peak = prep_work = max_words = all_queries = independent = smaller = targeted = 0
        signatures = set()
        for bits in variants:
            selected = [s for i,s in enumerate(scopes) if bits & (1<<i)]
            size,edges = hypergraph(arity,group_size,selected)
            prep = indexed.Meter(limits=LIMIT)
            ext = boundary.ColorExterior(size,edges,range(width),prep)
            factors = ext.compile_factors(prep)
            if len(factors.factors)!=len(selected) or any(t is not None or not nm for _,nm,t in factors.factors):
                raise AssertionError('component recognition lost the odd-cycle scopes')
            actual = 0
            for i,w in enumerate(queries):
                if not factors.point(w,prep):
                    actual |= 1<<i
            if actual!=bits:
                raise AssertionError('point pins failed to read one of the scope bits')
            signatures.add(actual)
            all_queries += len(queries)
            peak = max(peak,prep.peak)
            prep_work = max(prep_work,prep.work)
            max_words = max(max_words,factors.words)
            if bits in (0,full,variants[len(variants)//2]):
                ref = GraphOracle(size,edges)
                for w in queries:
                    if ref.extends(w)!=factors.point(w,prep):
                        raise AssertionError('odd cycle predicate differs from checked graph')
                    independent += 1
                for i,scope in enumerate(scopes):
                    if ref.pinned([(v,0) for v in scope]) == bool(bits & (1<<i)):
                        raise AssertionError('first detectable interaction was not at the claimed arity')
                    targeted += 1
                if bits==full:
                    if arity<=4:
                        smaller_pins = (tuple(zip(vertices,w))
                                        for vertices in combinations(range(width),arity-1)
                                        for w in product(COLORS,repeat=arity-1))
                    else:
                        smaller_pins = [tuple(zip(rng.sample(range(width),arity-1),
                                                  rng.choices(COLORS,k=arity-1))) for _ in range(32)]
                    for pins in smaller_pins:
                        if not ref.pinned(pins):
                            raise AssertionError('a smaller partial assignment was obstructed')
                        smaller += 1
        rows.append(dict(arity=arity,exposed=width,independent_scope_bits=len(scopes),
                         profiles_checked=len(signatures),predicted_profiles=str(1<<len(scopes)),
                         bit_probes=all_queries,independent_graph_checks=independent,lower_arity_sat_checks=smaller,
                         targeted_arity_checks=targeted,
                         largest_profile_words=max_words,largest_combined_work=prep_work,peak_words=peak))
    return rows


def equal_size_audit():
    rows = []
    rng = Random(880998)
    for arity in (2,3,4,5,6):
        width = 2*arity
        scopes = list(product(*(range(2*j,2*j+2) for j in range(arity))))
        length = max(5,arity if arity%2 else arity+1)
        full = (1<<len(scopes))-1
        variants = (range(full+1) if arity<=3 else
                    sorted({0,full,*(full^(1<<i) for i in range(len(scopes))),rng.getrandbits(len(scopes))}))
        size = width+length*len(scopes)
        common = [1,1]+[2]*(width-2)
        common += ([2]+[j%2 for j in range(length-1)])*len(scopes)
        expected_degrees = expected_edges = None
        checks = peak = 0
        for bits in variants:
            edges = []
            for i,scope in enumerate(scopes):
                start = width+i*length
                taps = scope+(scope[-1],)*(length-arity)
                edges.extend((v,start+j) for j,v in enumerate(taps))
                edges.extend((start+j,start+j+1) for j in range(length-1))
                # Same taps and edge count. Move the closing edge's far endpoint
                # by one vertex to turn an odd cycle into an even cycle plus a leaf.
                end = length-1 if bits & (1<<i) else length-2
                edges.append((start,start+end))
            prep = indexed.Meter(limits=LIMIT)
            ext = boundary.ColorExterior(size,edges,range(width),prep)
            degrees = tuple(len(peers) for peers in ext.neighbors[:width])
            if expected_edges is None:
                expected_degrees,expected_edges = degrees,len(edges)
            if degrees!=expected_degrees or len(edges)!=expected_edges or any(common[u]==common[v] for u,v in edges):
                raise AssertionError('equal-size control lost its shared witness or boundary degrees')
            factors = ext.compile_factors(prep)
            if (len(factors.factors)!=bits.bit_count() or prep.counts['solve_pinned_exterior'] or
                    any(table is not None or not nm for _,nm,table in factors.factors)):
                raise AssertionError('odd and even sites did not compile by the shared rule')
            peak = max(peak,prep.work)
            ref = GraphOracle(size,edges) if bits in (0,full) else None
            for i,scope in enumerate(scopes):
                w = [1,1]+[2]*(width-2)
                for v in scope:
                    w[v] = 0
                expected = not bool(bits & (1<<i))
                if factors.point(w,prep)!=expected or (ref is not None and ref.extends(w)!=expected):
                    raise AssertionError('moving the closing edge changed an unrelated selection bit')
                checks += 1
        rows.append(dict(arity=arity,exposed=width,vertices=size,edges=expected_edges,boundary_degrees=expected_degrees,
                         selections_checked=len(variants),bit_probes=checks,common_full_model=True,
                         residual_calls=0,worst_recognition_and_compile=peak))
    return rows


def anchored_path_audit():
    rows = []
    rng = Random(880705)
    for width in (1,2,3,4):
        words = list(product(COLORS,repeat=width))
        forbidden = set(rng.sample(words,len(words)//2))
        size,edges = rejecting_graph(width, sorted(forbidden))
        # Deleting BOTH the data terminals and the three exposed reference
        # vertices leaves disjoint paths. Check the actual interior topology.
        exposed = width+3
        interior = boundary.ColorExterior(size-exposed,
            ((u-exposed,v-exposed) for u,v in edges if u>=exposed and v>=exposed),
            (),indexed.Meter(limits=LIMIT))
        if (max(map(len,interior.neighbors),default=0)>2 or
                interior.compile_forest(indexed.Meter(limits=LIMIT),prune=False) is None):
            raise AssertionError('expected a linear forest after removing the boundary')
        ref = GraphOracle(size,edges)
        checks = 0
        for perm in boundary.RELABELINGS:
            for w in words:
                if ref.extends(tuple(perm[c] for c in w)+perm)!=(w not in forbidden):
                    raise AssertionError('anchored linear forest changed its word response')
                checks += 1
        if ref.extends((0,)*exposed):
            raise AssertionError('reference vertices must have distinct colors')
        rows.append(dict(exposed=exposed,data_width=width,independent_bits=len(words),vertices=size,
                         forbidden=len(forbidden),checked_pins=checks+1))
    return rows


def signed_cycle_source():
    n,edges = hypergraph(3,1,[(0,1,2)])
    words = list(product(COLORS,repeat=3))
    words += [tuple(0 if mask & (1<<j) else None for j in range(3)) for mask in range(8)]
    return signed_pin_source(n,edges,3,[(w,None in w or len(set(w))>1) for w in words],882600)


def signed_pin_source(n,edges,width,answers,seed):
    edges = list(edges)
    ports = []
    for v in range(width):
        ports.append((v,n))
        edges.extend(((v,n),(v,n+1),(n,n+1)))
        n += 2
    graph = {(min(u,v),c,max(u,v),c) for u,v in edges for c in COLORS}
    rel,frames = prior.generator.prior.rename(n,graph,seed)
    raw,matrix = prior.source.base.colors.from_conflicts(n,3,sorted(rel),seed+1)
    raw = tuple(map(tuple,raw))
    def clause(u,a,v,b):
        return (-matrix[2*u][1+3*u+frames[u][a]],-matrix[2*v][1+3*v+frames[v][b]])

    names = [clause(u,0,v,0) for u,v in ports]
    requests = []
    for w,expected in answers:
        edits = [(clause(u,a,v,b),True) for (u,v),c in zip(ports,w) if c is not None
                 for a,b in product(COLORS,repeat=2) if a!=c and a!=b]
        requests.append((edits,expected))
    return n,raw,names,requests


def signed_cycle_workload(fixture, schemes=('batched','residual','orbit','forest','factors','structure')):
    n,raw,names,requests = fixture
    prep = indexed.Meter(limits=LIMIT)
    stream = prior.source.raw_index.RawBlockStream(raw,prep)
    initial,_ = stream.answer(prep,witness=True)
    if initial['verdict']!='sat':
        raise AssertionError('expected a checked source model')

    routes = {}
    for scheme in schemes:
        setup = stream.index.request_meter(LIMIT)
        profile = (None if scheme=='batched' else
                   prior.batch.RawMarkedQueries(stream,names,setup,core_scheme=scheme))
        core = None if profile is None else profile.profile.core_table
        table = getattr(core,'table',core)
        work = checked_work = 0
        positives = 0
        peak = 0
        for i,(edits,expected) in enumerate(requests):
            for checking in ((False,True) if i>=27 or i==5 else (False,)):
                if profile is None:
                    meter = stream.index.request_meter(LIMIT)
                    with stream.trial_many(edits,0,meter):
                        info,w = stream.answer(meter,witness=checking)
                    ok = info['verdict']=='sat'
                else:
                    meter = profile.request_meter(LIMIT)
                    ok,w = profile.answer(edits,meter,witness=checking)
                if ok!=expected or (w is not None)!=(expected and checking):
                    raise AssertionError('wrong signed boundary response')
                if w is not None:
                    positives += 1
                    truth = {lit if w[h]==j else -lit for h,row in enumerate(stream.matrix)
                             for j,lit in enumerate(row)}
                    if (any(not any(lit in truth for lit in row) for row in raw) or
                            any(not any(lit in truth for lit in row) for row,_ in edits)):
                        raise AssertionError('returned witness violates a signed clause')
                if checking:
                    checked_work += meter.work
                else:
                    work += meter.work
                peak = max(peak,meter.peak)
        routes[scheme] = dict(selected=type(table).__name__,extra_setup=setup.work,compile_peak=setup.peak,
                              query_work=work,total_through_queries=prep.work+setup.work+work,
                              checked_work=checked_work,verified_raw_models=positives,query_peak=peak,
                              recognized_tapped_cycles=setup.counts['recognized_tapped_cycles'],
                              preparation_residual_calls=setup.counts['solve_pinned_exterior'])
        if scheme=='generators':
            routes[scheme]['generators'] = [type(local).__name__ for _,_,local in getattr(table,'factors',())
                                            if local is not None]
    return dict(vertices=n,source_clauses=len(raw),acquisition_and_checked_base=prep.work,
                acquisition_peak=prep.peak,queries=len(requests),sat=sum(ok for _,ok in requests),
                checked_requests=sum(i>=27 or i==5 for i in range(len(requests))),routes=routes)


def measure():
    return dict(path_checks=path_audit(),graph_checks=graph_audit(),tree_signatures=forest_audit(),
                bounded_attachment=hypergraph_audit(),equal_size_controls=equal_size_audit(),
                linear_forest_controls=anchored_path_audit(),
                signed_odd_cycle=signed_cycle_workload(signed_cycle_source()),
                point_queries=cost_panel(),marked_queries=marked_panel(),
                raw={scheme:prior.raw_workload('K4',879002,core_scheme=scheme)
                     for scheme in ('residual','orbit','forest','factors','structure')},
                limits=dict(work=LIMIT.work,storage=LIMIT.storage))


def timings():
    from platform import machine, python_version, system
    from statistics import median
    from time import perf_counter_ns

    size,edges = matching_tree(3,(2,1,0))
    edges += [(0,size)]+[(v,v+1) for v in range(size,size+14)]
    paired = (size+15,edges,list(range(6)))
    size,edges = hypergraph(3,2,[(0,2,4),(1,3,5),(1,2,5),(0,3,4)])
    cases = [('paired tree',paired),('four odd cycles',(size,edges,list(range(6)))),
             ('four-clique',(4,list(combinations(range(4),2)),list(range(3))))]
    rng = Random(880762)
    rows = []
    for label,case in cases:
        elapsed = {key:[] for key in ('direct','lazy-guarded','orbit','structure')}
        expected = None
        for _ in range(5):
            methods = list(elapsed)
            rng.shuffle(methods)
            for key in methods:
                start = perf_counter_ns()
                result = profile_costs(*case,883685,methods_to_run=(key,))
                elapsed[key].append(round((perf_counter_ns()-start)/1_000_000,3))
                if expected is not None and expected!=result['decisions']:
                    raise AssertionError('timed query answers differ')
                expected = result['decisions']
        rows.append(dict(source=label,queries=len(expected),sat=expected.count('1'),samples_ms=elapsed,
                         median_ms={key:median(times) for key,times in elapsed.items()}))
    raw_fixture = signed_cycle_source()
    times = {key:[] for key in ('batched','residual','structure')}
    for _ in range(5):
        methods = list(times)
        rng.shuffle(methods)
        for key in methods:
            start = perf_counter_ns()
            checked = signed_cycle_workload(raw_fixture,(key,))
            times[key].append(round((perf_counter_ns()-start)/1_000_000,3))
    raw = dict(source_clauses=checked['source_clauses'],decision_requests=checked['queries'],
               checked_requests=checked['checked_requests'],samples_ms=times,
               median_ms={key:median(samples) for key,samples in times.items()})
    return dict(python=python_version(),machine=machine(),system=system(),repeats=5,rows=rows,raw=raw)


if __name__=='__main__':
    from argparse import ArgumentParser

    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--timings',action='store_true',help='record matched wall times')
    args = parser.parse_args()
    dest = args.destination
    dest.parent.mkdir(parents=True,exist_ok=True)
    prior.generator.prior.io.write(dest,timings() if args.timings else measure())
