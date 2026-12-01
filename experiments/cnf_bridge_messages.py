"""Pack a private column by passing two exact occupancy values across each exclusion bridge."""
from experiments import cnf_contact_neighborhoods as previous

base, matching = previous.base, previous.matching
crossing, cut = previous.crossing, previous.cut
side = previous.previous
FORMAT = 'cnf-private-bridge-messages-v1'


def two_edge_port(graph,live,stamp,parent,subtree,meter):
    """Equal nonzero fundamental-cycle signatures expose pairs of separating edges."""
    order = sorted(base.indices(live),key=stamp.__getitem__)
    degrees = {v:(graph[v] & live).bit_count() for v in order}
    chord_count = sum(degrees.values())//2-len(order)+sum(parent[v]<0 for v in order)
    words = (len(graph)+63)//64
    signature_words = (chord_count+63)//64
    meter.reserve((18+signature_words)*len(order)+(7+signature_words)*chord_count)
    parity = {v:0 for v in order}
    high = {v:int(degrees[v]>2) for v in order}
    root,classes = {},{}
    chord = 0

    def record(signature,child,a,b):
        # Two common neighbors give two alternate edge-disjoint paths between a and b.
        meter.visit('screen_two_edge_candidate',5+3*words+signature_words)
        if signature and (graph[a] & graph[b] & live).bit_count()<2:
            classes.setdefault(signature,[]).append((child,a,b))

    for v in order:
        p = parent[v]
        root[v] = v if p<0 else root[p]
        for u in base.indices(graph[v] & live):
            meter.visit('scan_cycle_incidence',4+words)
            if u!=p and stamp[u]<stamp[v]:
                bit = 1 << chord
                chord += 1
                parity[v] ^= bit
                parity[u] ^= bit
                meter.visit('assign_fundamental_cycle',5+3*signature_words)
                record(bit,-1,v,u)
    for v in reversed(order):
        p = parent[v]
        if p>=0:
            record(parity[v],v,v,p)
            parity[p] ^= parity[v]
            high[p] += high[v]
            meter.visit('sum_cycle_signatures',5+3*signature_words)

    best,pivot = (0,0),None
    for group in classes.values():
        for i,(a,u,v) in enumerate(group):
            for j in range(i):
                b,x,y = group[j]
                meter.visit('rank_two_edge_cut',20+words)
                # Tree paths are contiguous in DFS order. The separated side is
                # one subtree, a difference of nested subtrees, or two disjoint ones.
                if a<0 or b<0:
                    t = max(a,b)
                    size,hubs = subtree[t],high[t]
                elif stamp[a]<=stamp[b]<stamp[a]+subtree[a] or stamp[b]<=stamp[a]<stamp[b]+subtree[b]:
                    size,hubs = abs(subtree[a]-subtree[b]),abs(high[a]-high[b])
                else:
                    size,hubs = subtree[a]+subtree[b],high[a]+high[b]
                r = root[u]
                score = min(hubs,high[r]-hubs),min(size,subtree[r]-size)
                if score[0] and score>best:
                    best,pivot = score,max((u,v,x,y),key=lambda t:(degrees[t],-t))
    if pivot is not None:
        meter.visit('found_two_edge_port')
    return pivot


