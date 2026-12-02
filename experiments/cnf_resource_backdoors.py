"""Condition a small set of owners to recover exact resource matchings in a signed CNF."""
from itertools import chain, product

from experiments import cnf_sampled_permissions as parent
from experiments import cnf_palette_profiles as palettes

deficits = parent.prior
linked = deficits.prior
packed, matching, workspace = parent.packed, parent.matching, parent.workspace
FORMAT = 'cnf-resource-backdoor-v1'


def aligned_conflicts(domains,graph,forbidden,meter):
    """Align values by a bijection of signed conflicts to an anchor and count disagreements."""
    width = len(next(iter(domains.values())))-1
    meter.visit('screen_equal_palettes',3*len(domains))
    if width<2 or any(len(values)!=width+1 for values in domains.values()):
        return None
    best = None
    best_labels = None
    n = len(domains)
    meter.reserve(6*n*width+6*len(forbidden)+6*n)
    for anchor in domains:
        if len(graph[anchor])!=n-1:
            continue
        labels = {anchor:list(range(width))}
        for u in graph[anchor]:
            edge = min(u,anchor),max(u,anchor)
            pairs = forbidden[edge]
            meter.visit('align_anchor_values',5+6*len(pairs))
            if len(pairs)!=width:
                break
            row = [-1]*width
            for x,y in pairs:
                d,color = (x,y) if u<anchor else (y,x)
                row[d] = color
            if -1 in row or len(set(row))!=width:
                break
            labels[u] = row
        if len(labels)!=n:
            continue
        bad = []
        for (i,j),pairs in forbidden.items():
            meter.visit('test_resource_alignment',4+4*len(pairs))
            if any(labels[i][x]!=labels[j][y] for x,y in pairs):
                bad.append((i,j))
        if best is None or len(bad)<len(best):
            best,best_labels = bad,labels
            if not best:
                break
    return (best,best_labels) if best is not None else None


def pivot_covers(edges,depth,meter):
    """A cover must contain an endpoint of the first uncovered edge."""
    if not edges:
        yield ()
    elif depth:
        for pivot in edges[0]:
            meter.visit('cover_discordant_edges',3+3*len(edges))
            remaining = [edge for edge in edges if pivot not in edge]
            for rest in pivot_covers(remaining,depth-1,meter):
                yield (pivot,*rest)


def conditioned_matching(domains,forbidden,pivots,residual,conflicts,layout,meter,reuse):
    """Reuse the residual resource graph for all compatible assignments of the cover."""
    k = len(pivots)
    meter.reserve(12*(k+len(domains))+8*sum(len(domains[v]) for v in pivots))
    bans = {v:[set() for _ in domains[v]] for v in pivots}
    for (i,j),pairs in forbidden.items():
        meter.visit('index_cover_conflicts',3)
        if (i in bans)==(j in bans):
            continue
        v,u = (i,j) if i in bans else (j,i)
        meter.visit('project_cover_conflicts',7*len(pairs))
        meter.reserve(4*len(pairs))
        for x,y in pairs:
            d,e = (x,y) if v==i else (y,x)
            bans[v][d].add((u,e))
    meter.visit('index_internal_cover_edges',4*k*k)
    internal = [(a,b,forbidden[i,j]) for a,i in enumerate(pivots)
                for b,j in enumerate(pivots) if i<j and (i,j) in forbidden]
    best,witness = len(domains)+1,None
    lower_bound = max(0,len(residual)-layout[1]-len(layout[2]))
    first = True
    for values in product(*(domains[v] for v in pivots)):
        meter.visit('check_cover_assignment',3+4*k+4*len(internal))
        if any((values[a],values[b]) in prohibited for a,b,prohibited in internal):
            continue
        cost = sum(d==len(domains[v])-1 for v,d in zip(pivots,values))
        if cost+lower_bound>=best:
            continue
        with workspace(meter):
            size = sum(len(bans[v][d]) for v,d in zip(pivots,values))
            meter.reserve(5*size+4)
            meter.visit('combine_cover_filters',3+3*size)
            blocked = set().union(*(bans[v][d] for v,d in zip(pivots,values)))
            meter.visit('solve_with_shared_layout')
            branch_layout = layout
            if not reuse and not first:
                branch_layout = deficits.exclusive_resources(residual,conflicts,meter)
                meter.visit('rebuild_cover_layout')
            first = False
            result = deficits.resource_placement(residual,branch_layout,meter,blocked)
        if result is None:
            return None
        other_cost,other = result
        if cost+other_cost<best:
            best = cost+other_cost
            witness = dict(other)
            witness.update(zip(pivots,values))
    return best,witness


