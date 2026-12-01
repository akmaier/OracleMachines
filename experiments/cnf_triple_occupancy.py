"""Split higher column occupancies from a residual matching with a bounded number of singletons."""
from experiments import cnf_singleton_partner_tree as previous
from experiments import cnf_demand_resource_hall as forced_saturated

matching, pairs, split = previous.matching, previous.pairs, previous.split
components, forced, tree = previous.components, previous.forced, previous.tree
FORMAT = 'cnf-higher-occupancy-pools-v1'


def index_groups(columns, height, meter):
    large, support = [], {}
    words = (height+63)//64
    for j, edges in enumerate(columns):
        with matching.cells.workspace(meter):
            groups = components.options(edges, height, meter)
            choices = [mask for mask in groups if mask.bit_count() >= 3]
            meter.visit('select_large_groups', (2+words)*len(groups))
        if choices:
            large.append((j,choices))
            meter.reserve(5+(3+words)*len(choices))
        for pair in edges:
            if pair not in support:
                meter.reserve(7+words)
            support[pair] = support.get(pair,0) | (1 << j)
            meter.visit('index_occupancy_support', 3+words)
    return large, support


def allocations(large, meter, first=False):
    """Choose zero or one large group per exceptional column without reusing a row."""
    selected = []
    def visit(i, used):
        if i == len(large):
            yield tuple(selected)
            return
        j, groups = large[i]
        if not first:
            yield from visit(i+1, used)
        for mask in groups:
            meter.visit('test_large_group', 3+(mask.bit_length()+63)//64)
            if not used & mask:
                selected.append((j,mask))
                yield from visit(i+1,used | mask)
                selected.pop()
        if first:
            yield from visit(i+1,used)
    yield from visit(0,0)


def residual(height, width, support, selected, meter):
    live, free = (1 << height)-1, (1 << width)-1
    for j, mask in selected:
        live &= ~mask
        free ^= 1 << j
    slack = 2*free.bit_count()-live.bit_count()
    graph, domains = [0]*height, {}
    words = (height+63)//64
    meter.reserve((6+words)*height + (6+words)*len(support))
    for (a,b), mask in support.items():
        meter.visit('restrict_occupancy_pair', 5+3*words)
        if live & (1 << a) and live & (1 << b) and mask & free:
            graph[a] |= 1 << b
            graph[b] |= 1 << a
            domains[a,b] = mask & free
    return live, free, slack, graph, domains


def odd_bound(graph, live, slack, pool, removed, meter):
    excluded = (((1 << len(graph))-1) ^ live) | removed
    odd = sum(mask.bit_count()%2 for mask in previous.component_masks(graph,meter,excluded))
    return odd - (removed & live).bit_count() > 2*pool.bit_count() + slack


def search_case(matrix, source, selected, state, pools, hints, saved_hints, meter):
    live, free, slack, graph, support = state
    height, width = len(matrix), len(matrix[0])
    words = (height+63)//64
    meter.reserve((28+6*words)*height + 5*len(support))
    domains = {}
    for pair, mask in support.items():
        domains[pair] = list(tree.indices(mask))
        meter.reserve(len(domains[pair]))
        meter.visit('expand_pair_columns', (2+words)*mask.bit_count())
    known = list(pools)
    active, owner, changes = [], [-1]*width, []
    def cut(pool):
        with matching.cells.workspace(meter):
            outside = previous.outside_graph(height,support,pool,meter)
            if odd_bound(outside,live,slack,pool,0,meter):
                return 0
            seen = centers = 0
            for mask in outside:
                meter.visit('occupancy_leaf_centers', 3+3*words)
                if mask.bit_count() == 1:
                    centers |= seen & mask
                    seen |= mask
            if centers and odd_bound(outside,live,slack,pool,centers,meter):
                return centers
        return None

    for prior in (0, *known):
        mask = prior & free
        removed = cut(mask)
        if removed is not None:
            if prior:
                meter.visit('transferred_occupancy_cut')
            return None, (mask,removed)

    # A previous branch may have lost its reserved column. Recheck every
    # hint and every learned pool against the residual domains in this branch.
    masks = {pool & free for pool in known}
    def visit(rows, singles_left):
        if not rows:
            chosen = {active[i]:j for j,i in enumerate(owner) if i >= 0}
            for j,group in selected:
                members = list(tree.indices(group))
                for other in members[1:]:
                    chosen[members[0],other] = j
            meter.visit('model_large_groups', len(selected))
            meter.visit('model_empty_columns', (singles_left//2))
            return pairs.source_model(matrix,chosen,source,meter), None
        meter.visit('choose_occupancy_partner', (5+3*words)*rows.bit_count())
        row = min(tree.indices(rows),key=lambda i:(graph[i]&rows).bit_count())
        tail = rows ^ (1 << row)
        for other in tree.indices(graph[row] & tail):
            pair = (min(row,other),max(row,other))
            active.append(pair)
            for mask in masks:
                meter.visit('test_occupancy_pool', 3+words)
                if support[pair] & ~mask:
                    continue
                meter.visit('count_occupancy_pairs', (3+words)*len(active))
                if sum(not support[p] & ~mask for p in active) > mask.bit_count():
                    meter.visit('skip_occupancy_pool')
                    break
            else:
                mark = len(changes)
                preferred = hints.get(pair) if hints is not None else None
                if preferred is not None and owner[preferred] < 0 and support[pair] & (1 << preferred):
                    meter.reserve(3)
                    changes.append((preferred,-1))
                    owner[preferred] = len(active)-1
                    meter.visit('transfer_column_assignment')
                    hall = None
                else:
                    hall = tree.augment(active,len(active)-1,domains,owner,changes,meter)
                if hall is None:
                    if hints is not None:
                        for col,_ in changes[mark:]:
                            saved_hints[active[owner[col]]] = col
                        meter.visit('remember_occupancy_matches', 3*(len(changes)-mark))
                    model, witness = visit(tail ^ (1 << other),singles_left)
                    if model is not None or witness is not None:
                        return model, witness
                else:
                    pool = 0
                    for i in hall:
                        pool |= support[active[i]]
                    meter.visit('learn_occupancy_pool', (4+words)*len(hall))
                    if pool not in masks:
                        masks.add(pool)
                        pools.add(pool)
                        meter.reserve(6+2*words)
                        removed = cut(pool)
                        if removed is not None:
                            return None, (pool,removed)
                tree.rollback(owner,changes,mark,meter)
            active.pop()
        if singles_left:
            meter.visit('leave_singleton')
            return visit(tail,singles_left-1)
        return None, None
    return visit(live,slack)


def occupancy_evidence(matrix, columns, source, meter, transfer=True, pool_reuse=True, first=False):
    height, width = len(matrix), len(columns)
    large, support = index_groups(columns,height,meter)
    if not large:
        return None
    hints, pools, cuts = {}, set(), set()
    words = (height+63)//64
    meter.reserve(10*len(support) + 10*height)
    for selected in allocations(large,meter,first):
        meter.visit('occupancy_branch')
        branch_pools = pools.copy() if pool_reuse else set()
        saved_hints = {}
        with matching.cells.workspace(meter):
            meter.reserve((4+words)*len(branch_pools))
            state = residual(height,width,support,selected,meter)
            model, cut = search_case(matrix,source,selected,state,branch_pools,
                                     hints if transfer else None,saved_hints,meter)
        if model is not None:
            return 'occupancy-model', model
        hints.update(saved_hints)
        for mask in branch_pools - pools:
            meter.reserve(5+words+mask.bit_count())
            pools.add(mask)
        if cut is not None and cut not in cuts:
            meter.reserve(8+2*words+sum(mask.bit_count() for mask in cut))
            cuts.add(cut)
    return 'occupancy-shortage', dict(format=FORMAT,matrix=matrix,
             pools=[list(tree.indices(mask)) for mask in sorted(pools)],
             cuts=[[list(tree.indices(u)),list(tree.indices(s))] for u,s in sorted(cuts)])


def propose(source, meter, depth=matching.DEPTH, *, transfer=True, pool_reuse=True, first=False):
    proof = None
    with matching.cells.workspace(meter):
        found = components.layout(source, meter)
        if found is not None:
            matrix, columns = found
            height, width = len(matrix), len(columns)
            with matching.cells.workspace(meter):
                domains = pairs.pair_domains(columns, height, meter)
                if domains is not None:
                    meter.visit('pair_resource_route')
                    chosen, cover = pairs.match_resources(domains, width, height - width, meter)
                    if cover is None:
                        mode, proof = 'pair-resource-model', pairs.source_model(matrix, chosen, source, meter)
                    else:
                        mode, proof = 'pair-resource-deficit', pairs.capacity_core(matrix, domains, cover, meter)
            if proof is None:
                with matching.cells.workspace(meter):
                    found_split = split.find_split(columns, height, meter)
                    if found_split is not None:
                        mode, proof = split.solve_split(matrix, found_split[1], found_split[0], source, meter, True)
            if proof is None:
                with matching.cells.workspace(meter):
                    if height == 2*width-1:
                        result = previous.singleton_evidence(matrix, columns, source, meter)
                    else:
                        result = forced_saturated.saturated_evidence(matrix, columns, source, meter)
                if result is not None:
                    mode, proof = result
            if proof is None:
                parts = components.components(columns, True, meter)
                # Independent single-column components already have a local
                # optimum routine. Avoid constructing their Cartesian product.
                if height in (2*width-1,2*width) and any(len(cols)>1 for _,cols in parts):
                    with matching.cells.workspace(meter):
                        result = occupancy_evidence(matrix, columns, source, meter, transfer, pool_reuse, first)
                    if result is not None:
                        mode, proof = result
                if proof is None:
                    if len(parts) > 1:
                        mode, proof = forced.previous.local_evidence(matrix, columns, parts, source, meter, True)
                    else:
                        mode, proof = forced.previous.frontier.evidence(matrix, columns, source, meter, 'ordered', None)
    if proof is None:
        return pairs.stars.propose(source, meter, depth)
    words = evidence_words(proof)
    meter.reserve(words)
    meter.visit('retain_evidence', words)
    return mode, proof


def evidence_words(proof):
    if not isinstance(proof,dict) or proof.get('format') != FORMAT:
        return previous.evidence_words(proof)
    return (16 + forced.previous.prior.source_size(proof['matrix'])
            + sum(4+len(p) for p in proof['pools']) + sum(8+len(p)+len(s) for p,s in proof['cuts']))


def raw_groups(matrix, source, meter):
    """Enumerate possible large occupancies from lower triangular original-clause permissions."""
    if type(matrix) is not list or not matrix or type(matrix[0]) is not list:
        raise ValueError('Missing signed matrix')
    binder = forced.source_permissions if len(matrix)==2*len(matrix[0]) else previous.source_permissions
    columns = binder(source,matrix,meter)
    large, support = [], {}
    words = (len(matrix)+63)//64
    for j, masks in enumerate(columns):
        choices = []
        def extend(chosen, candidates):
            for row in tree.indices(candidates):
                group = chosen | (1 << row)
                choices.append(group)
                meter.reserve(4+words)
                meter.visit('verify_large_group', 5+4*words)
                extend(group,candidates & masks[row])
        for b, mask in enumerate(masks):
            for a in tree.indices(mask):
                if (a,b) not in support:
                    meter.reserve(7+words)
                support[a,b] = support.get((a,b),0) | (1 << j)
                meter.visit('verify_occupancy_edge', 5+3*words)
                extend((1 << a) | (1 << b), mask & masks[a])
        if choices:
            large.append((j,choices))
    return large, support


def read_mask(values, limit):
    if (type(values) is not list or len(values)>limit
            or any(type(i) is not int or not 0 <= i < limit for i in values) or len(set(values))!=len(values)):
        raise ValueError('Invalid occupancy index set')
    return sum(1 << i for i in values)


def uncovered(state, pools, cuts, meter):
    live, free, slack, graph, support = state
    height = len(graph)
    words = (height+63)//64
    for pool, removed in cuts:
        mask = pool & free
        with matching.cells.workspace(meter):
            outside = previous.outside_graph(height,support,mask,meter)
            if odd_bound(outside,live,slack,mask,removed,meter):
                return False
    # Verify the residual independently, deleting each chosen singleton as a
    # separate option and counting pairs in each submitted pool along the path.
    masks = sorted({pool & free for pool in pools})
    counts, caps = [0]*len(masks), [mask.bit_count() for mask in masks]
    contained = {}
    for pair, domain in support.items():
        meter.visit('verify_occupancy_containment', (4+words)*(1+len(masks)))
        ids = [i for i,mask in enumerate(masks) if not domain & ~mask]
        meter.reserve(5+len(ids))
        contained[pair] = ids
    def check_rows(rows, remaining):
        if not rows:
            return True
        meter.visit('verify_occupancy_pivot', (5+3*words)*rows.bit_count())
        row = min(tree.indices(rows),key=lambda i:(graph[i]&rows).bit_count())
        tail = rows ^ (1 << row)
        if remaining and check_rows(tail,remaining-1):
            return True
        for other in tree.indices(graph[row] & tail):
            ids = contained[min(row,other),max(row,other)]
            meter.visit('verify_occupancy_pair', 5+3*words+5*len(ids))
            if any(counts[i]==caps[i] for i in ids):
                continue
            for i in ids:
                counts[i] += 1
            if check_rows(tail ^ (1 << other),remaining):
                return True
            for i in ids:
                counts[i] -= 1
        return False
    return check_rows(live,slack)


def check(source, proof, meter, depth=matching.DEPTH):
    if not isinstance(proof,dict) or proof.get('format') != FORMAT:
        return previous.check(source,proof,meter,depth)
    with matching.cells.workspace(meter):
        if set(proof) != {'format','matrix','pools','cuts'} or any(type(proof[k]) is not list for k in ('cuts','pools')):
            raise ValueError('Malformed occupancy proof')
        matrix = proof['matrix']
        large, support = raw_groups(matrix,source,meter)
        h, w = len(matrix), len(matrix[0])
        pools = [read_mask(p,w) for p in proof['pools']]
        cuts = []
        for entry in proof['cuts']:
            if type(entry) is not list or len(entry)!=2:
                raise ValueError('Invalid occupancy cut')
            cuts.append((read_mask(entry[0],w),read_mask(entry[1],h)))
        meter.reserve(10*(1+len(pools)+len(cuts))+10*h)
        meter.visit('read_occupancy_evidence', sum(4+len(p) for p in proof['pools'])
                    + sum(8+len(p)+len(s) for p,s in proof['cuts']))
        for selected in allocations(large,meter):
            with matching.cells.workspace(meter):
                state = residual(h,w,support,selected,meter)
                if uncovered(state,pools,cuts,meter):
                    raise ValueError('Uncovered feasible grouping of demands')
    return 'unsat'


def decide(source, meter, depth=matching.DEPTH, **options):
    mode, proof = propose(source,meter,depth,**options)
    return mode, matching.cells.Answer('open' if proof is None else check(source,proof,meter,depth),proof)