def bridge_blocks(graph, live, meter, find_pivot=False, two_edge=False):
    """Use depth-first low links to find bridges and return blocks in child-first order."""
    n = len(graph)
    words = (n+63)//64
    meter.reserve((22+4*words)*n)
    stamp,low,parent = [-1]*n,[0]*n,[-1]*n
    inner = [neighbors & live for neighbors in graph]
    tick = 0
    bridges = []
    subtree = [1]*n
    separated = [[] for _ in graph]
    pivot,balance = None,0
    for root in base.indices(live):
        if stamp[root]>=0:
            continue
        stamp[root] = low[root] = tick
        tick += 1
        tree_rows = [root]
        stack = [(root,inner[root])]
        while stack:
            v,neighbors = stack[-1]
            meter.visit('scan_bridge_incidence',9+4*words)
            if neighbors:
                bit = neighbors & -neighbors
                u = bit.bit_length()-1
                stack[-1] = v,neighbors ^ bit
                if stamp[u]<0:
                    tree_rows.append(u)
                    parent[u] = v
                    stamp[u] = low[u] = tick
                    tick += 1
                    stack.append((u,inner[u]))
                elif u!=parent[v]:
                    low[v] = min(low[v],stamp[u])
            else:
                stack.pop()
                p = parent[v]
                if p>=0:
                    low[p] = min(low[p],low[v])
                    if find_pivot or two_edge:
                        subtree[p] += subtree[v]
                        if find_pivot and low[v]>=stamp[p]:
                            separated[p].append(subtree[v])
                    if low[v]>stamp[p]:
                        bridges.append((p,v))
        if find_pivot and not bridges:
            for v in tree_rows:
                sizes = separated[v]
                other = len(tree_rows)-1-sum(sizes)
                meter.visit('screen_bridge_articulation',5+len(sizes))
                if len(sizes)+int(other>0)>=2:
                    score = len(tree_rows)-1-max(other,max(sizes))
                    if score>balance:
                        pivot,balance = v,score
    if not bridges:
        if two_edge and pivot is None:
            pivot = two_edge_port(graph,live,stamp,parent,subtree,meter)
        return None,pivot
    meter.visit('found_exclusion_bridge',len(bridges))
    for a,b in bridges:
        inner[a] ^= 1 << b
        inner[b] ^= 1 << a
    blocks = list(previous.connected_masks(inner,live,meter,'walk_bridge_block'))
    owner = {v:i for i,mask in enumerate(blocks) for v in base.indices(mask)}
    tree = [[] for _ in blocks]
    for a,b in bridges:
        i,j = owner[a],owner[b]
        tree[i].append((j,a,b))
        tree[j].append((i,b,a))
    seen,order = set(),[]
    for root in range(len(blocks)):
        if root in seen:
            continue
        seen.add(root)
        todo = [(root,-1,-1,-1)]
        for node,p,port,neighbor in todo:
            for child,here,there in tree[node]:
                if child not in seen:
                    seen.add(child)
                    todo.append((child,node,there,here))
            meter.visit('order_bridge_tree',5+len(tree[node]))
        order.extend(reversed(todo))
    position = {node:i for i,(node,_,_,_) in enumerate(order)}
    return [(blocks[node],position.get(p,-1),port,neighbor) for node,p,port,neighbor in order],None