def covered_component(domains,graph,forbidden,meter,max_pivots=3,reuse=True,profiles=True):
    """Recognize a small vertex cover of off-color conflicts, then check the residual."""
    if len(domains)<7:
        return None
    alignment = aligned_conflicts(domains,graph,forbidden,meter)
    if alignment is None:
        return None
    edges,labels = alignment
    meter.reserve((max_pivots+1)*(4+len(edges)))
    covers = (pivot_covers(edges,depth,meter) for depth in range(max_pivots+1))
    for pivots in chain.from_iterable(covers):
        with workspace(meter):
            meter.reserve(8*(len(domains)+len(forbidden)))
            meter.visit('restrict_cover_layout',5*(len(domains)+len(forbidden)))
            residual = {i:vals for i,vals in domains.items() if i not in pivots}
            conflicts = {pair:bad for pair,bad in forbidden.items() if all(v in residual for v in pair)}
            layout = deficits.exclusive_resources(residual,conflicts,meter)
            if layout is None:
                continue
            result = conditioned_matching(domains,forbidden,pivots,residual,conflicts,layout,meter,reuse)
            if result is not None:
                meter.visit('retained_cover_layout')
                meter.visit('fixed_cover_owners',len(pivots))
                return result
    if profiles:
        return palettes.palette_optimum(labels,graph,forbidden,meter,reuse=reuse)
    return None


def component_costs(domains,graph,forbidden,meter,stats,max_pivots,reuse,profiles,*,fallback_costs=True):
    costs,choices = [],{}
    for vertices in deficits.owner_groups(graph,meter):
        with workspace(meter):
            size = len(vertices)+sum(len(graph[v]) for v in vertices)
            meter.reserve(10*size)
            meter.visit('bind_choice_component',8*size)
            local = {v:domains[v] for v in vertices}
            edges = {v:graph[v] for v in vertices}
            bad = {(v,u):forbidden[v,u] for v in vertices for u in graph[v] if v<u}
            if not fallback_costs and len(bad)!=len(vertices)*(len(vertices)-1)//2:
                return None
            before = meter.counts['fixed_cover_owners']
            layouts = meter.counts['retained_cover_layout']
            with workspace(meter):
                answer = covered_component(local,edges,bad,meter,max_pivots,reuse,profiles)
            if answer is None:
                if not fallback_costs:
                    return None
                fallback = deficits.minimum_deficit(local,edges,bad,meter)
                if fallback is None:
                    return None
                roots,digits = fallback
                cost = sum(roots)
            else:
                cost,digits = answer
                if stats is not None and meter.counts['retained_cover_layout']>layouts:
                    stats.setdefault('covers',[]).append(meter.counts['fixed_cover_owners']-before)
        choices.update(digits)
        costs.append(cost)
        meter.reserve(6*len(vertices)+1)
    return costs,choices


