"""Count the private row pairs that must forgo sharing across linked columns."""
from collections import Counter
from itertools import combinations, product
from math import prod

from experiments import cnf_linked_columns as prior

packed, matching = prior.packed, prior.matching
workspace = prior.workspace
FORMAT = 'cnf-private-pair-deficit-v1'


def private_choices(lower,links,blocks,meter):
    """Each group's values are its private sharing columns and a final unshared value."""
    domains,addresses,groups = {},{},[]
    for i,(active,columns) in enumerate(blocks):
        meter.visit('screen_deficit_pair',5+len(columns))
        if active.bit_count()!=2:
            return None
        a,b = prior.prior.prior.dense.base.indices(active)
        for d,j in enumerate(columns):
            if not lower[j][b] & (1<<a):
                return None
            meter.visit('index_deficit_value',8)
            meter.reserve(12)
            addresses[j,a] = addresses[j,b] = (i,d)
        domains[i] = range(len(columns)+1)
        groups.append((columns,(a,b)))
    graph = {i:set() for i in domains}
    forbidden = {}
    meter.reserve(12*len(domains))
    for a,b in links:
        meter.visit('project_deficit_exclusion',12)
        x,y = addresses.get(a),addresses.get(b)
        if x is None or y is None or x[0]==y[0]:
            continue
        (i,d),(j,e) = sorted((x,y))
        if (i,j) not in forbidden:
            meter.reserve(12)
            forbidden[i,j] = set()
            graph[i].add(j)
            graph[j].add(i)
        if (d,e) not in forbidden[i,j]:
            meter.reserve(4)
            forbidden[i,j].add((d,e))
    return domains,groups,graph,forbidden