def local_order(graph, mask, meter, normalize):
    """Degree-ordered breadth-first numbering is a cheap candidate for proof transfer."""
    rows = list(base.indices(mask))
    words = (len(graph)+63)//64
    if normalize:
        degree = {v:(graph[v] & mask).bit_count() for v in rows}
        roots = sorted(rows,key=degree.get)
        meter.visit('order_bridge_roots',(5+words+len(rows).bit_length())*len(rows))
        rows = []
        unseen = mask
        for root in roots:
            if not unseen & (1 << root):
                continue
            unseen ^= 1 << root
            queue = [root]
            for v in queue:
                rows.append(v)
                new = graph[v] & unseen
                unseen ^= new
                count = new.bit_count()
                meter.visit('number_bridge_rows',6+3*words+(3+count.bit_length())*count)
                queue.extend(sorted(base.indices(new),key=degree.get))
    position = {v:i for i,v in enumerate(rows)}
    adjacency = []
    for v in rows:
        neighbors = graph[v] & mask
        meter.visit('translate_bridge_graph',5+3*words+(3+(len(rows)+63)//64)*neighbors.bit_count())
        adjacency.append(sum(1 << position[u] for u in base.indices(neighbors)))
    return rows,tuple(adjacency)


def local_proof(graph, meter):
    """Match an independent placement to an upper bound on this induced local graph."""
    n = len(graph)
    live = (1 << n)-1
    words = (n+63)//64
    hubs = crossing.branching(graph,live,meter)
    if not hubs:
        return cut.pack_paths(graph,live,meter),['paths',[]]

    # Repeatedly take a large clique and a low-degree independent vertex.
    # Agreement of the two cardinalities certifies optimality immediately.
    order = sorted(range(n),key=lambda v:(-graph[v].bit_count(),v))
    meter.visit('order_local_cliques',(6+words+n.bit_length())*n)
    rest,classes = live,[]
    while rest:
        possible = rest
        group = []
        for v in order:
            meter.visit('grow_local_clique',4+3*words)
            if possible & (1 << v):
                group.append(v)
                rest ^= 1 << v
                possible &= graph[v]
        classes.append(group)
    chosen,rest = 0,live
    while rest:
        v = min(base.indices(rest),key=lambda u:(graph[u] & rest).bit_count())
        meter.visit('greedy_local_placement',(5+3*words)*rest.bit_count())
        chosen |= 1 << v
        rest &= ~(graph[v] | (1 << v))
    if chosen.bit_count()==len(classes):
        return chosen,['cliques',classes]
    found = previous.pack_column(graph,live,hubs,meter,True,True)
    if found is None:
        return None
    placement,parts = found
    return placement,['cover',parts]


def query(graph, active, cache, templates, meter, reuse):
    n = active.bit_count()
    words = (len(graph)+63)//64
    with matching.cells.workspace(meter):
        meter.reserve((14+words+(n+63)//64)*n+8)
        rows,key = local_order(graph,active,meter,reuse)
    meter.visit('bridge_local_query')
    if reuse and key in cache:
        index = cache[key]
        meter.visit('reused_bridge_template')
    else:
        with matching.cells.workspace(meter):
            meter.reserve(8+n*(8+(n+63)//64))
            result = local_proof(key,meter)
            if result is None:
                return None
            placement,bound = result
            template = [list(base.indices(placement)),bound]
        index = len(templates)
        meter.reserve(template_words(template)+5+n*(2+(n+63)//64))
        templates.append(template)
        if reuse:
            cache[key] = index
        meter.visit('built_bridge_template')
    meter.reserve(5+n+words)
    return sum(1 << rows[i] for i in templates[index][0]),[index,rows]


def pack_tree(graph, forest, cache, templates, meter, reuse):
    """A child losing one place suppresses its parent's bridge endpoint."""
    size = len(forest)
    blocked = [0]*size
    baseline = [0]*size
    choices,plans = [],[]
    for i,(part,p,port,neighbor) in enumerate(forest):
        active = part & ~blocked[i]
        free = query(graph,active,cache,templates,meter,reuse)
        if free is None:
            return None
        forced_off,ref = free[0],None
        if p>=0 and active & (1 << port):
            forbidden = query(graph,active ^ (1 << port),cache,templates,meter,reuse)
            if forbidden is None:
                return None
            forced_off,ref = forbidden
        choices.append((free[0],forced_off))
        plans.append([list(base.indices(part)),free[1],ref])
        meter.visit('compose_bridge_block',9+part.bit_count())
        if p>=0:
            baseline[p] += baseline[i]+free[0].bit_count()
            if free[0].bit_count()>forced_off.bit_count():
                blocked[p] |= 1 << neighbor
                meter.visit('binding_bridge_message')
    selected = 0
    for i in reversed(range(size)):
        _,p,_,neighbor = forest[i]
        use_off = p>=0 and bool(selected & (1 << neighbor))
        selected |= choices[i][int(use_off)]
    capacity = sum(baseline[i]+choices[i][0].bit_count() for i,(_,p,_,_) in enumerate(forest) if p<0)
    if capacity!=selected.bit_count():
        raise AssertionError('Bridge traceback lost a place')
    return selected,plans


def conditional_tree(graph, live, cache, templates, meter, reuse):
    with matching.cells.workspace(meter):
        forest,_ = bridge_blocks(graph,live,meter)
    if forest is None:
        forest = [(mask,-1,-1,-1) for mask in previous.connected_masks(graph,live,meter,'conditioned_exclusion_parts')]
    return pack_tree(graph,forest,cache,templates,meter,reuse)


def private_structures(graphs,supports,meter):
    used = set()
    for rows in supports:
        meter.visit('bridge_private_rows',1+len(rows))
        if not used.isdisjoint(rows):
            return None
        used.update(rows)
    columns = {}
    pairs = exclusions = 0
    for j,rows in enumerate(supports):
        if not rows:
            continue
        graph = graphs[j]
        live = sum(1 << v for v in rows)
        hubs = crossing.branching(graph,live,meter)
        columns[j] = live,hubs
        if hubs:
            h = hubs.bit_count()
            # Compare the first neighborhood pass with a walk over the exclusion edges.
            pairs += h*(h-1)-sum((graph[v] & hubs).bit_count() for v in base.indices(hubs))
            exclusions += sum((graph[v] & live).bit_count() for v in rows)
            meter.visit('compare_interface_costs',(4+3*((len(graph)+63)//64))*(len(rows)+h))
    return columns,pairs>exclusions


def bridge_evidence(matrix, graphs, columns, source, meter, reuse, condition, two_edge):
    height,width = len(matrix),len(graphs)
    words = (height+63)//64
    meter.reserve((38+8*words)*height+6*width)
    forests = {}
    for j,(live,hubs) in columns.items():
        if hubs:
            graph = graphs[j]
            forests[j] = None,None
            # A minimum degree above half the support rules out separators of size one
            # and edge cuts of size two when there are at least four vertices.
            n = live.bit_count()
            meter.visit('screen_dense_bridge_column',(3+words)*n)
            if n>=4 and all(2*(graph[v] & live).bit_count()>n for v in base.indices(live)):
                continue
            with matching.cells.workspace(meter):
                forests[j] = bridge_blocks(graph,live,meter,condition,condition and two_edge)
    if not any(forest or pivot is not None for forest,pivot in forests.values()):
        return None
    plans,templates,cache,placements = [],[],{},{}
    capacity = width
    for j,(live,_) in columns.items():
        graph = graphs[j]
        if j not in forests:
            packed = cut.pack_paths(graph,live,meter)
        else:
            forest,pivot = forests[j]
            if pivot is None:
                if forest is None:
                    forest = [(mask,-1,-1,-1) for mask in previous.connected_masks(graph,live,meter,'plain_exclusion_parts')]
                result = pack_tree(graph,forest,cache,templates,meter,reuse)
                if result is None:
                    return None
                packed,parts = result
                plans.append([j,None,[parts]])
            else:
                bit = 1 << pivot
                rest = live ^ bit
                omitted = conditional_tree(graph,rest,cache,templates,meter,reuse)
                if omitted is None:
                    return None
                occupied = conditional_tree(graph,rest & ~graph[pivot],cache,templates,meter,reuse)
                if occupied is None:
                    return None
                packed = max(omitted[0],occupied[0] | bit,key=int.bit_count)
                plans.append([j,pivot,[omitted[1],occupied[1]]])
                meter.visit('conditioned_bridge_column')
        seats = list(base.indices(packed))
        capacity += len(seats)-1
        for v in seats[1:]:
            placements[seats[0],v] = j
    if capacity>=height:
        return 'bridge-message-model',base.pairs.source_model(matrix,placements,source,meter)
    return 'bridge-message-deficit',dict(format=FORMAT,matrix=matrix,columns=plans,templates=templates)


def interface_evidence(matrix,graphs,supports,source,meter,reuse,condition,two_edge):
    structures = private_structures(graphs,supports,meter)
    if structures is None:
        return None
    columns,bridge_first = structures
    for use_bridge in (bridge_first,not bridge_first):
        with matching.cells.workspace(meter):
            if use_bridge:
                result = bridge_evidence(matrix,graphs,columns,source,meter,reuse,condition,two_edge)
            else:
                result = previous.cover_evidence(matrix,graphs,supports,source,meter)
        if result is not None:
            return result
    return None


def template_words(template):
    seats,(kind,proof) = template
    size = 8+len(seats)
    if kind=='cliques':
        size += sum(2+len(group) for group in proof)
    elif kind=='cover':
        size += sum(5+len(rows)+sum(2+len(bag) for bag in bags) for rows,bags in proof)
    return size


def evidence_words(proof):
    if isinstance(proof,dict) and proof.get('format')==FORMAT:
        size = 10+base.prior.source_size(proof['matrix'])+sum(map(template_words,proof['templates']))
        for _,_,branches in proof['columns']:
            size += 5+3*len(branches)
            for parts in branches:
                size += sum(8+len(rows)+len(free[1])+(len(off[1])+3 if off else 0) for rows,free,off in parts)
        return size
    return previous.evidence_words(proof)


def verify_template(graph, entry, meter):
    if type(entry) is not list or len(entry)!=2 or type(entry[1]) is not list or len(entry[1])!=2:
        raise ValueError('Malformed local proof')
    n = len(graph)
    live = (1 << n)-1
    chosen = crossing.read_mask(entry[0],n)
    for v in entry[0]:
        meter.visit('verify_local_witness',4+3*((n+63)//64))
        if chosen & graph[v]:
            raise ValueError('Local placement violates an exclusion')
    kind,payload = entry[1]
    if type(payload) is not list:
        raise ValueError('Invalid local upper bound')
    if kind=='paths' and not payload:
        upper = crossing.path_bound(graph,live,meter)
    elif kind=='cliques':
        covered = 0
        for group in payload:
            mask = crossing.read_mask(group,n)
            if not mask or covered & mask:
                raise ValueError('Empty or repeated clique row')
            for v in group:
                meter.visit('verify_local_clique',5+3*((n+63)//64))
                if mask & ~(graph[v] | (1 << v)):
                    raise ValueError('Local group contains a permitted pair')
            covered |= mask
        if covered!=live:
            raise ValueError('Incomplete clique partition')
        upper = len(payload)
    elif kind=='cover':
        upper = previous.factor_bound(graph,live,payload,meter)
    else:
        raise ValueError('Unknown local upper bound')
    if chosen.bit_count()!=upper:
        raise ValueError('Local witness and upper bound differ')
    return upper


def read_query(graph, active, ref, templates, checked, meter):
    if type(ref) is not list or len(ref)!=2:
        raise ValueError('Invalid bridge query')
    index,rows = ref
    if type(index) is not int or not 0<=index<len(templates) or crossing.read_mask(rows,len(graph))!=active:
        raise ValueError('Query does not bind the required rows')
    n = len(rows)
    words = (n+63)//64
    key = [0]*n
    for i,a in enumerate(rows):
        for j in range(i):
            if graph[a] & (1 << rows[j]):
                key[i] |= 1 << j
                key[j] |= 1 << i
        meter.visit('bind_bridge_query',(5+words+(len(graph)+63)//64)*(1+i))
    if index in checked:
        other,bound = checked[index]
        if key!=other:
            raise ValueError('Transferred template has different signed exclusions')
        meter.visit('replay_bridge_reuse',1+n*words)
    else:
        with matching.cells.workspace(meter):
            bound = verify_template(key,templates[index],meter)
        meter.reserve(6+(2+words)*n)
        checked[index] = key,bound
        meter.visit('replay_bridge_template')
    return bound


def forest_bound(graph, live, parts, templates, checked, meter):
    if type(parts) is not list or (not parts and live):
        raise ValueError('Missing bridge blocks')
    seen,masks = 0,[]
    owner = {}
    for i,part in enumerate(parts):
        if type(part) is not list or len(part)!=3:
            raise ValueError('Invalid bridge block')
        mask = crossing.read_mask(part[0],len(graph))
        if not mask or mask & (seen | ~live):
            raise ValueError('Invalid or overlapping bridge rows')
        owner.update((v,i) for v in part[0])
        seen |= mask
        masks.append(mask)
    if seen!=live:
        raise ValueError('Incomplete bridge partition')
    # In child-first order each block has at most one edge to all later blocks.
    later = live
    children = [[] for _ in parts]
    result = 0
    for i,(rows,free_ref,off_ref) in enumerate(parts):
        mask = masks[i]
        later ^= mask
        link = None
        for v in rows:
            edges = graph[v] & later
            meter.visit('verify_bridge_interface',5+3*((len(graph)+63)//64))
            if edges:
                if link is not None or edges & (edges-1):
                    raise ValueError('Multiple links to later blocks')
                link = v,edges.bit_length()-1
        active,subtotal = mask,0
        for endpoint,free,off in children[i]:
            subtotal += free
            if free!=off:
                active &= ~(1 << endpoint)
        free = read_query(graph,active,free_ref,templates,checked,meter)
        restricted = active if link is None else active & ~(1 << link[0])
        if restricted==active:
            if off_ref is not None:
                raise ValueError('Unexpected restricted query')
            off = free
        else:
            off = read_query(graph,restricted,off_ref,templates,checked,meter)
        if free-off not in (0,1):
            raise ValueError('Deleting one row changed capacity by more than one')
        if link is None:
            result += subtotal+free
        else:
            parent_row = link[1]
            children[owner[parent_row]].append((parent_row,subtotal+free,subtotal+off))
    return result


def check_bound(source, proof, meter):
    if (set(proof)!={'format','matrix','columns','templates'} or type(proof['columns']) is not list
            or not proof['columns'] or type(proof['templates']) is not list):
        raise ValueError('Invalid bridge deficit')
    columns = crossing.source_columns(source,proof['matrix'],meter)
    height = len(proof['matrix'])
    words = (height+63)//64
    meter.reserve((30+6*words)*height+6*len(columns))
    plans,checked = {},{}
    for entry in proof['columns']:
        if type(entry) is not list or len(entry)!=3:
            raise ValueError('Invalid bridge column')
        j,pivot,branches = entry
        if type(j) is not int or not 0<=j<len(columns) or j in plans:
            raise ValueError('Invalid or repeated bridge column')
        if pivot is not None and (type(pivot) is not int or not 0<=pivot<height):
            raise ValueError('Invalid conditional bridge row')
        if type(branches) is not list or len(branches)!=1+int(pivot is not None):
            raise ValueError('Missing conditional bridge branch')
        plans[j] = pivot,branches
    total = 0
    for j,graph in enumerate(columns):
        live = sum(1 << r for r,adj in enumerate(graph) if adj.bit_count()!=height-1)
        meter.visit('verify_bridge_support',(5+3*words)*height)
        if j in plans:
            pivot,branches = plans[j]
            rest = live
            if pivot is not None:
                if not live & (1 << pivot):
                    raise ValueError('Conditional row outside sharing support')
                rest ^= 1 << pivot
            bound = forest_bound(graph,rest,branches[0],proof['templates'],checked,meter)
            if pivot is not None:
                on = forest_bound(graph,rest & ~graph[pivot],branches[1],proof['templates'],checked,meter)
                bound = max(bound,1+on)
        else:
            bound = crossing.path_bound(graph,live,meter)
        total += max(1,bound)
    if len(checked)!=len(proof['templates']) or total>=height:
        raise ValueError('Unused template or no strict bridge deficit')
    return total


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof,dict) and proof.get('format')==FORMAT:
        with matching.cells.workspace(meter):
            check_bound(source,proof,meter)
        return 'unsat'
    return previous.check(source,proof,meter,depth)


def propose(source, meter, depth=matching.DEPTH, *, reuse=True, condition=True, two_edge=True):
    mode, proof = None, None
    with matching.cells.workspace(meter):
        found = base.layout(source,meter)
        if found is not None:
            matrix,graphs,supports,legacy = found
            with matching.cells.workspace(meter):
                relaxed,rings = side.cycles.detach(graphs,supports,meter)
                result = base.factored_evidence(matrix,relaxed,supports,source,meter)
                if result is not None:
                    mode,proof = result
                    if rings and mode == 'factored-private-model':
                        side.cycles.restore_model(matrix,rings,proof,meter)
                        mode = 'contact-cycle-model'
                    elif rings:
                        mode = 'contact-cycle-deficit'
            if proof is None:
                with matching.cells.workspace(meter):
                    result = crossing.crossing_evidence(matrix,graphs,supports,source,meter)
                if result is not None:
                    mode,proof = result
            if proof is None:
                with matching.cells.workspace(meter):
                    result = cut.cut_evidence(matrix,graphs,supports,source,meter)
                if result is not None:
                    mode,proof = result
            if proof is None:
                with matching.cells.workspace(meter):
                    result = interface_evidence(matrix,graphs,supports,source,meter,reuse,condition,two_edge)
                if result is not None:
                    mode,proof = result
            if proof is None:
                with matching.cells.workspace(meter):
                    result = side.previous.matching_evidence(matrix,graphs,supports,source,meter)
                if result is not None:
                    mode,proof = result
            if proof is None:
                with matching.cells.workspace(meter):
                    result = side.reduced_evidence(matrix,graphs,supports,source,meter)
                if result is not None:
                    mode,proof = result
            if proof is None and legacy:
                columns = base.permission_lists(graphs,meter)
                mode,proof = base.inherited_evidence(matrix,columns,source,meter)
    if proof is None:
        return base.pairs.stars.propose(source,meter,depth)
    words = evidence_words(proof)
    meter.reserve(words)
    meter.visit('retain_evidence',words)
    return mode,proof


def decide(source, meter, depth=matching.DEPTH):
    mode,proof = propose(source,meter,depth)
    verdict = 'open' if proof is None else check(source,proof,meter,depth)
    return mode,matching.cells.Answer(verdict,proof)