def classify(source,proof,meter,*,stats=None,max_pivots=3,reuse=True,profiles=True):
    if type(proof) is not dict or set(proof)!={'format','matrix'} or proof['format']!=FORMAT:
        raise ValueError('Invalid resource-cover certificate')
    matrix = proof['matrix']
    lower,links = linked.relations(source,matrix,meter)
    h,w = len(matrix),len(matrix[0])
    blocks = linked.prior.components(lower,meter)
    slack = w+len(blocks)-h
    count = len(blocks)
    tight_private = (slack==0 and count>=7 and len(links)>=count*(count-1)//2
                     and all(active.bit_count()==2 and len(cols)>=3 for active,cols in blocks))
    if slack>0 or tight_private:
        with workspace(meter):
            bound = deficits.private_choices(lower,links,blocks,meter)
            if bound is not None:
                domains,groups,graph,bad = bound
                result = component_costs(domains,graph,bad,meter,stats,max_pivots,reuse,profiles,fallback_costs=slack>0)
                if result is not None:
                    costs,digits = result
                    meter.visit('sum_component_costs',2*len(costs))
                    if stats is not None:
                        stats.update(costs=costs,slack=slack,layouts=meter.counts['retained_cover_layout'],
                                     matchings=meter.counts['solve_with_shared_layout'],
                                     palette_blocks=meter.counts['factored_palette_blocks'],
                                     built=meter.counts['build_palette_profile'],hits=meter.counts['reuse_palette_profile'],
                                     color_packings=meter.counts['checked_color_packing'],
                                     group_options=meter.counts['available_color_groups'],
                                     group_checks=meter.counts['test_color_group']//6)
                    if sum(costs)>slack:
                        return 'unsat',None
                    selected = [(cols[digits[i]],rows) for i,(cols,rows) in enumerate(groups) if digits[i]<len(cols)]
                    placement = linked.lift_groups(h,w,selected,links,meter)
                    if placement is not None:
                        return placement
    return linked.linked_packing(lower,links,meter)


def candidate_widths(size,meter):
    """Screen the raw clause count for a dense private-pair rectangle with extra links."""
    if size<4096:
        return set()
    # With width at least three quarters of height, h^3 < 4*size.
    widths = set()
    stop = 1<<((size.bit_length()+4)//3)
    for h in range(7,stop+1):
        meter.visit('screen_cover_dimensions',9)
        w,excess = divmod(size-h,h*(h-1)//2)
        if 21<=w<h and w>=3*(h-w+1) and 0<excess<=2*h:
            widths.add(w)
    return widths


def evidence_words(proof):
    if isinstance(proof,dict) and proof.get('format')==FORMAT:
        return 6+sum(3+len(row) for row in proof['matrix'])
    return parent.evidence_words(proof)


def check(source,proof,meter,depth=matching.DEPTH):
    if isinstance(proof,dict) and proof.get('format')==FORMAT:
        with workspace(meter):
            return classify(source,proof,meter)[0]
    return parent.check(source,proof,meter,depth)


def decide(source,meter,depth=matching.DEPTH,*,trace=None):
    widths = candidate_widths(len(source),meter)
    if widths:
        width = None
        for i in range(min(8192,(len(source)+1)//2)):
            for raw in (source[i],source[-1-i]):
                meter.visit('probe_cover_width',2)
                if type(raw) not in (tuple,list):
                    raise ValueError('Invalid source clause')
                if len(raw)>2:
                    width = len(raw)
                    break
            if width is not None:
                break
        if width in widths:
            with workspace(meter):
                proof = linked.anchor_coordinates(source,width,meter)
            if proof is not None:
                proof['format'] = FORMAT
                words = evidence_words(proof)
                meter.reserve(words)
                meter.visit('retain_cover_matrix',words)
                if trace is not None:
                    trace.update(mode='resource-backdoor',discovery_work=meter.work)
                try:
                    verdict = check(source,proof,meter,depth)
                except ValueError:
                    meter.release(words)
                    if trace is not None:
                        trace.clear()
                else:
                    return 'resource-backdoor',matching.cells.Answer(verdict,proof)
    return parent.decide(source,meter,depth,trace=trace)