def transition(sizes,rules,incoming,meter):
    """Minimum count and a minimizing digit for every assignment on the separator."""
    costs,choices = [],[]
    for suffix in product(*(range(n) for n in sizes[1:])):
        best,chosen = None,None
        for d in range(sizes[0]):
            values = (d,*suffix)
            meter.visit('evaluate_deficit_digit',4+len(values))
            meter.visit('compare_deficit_masks',sum(3+(sizes[p]+63)//64 for p,_ in rules[d]))
            if any(mask & (1<<values[p]) for p,mask in rules[d]):
                continue
            cost = int(d==sizes[0]-1)
            for coords,table in incoming:
                idx = 0
                meter.visit('combine_deficit_child',3+3*len(coords))
                for p in coords:
                    idx = idx*sizes[p]+values[p]
                cost += table[idx]
            if best is None or cost<best:
                best,chosen = cost,d
            if best==0:
                break
        # The unshared value has no exclusions and is always available.
        meter.reserve(2)
        costs.append(best)
        choices.append(chosen)
    meter.reserve(2*len(costs))
    result = tuple(costs),tuple(choices)
    meter.release(2*len(costs))
    return result


def streamed_plan(domains,graph,meter):
    """Try a wider elimination when the separator tables themselves still fit."""
    n = len(graph)
    # The archived order checker fills a copy of the graph and verifies each
    # child's separator. Bound its complete-graph cost before invoking it.
    work = (12+n.bit_length())*n*n+8*n**3
    words = 16*n+8*n*n
    if work>meter.limits.work-meter.work or words>meter.limits.storage-meter.live:
        return None
    meter.visit('plan_streamed_deficit',work)
    meter.reserve(words)
    order = sorted(graph,key=lambda v:(len(graph[v]),v))
    seps,children = prior.separators.choice.plan(graph,order,Counter())
    states = sum(prod(len(domains[u]) for u in sep) for sep in seps)
    if 2*states>meter.limits.storage-meter.live or 4*states>meter.limits.work-meter.work:
        return None
    return order,{v:i for i,v in enumerate(order)},seps,children


def exclusive_resources(domains,forbidden,meter):
    """Find conflict cliques on actual values, allowing one compatible pair per clique."""
    neighbors = {(i,d):set() for i,values in domains.items() for d in range(len(values)-1)}
    meter.reserve(12*len(neighbors))
    meter.visit('index_exclusive_values',6*len(neighbors))
    for (i,j),pairs in forbidden.items():
        meter.reserve(4*len(pairs))
        meter.visit('connect_exclusive_values',8*len(pairs))
        for d,e in pairs:
            neighbors[i,d].add((j,e))
            neighbors[j,e].add((i,d))
    colors,exceptions = {},[]
    number = 0
    for cell in neighbors:
        if cell in colors:
            continue
        pending,group = [cell],[]
        colors[cell] = number
        degree = 0
        while pending:
            x = pending.pop()
            group.append(x)
            degree += len(neighbors[x])
            meter.visit('trace_exclusive_resource',6+3*len(neighbors[x]))
            for y in neighbors[x]:
                if y not in colors:
                    colors[y] = number
                    pending.append(y)
        size = len(group)
        missing = (size*(size-1)-degree)//2
        if missing>1 or len({i for i,_ in group})!=size:
            return None
        if missing:
            for a,b in combinations(group,2):
                meter.visit('locate_resource_exception',4)
                if b not in neighbors[a]:
                    exceptions.append((number,a,b))
                    break
        number += 1
    meter.visit('exclusive_resources',number)
    return colors,number,exceptions


def owner_groups(graph,meter):
    seen,groups = set(),[]
    meter.reserve(6*len(graph))
    for i in graph:
        if i in seen:
            continue
        pending,group = [i],[]
        seen.add(i)
        while pending:
            v = pending.pop()
            group.append(v)
            meter.visit('trace_owner_component',5+3*len(graph[v]))
            for u in graph[v]:
                if u not in seen:
                    pending.append(u)
                    seen.add(u)
        groups.append(sorted(group))
    return groups


def resource_placement(domains,resources,meter,blocked=frozenset()):
    colors,count,exceptions = resources
    n = len(domains)
    position = {i:k for k,i in enumerate(domains)}
    if blocked:
        meter.visit('filter_resource_exceptions',4*len(exceptions))
        exceptions = [(c,a,b) for c,a,b in exceptions if a not in blocked and b not in blocked]
    if len(exceptions)>(meter.limits.work-meter.work).bit_length():
        return None
    meter.reserve(14*n+8*len(exceptions))
    best,digits = n+1,None
    for flags in product((True,False),repeat=len(exceptions)):
        meter.visit('condition_resource_exceptions',2+6*len(flags))
        forced,occupied = {},set()
        for enabled,(color,a,b) in zip(flags,exceptions):
            if enabled:
                if a[0] in forced or b[0] in forced:
                    break
                forced[a[0]],forced[b[0]] = a[1],b[1]
                occupied.add(color)
        else:
            # Every other resource takes at most one owner. Augmenting paths
            # maximize the remaining sharing assignments under these fixed doubles.
            with workspace(meter):
                meter.reserve(18*(n+count)+4*len(colors))
                meter.visit('bind_resource_matching',6*(n+count)+8*len(colors))
                adjacency = [[] for _ in range(n+count)]
                for (i,d),color in colors.items():
                    if i not in forced and color not in occupied and (i,d) not in blocked:
                        adjacency[position[i]].append(n+color)
                        adjacency[n+color].append(position[i])
                mate = [-1]*(n+count)
                for i in range(n):
                    if adjacency[i]:
                        matching.augment(adjacency,mate,i,meter)
                chosen = dict(forced)
                chosen.update((i,d) for (i,d),color in colors.items() if mate[position[i]]==n+color)
                cost = n-len(chosen)
                if cost<best:
                    best = cost
                    digits = {i:chosen.get(i,len(values)-1) for i,values in domains.items()}
            if best==max(0,n-count-len(exceptions)):
                break
    return best,digits


def match_deficit(domains,graph,forbidden,meter):
    resources = exclusive_resources(domains,forbidden,meter)
    if resources is None:
        return None
    result = resource_placement(domains,resources,meter)
    if result is None:
        return None
    _,digits = result
    roots = [sum(digits[v]==len(domains[v])-1 for v in group) for group in owner_groups(graph,meter)]
    return roots,digits


def condition_owner(domains,graph,forbidden,meter):
    """Reuse one residual resource graph for all values, including omission, of the pivot."""
    for v in domains:
        with workspace(meter):
            meter.reserve(8*(len(domains)+len(forbidden)))
            meter.visit('screen_deficit_pivot',5*(len(domains)+len(forbidden)))
            remaining = {u:values for u,values in domains.items() if u!=v}
            residual = {edge:pairs for edge,pairs in forbidden.items() if v not in edge}
            layout = exclusive_resources(remaining,residual,meter)
            if layout is None:
                continue
            blocked = [set() for _ in domains[v]]
            for u in graph[v]:
                edge = min(v,u),max(v,u)
                pairs = forbidden[edge]
                meter.reserve(4*len(pairs))
                meter.visit('project_pivot_conflicts',7*len(pairs))
                for x,y in pairs:
                    d,e = (x,y) if v<u else (y,x)
                    blocked[d].add((u,e))
            best,digits = len(domains)+1,None
            for d in domains[v]:
                meter.visit('deficit_pivot_value')
                with workspace(meter):
                    result = resource_placement(remaining,layout,meter,blocked[d])
                if result is None:
                    return None
                cost,other = result
                cost += d==len(domains[v])-1
                if cost<best:
                    best,digits = cost,dict(other)
                    digits[v] = d
            meter.visit('conditioned_deficit_owner')
            return [best],digits
    return None


def minimum_deficit(domains,graph,forbidden,meter,*,reuse=True,resources=True,stats=None):
    """Charge each unshared decision once and sum the optima of disconnected roots."""
    plan = prior.separators.schedule(graph,domains,meter)
    if plan is None:
        components = owner_groups(graph,meter)
        if len(components)>1:
            # One misaligned conflict should only force tables on its own component.
            roots,digits = [],{}
            for component in components:
                meter.visit('restrict_deficit_component',7*len(component)+5*sum(len(graph[v]) for v in component))
                local_stats = {}
                with workspace(meter):
                    meter.reserve(12*len(component)+8*sum(len(graph[v]) for v in component))
                    local_domains = {v:domains[v] for v in component}
                    local_graph = {v:graph[v] for v in component}
                    local_bad = {(v,u):forbidden[v,u] for v in component for u in graph[v] if v<u}
                    answer = minimum_deficit(local_domains,local_graph,local_bad,meter,reuse=reuse,
                                             resources=resources,stats=local_stats if stats is not None else None)
                if answer is None:
                    return None
                meter.reserve(6*len(component))
                roots.extend(answer[0])
                digits.update(answer[1])
                if stats is not None:
                    if 'resources' in local_stats:
                        stats['resources'] = stats.get('resources',0)+local_stats['resources']
                    if 'max_separator_states' in local_stats:
                        stats['max_separator_states'] = max(stats.get('max_separator_states',0),local_stats['max_separator_states'])
                        stats['streamed'] = stats.get('streamed',False) or local_stats['streamed']
            return roots,digits
        if resources:
            before = meter.counts['exclusive_resources']
            with workspace(meter):
                solution = match_deficit(domains,graph,forbidden,meter)
                if solution is None:
                    solution = condition_owner(domains,graph,forbidden,meter)
            if solution is not None:
                meter.reserve(6*len(domains))
                if stats is not None:
                    stats.update(resources=meter.counts['exclusive_resources']-before)
                return solution
        plan = streamed_plan(domains,graph,meter)
        if plan is None:
            return None
    order,_,seps,children = plan
    if stats is not None:
        stats.update(max_separator_states=max(prod(len(domains[u]) for u in sep) for sep in seps),
                     streamed=bool(meter.counts['plan_streamed_deficit']))
    tables,cache,roots = [],{},[]
    for i,v in enumerate(order):
        bag = [v,*seps[i]]
        position = {u:p for p,u in enumerate(bag)}
        sizes = tuple(len(domains[u]) for u in bag)
        meter.reserve(8+6*len(bag)+4*sizes[0])
        meter.visit('bind_deficit_bag',6*len(bag)+len(graph[v]))
        masks = [{} for _ in domains[v]]
        for u in seps[i]:
            if u not in graph[v]:
                continue
            edge = min(v,u),max(v,u)
            for x,y in forbidden[edge]:
                d,e = (x,y) if v<u else (y,x)
                p = position[u]
                meter.visit('bind_deficit_mask',8+(e+64)//64)
                if p not in masks[d]:
                    meter.reserve(4+(sizes[p]+63)//64)
                masks[d][p] = masks[d].get(p,0)|(1<<e)
        rules = tuple(tuple(sorted(row.items())) for row in masks)
        incoming = [(tuple(position[u] for u in seps[c]),tables[c][0]) for c in children[i]]
        layout_words = len(bag)+sum(2+3*len(row) for row in rules)+sum(3+len(coords) for coords,_ in incoming)
        meter.reserve(layout_words)
        meter.visit('prepare_deficit_transition',layout_words*(3+len(bag).bit_length()))
        table = None
        if reuse:
            # Child costs are retained by reference. Looking up the complete
            # key can still read every cost and compare incoming scopes.
            compare_words = layout_words+sum(len(costs) for _,costs in incoming)
            meter.reserve(4+len(incoming))
            meter.visit('compare_deficit_transition',compare_words*(3+len(incoming).bit_length()))
            key = sizes,rules,tuple(sorted(incoming))
            table = cache.get(key)
        if table is None:
            meter.visit('build_deficit_table')
            table = transition(sizes,rules,incoming,meter)
            if reuse:
                cache[key] = table
        else:
            meter.visit('reuse_deficit_table')
        tables.append(table)
        if not seps[i]:
            roots.append(table[0][0])
    digits = {}
    for i in reversed(range(len(order))):
        idx = 0
        meter.visit('recover_deficit_digit',4+3*len(seps[i]))
        for u in seps[i]:
            idx = idx*len(domains[u])+digits[u]
        digits[order[i]] = tables[i][1][idx]
    return roots,digits


def classify(source,proof,meter,*,reuse=True,resources=True,stats=None):
    if type(proof) is not dict or set(proof)!={'format','matrix'} or proof['format']!=FORMAT:
        raise ValueError('Invalid pair-deficit certificate')
    matrix = proof['matrix']
    lower,links = prior.relations(source,matrix,meter)
    h,w = len(matrix),len(matrix[0])
    blocks = prior.prior.components(lower,meter)
    slack = w+len(blocks)-h
    if slack>0:
        with workspace(meter):
            bound = private_choices(lower,links,blocks,meter)
            if bound is not None:
                domains,groups,graph,forbidden = bound
                result = minimum_deficit(domains,graph,forbidden,meter,reuse=reuse,resources=resources,stats=stats)
                if result is not None:
                    roots,digits = result
                    meter.visit('sum_pair_deficits',2*len(roots))
                    if stats is not None:
                        stats.update(slack=slack,root_costs=roots,pivots=meter.counts['conditioned_deficit_owner'],
                                     pivot_values=meter.counts['deficit_pivot_value'])
                    if sum(roots)>slack:
                        return 'unsat',None
                    selected = [(cols[digits[i]],rows) for i,(cols,rows) in enumerate(groups) if digits[i]<len(cols)]
                    placement = prior.lift_groups(h,w,selected,links,meter)
                    if placement is not None:
                        return placement
                    meter.visit('deficit_lift_fallback')
    # An unattained lower bound gives no model. Reuse the complete conditional search.
    if links:
        return prior.linked_packing(lower,links,meter)
    gain,selected = prior.prior.packing(lower,meter)
    if w+gain<h:
        return 'unsat',None
    return 'sat',prior.completion(h,w,selected,(),meter)


def evidence_words(proof):
    if isinstance(proof,dict) and proof.get('format')==FORMAT:
        return 6+sum(3+len(row) for row in proof['matrix'])
    return prior.evidence_words(proof)


def check(source,proof,meter,depth=matching.DEPTH):
    if isinstance(proof,dict) and proof.get('format')==FORMAT:
        with workspace(meter):
            return classify(source,proof,meter)[0]
    return prior.check(source,proof,meter,depth)


def decide(source,meter,depth=matching.DEPTH,*,trace=None):
    # Keep both coordinate proposals from the preceding portfolio. Recognition
    # only selects a checker. Every decision is bound to the signed source.
    width = prior.prior.candidate_width(len(source),meter)
    use_forest = width is not None
    if width is None:
        width = prior.observed_width(source,meter)
    if width is not None:
        start = meter.live
        try:
            with workspace(meter):
                proof = prior.prior.coordinates(source,width,meter) if use_forest else None
            if proof is None:
                with workspace(meter):
                    proof = prior.anchor_coordinates(source,width,meter)
            if proof is not None:
                h = len(proof['matrix'])
                # Target rectangles with room for another three-column private pair
                # and more exclusions than the complete within-column skeleton.
                use_costs = width>=3*(h-width+1) and len(source)>h+width*h*(h-1)//2
                mode = 'pair-deficits' if use_costs else 'linked-columns'
                proof['format'] = FORMAT if use_costs else prior.FORMAT
                words = evidence_words(proof)
                meter.reserve(words)
                meter.visit('retain_deficit_matrix' if use_costs else 'retain_linked_matrix',words)
                if trace is not None:
                    trace.update(mode=mode,discovery_work=meter.work)
                try:
                    verdict = check(source,proof,meter,depth)
                except ValueError:
                    meter.release(words)
                    if trace is not None:
                        trace.clear()
                else:
                    return mode,matching.cells.Answer(verdict,proof)
        except packed.LimitReached as stop:
            if stop.resource!='storage':
                raise
            meter.release(meter.live-start)
            if trace is not None:
                trace.clear()
    return prior.prior.prior.decide(source,meter,depth,trace=trace)
