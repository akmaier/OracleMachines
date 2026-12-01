"""Pack a private column by conditioning on up to three rows that leave paths and cycles."""
from itertools import combinations, islice

from experiments import cnf_two_contact_cycles as previous

base, matching = previous.base, previous.matching
FORMAT = 'cnf-private-contact-cutset-v1'
LIMIT = 3


def find_cut(graph, live, budget, meter):
    """Any deletion to degree two hits a high-degree vertex or one of three neighbors."""
    words = (len(graph)+63)//64
    for v in base.indices(live):
        adjacent = live & graph[v]
        meter.visit('screen_cut_degree', 5+3*words)
        if adjacent.bit_count() <= 2:
            continue
        if not budget:
            return None
        for choice in (v, *islice(base.indices(adjacent), 3)):
            cut = find_cut(graph, live ^ (1 << choice), budget-1, meter)
            if cut is not None:
                return [choice, *cut]
        return None
    return []


def pack_paths(graph, live, meter):
    """Recover a maximum independent set by walking from endpoints before closing cycles."""
    words = (len(graph)+63)//64
    endpoints = 0
    selected = 0
    for v in base.indices(live):
        meter.visit('index_path_ends', 4+3*words)
        if (graph[v] & live).bit_count() < 2:
            endpoints |= 1 << v
    while live:
        starts = endpoints or live
        step = starts & -starts
        cycle = not endpoints
        length = 0
        while step:
            v = step.bit_length()-1
            live ^= step
            endpoints &= ~step
            if length % 2 == 0:
                selected |= step
            length += 1
            onward = graph[v] & live
            meter.visit('walk_contact_residual', 10+7*words)
            last, step = step, onward & -onward
        if cycle and length % 2:
            selected ^= last
    return selected


def best_packing(graph, live, cut, meter):
    free = live
    for v in cut:
        free &= ~(1 << v)
    words = (len(graph)+63)//64
    best = 0
    for mask in range(1 << len(cut)):
        residual, selected = free, 0
        meter.visit('contact_assignment')
        for i,v in enumerate(cut):
            meter.visit('choose_contact', 5+4*words)
            if mask & (1 << i):
                if selected & graph[v]:
                    break
                selected |= 1 << v
                residual &= ~graph[v]
        else:
            chosen = selected | pack_paths(graph, residual, meter)
            if chosen.bit_count() > best.bit_count():
                best = chosen
    return list(base.indices(best))


def cut_evidence(matrix, graphs, supports, source, meter):
    height, width = len(matrix), len(graphs)
    words = (height+63)//64
    meter.reserve(18*height + 5*width + 20*words)
    used = 0
    active = {}
    for j,rows in enumerate(supports):
        if rows:
            live = sum(1 << r for r in rows)
            meter.visit('private_cut_rows', (4+words)*len(rows))
            if used & live:
                return None
            used |= live
            active[j] = live
    optima = {}
    capacity = width
    for j,live in active.items():
        cut = find_cut(graphs[j], live, LIMIT, meter)
        if cut is None:
            meter.visit('exceeded_contact_cut')
            return None
        packing = best_packing(graphs[j], live, cut, meter)
        optima[j] = packing, cut
        capacity += len(packing)-1
    if capacity >= height:
        chosen = {(pack[0],r): j for j,(pack,_) in optima.items() for r in pack[1:]}
        return 'contact-cut-model', base.pairs.source_model(matrix,chosen,source,meter)

    groups, blocks = [], []
    meter.reserve(7*height*width)
    for j,column in enumerate(zip(*matrix)):
        meter.visit('emit_contact_column', (10+height.bit_length())*height)
        if j not in optima:
            groups.append(sorted(column))
            continue
        rows = supports[j]
        inside = set(rows)
        missing = [column[r] for r in range(height) if r not in inside]
        index = {r:i for i,r in enumerate(rows)}
        edges = []
        for i,r in enumerate(rows):
            for s in rows[:i]:
                meter.visit('emit_contact_edge', 3+words)
                if graphs[j][r] & (1 << s):
                    meter.reserve(3)
                    edges.append([index[s],i])
        blocks.append(dict(vertices=[column[r] for r in rows], outside=sorted(missing),
                           edges=edges, cut=[index[r] for r in optima[j][1]]))
    return 'contact-cut-deficit', dict(format=FORMAT, demands=[sorted(r) for r in matrix],
                                      groups=groups, blocks=blocks)


def component_bound(neighbors, cut, meter):
    """Cold upper bound by component sizes and degrees under each admissible cut assignment."""
    n = len(neighbors)
    words = (n+63)//64
    rest = set(range(n)).difference(cut)
    meter.visit('verify_cut_degrees', (3+words)*n+sum(map(len,neighbors)))
    if any(sum(w in rest for w in neighbors[v]) > 2 for v in rest):
        raise ValueError('Contact deletion leaves branching')
    bound = 0
    for size in range(len(cut)+1):
        for chosen in combinations(cut,size):
            meter.visit('bound_contact_state', 4+n+size*size)
            if any(w in neighbors[v] for v,w in combinations(chosen,2)):
                continue
            live = rest.copy()
            for v in chosen:
                meter.visit('bound_contact_neighbors', 1+len(neighbors[v]))
                live.difference_update(neighbors[v])
            remaining = live.copy()
            total = size
            while remaining:
                stack = [remaining.pop()]
                count, path = 0, False
                while stack:
                    v = stack.pop()
                    count += 1
                    degree = 0
                    for w in neighbors[v]:
                        degree += w in live
                        if w in remaining:
                            remaining.remove(w)
                            stack.append(w)
                    meter.visit('bound_contact_component', 6+4*len(neighbors[v]))
                    path |= degree < 2
                total += (count+int(path))//2
            bound = max(bound,total)
    return bound


def evidence_words(proof):
    if not isinstance(proof,dict) or proof.get('format') != FORMAT:
        return previous.evidence_words(proof)
    return (8+base.prior.source_size(proof['demands'])+base.prior.source_size(proof['groups'])
            +sum(10+len(b['vertices'])+len(b['outside'])+len(b['cut'])+3*len(b['edges'])
                 for b in proof['blocks']))


def check_bound(source, proof, meter):
    if (set(proof) != {'format','demands','groups','blocks'}
            or any(type(proof[k]) is not list for k in ('demands','groups','blocks'))):
        raise ValueError('Malformed contact deficit')
    demands, vertices = set(), set()
    for demand in proof['demands']:
        if not base.canonical_literals(demand) or vertices.intersection(demand):
            raise ValueError('Malformed or overlapping contact demands')
        meter.reserve(10*len(demand)+4)
        meter.visit('bind_contact_demands', (5+len(demand).bit_length())*len(demand))
        vertices.update(demand)
        demands.add(tuple(demand))

    # Number each block locally. A bit in row i names a required exclusion
    # to a lower index, so a dense ordinary column costs one mask per row.
    address, pending_edges = {}, []

    def bind(items, clique_start):
        n = len(items)
        words = (n+63)//64
        meter.reserve((7+words)*n+3)
        meter.visit('index_contact_block', (6+words)*n)
        block_id = len(pending_edges)
        masks = []
        for i,v in enumerate(items):
            if type(v) is not int or v not in vertices or v in address:
                raise ValueError('Unknown or repeated contact literal')
            address[v] = block_id,i
            # Outside choices exclude every earlier inside and outside choice.
            masks.append((1 << i)-1 if i >= clique_start else 0)
        pending_edges.append(masks)
        return masks

    capacity = len(proof['groups'])
    for group in proof['groups']:
        if not base.canonical_literals(group):
            raise ValueError('Malformed exclusive group')
        bind(group,0)
    for block in proof['blocks']:
        if (type(block) is not dict or set(block) != {'vertices','outside','edges','cut'}
                or any(type(v) is not list for v in block.values())):
            raise ValueError('Malformed contact block')
        inside, outside = block['vertices'], block['outside']
        n, cut = len(inside), block['cut']
        if (not n or len(cut) > LIMIT or any(type(v) is not int or not 0 <= v < n for v in cut)
                or len(cut) != len(set(cut))):
            raise ValueError('Invalid contact cut')
        masks = bind(inside+outside,n)
        meter.reserve(18*n + 5*len(block['edges']))
        neighbors = [set() for _ in inside]
        for edge in block['edges']:
            if (type(edge) is not list or len(edge) != 2 or any(type(v) is not int for v in edge)
                    or not 0 <= edge[0] < edge[1] < n):
                raise ValueError('Malformed contact edge')
            a,b = edge
            if b in neighbors[a]:
                raise ValueError('Duplicate contact edge')
            neighbors[a].add(b)
            neighbors[b].add(a)
            masks[b] |= 1 << a
            meter.visit('require_contact_edge', 5+(b+63)//64)
        capacity += max(int(bool(outside)),component_bound(neighbors,cut,meter))
    if address.keys() != vertices or capacity >= len(demands):
        raise ValueError('Missing demand choices or no strict deficit')

    for raw in source:
        if type(raw) not in (tuple,list) or any(type(v) is not int or not v for v in raw):
            raise ValueError('Malformed source clause')
        meter.visit('validate_contact_clause', 4+len(raw))
        if len(raw)==2 and raw[0] != raw[1]:
            key = (min(raw),max(raw))
            if key[0] == -key[1]:
                continue
        else:
            with base.prior.cut.scratch(meter, 4*len(raw)+2):
                meter.visit('normalize_contact_clause', (5+len(raw).bit_length())*len(raw))
                items = set(raw)
                if any(-v in items for v in items):
                    continue
                key = tuple(sorted(items))
        demands.discard(key)
        if len(key) == 2:
            a,b = (address.get(-v) for v in key)
            if a is not None and b is not None and a[0] == b[0]:
                lo,hi = sorted((a[1],b[1]))
                meter.visit('match_contact_edge', 6+(hi+63)//64)
                pending_edges[a[0]][hi] &= ~(1 << lo)
    meter.visit('finish_contact_blocks', len(vertices)+len(pending_edges))
    if demands or any(any(masks) for masks in pending_edges):
        raise ValueError('Missing source demand or exclusion')


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof,dict) and proof.get('format') == FORMAT:
        with matching.cells.workspace(meter):
            check_bound(source,proof,meter)
        return 'unsat'
    return previous.check(source,proof,meter,depth)


def propose(source, meter, depth=matching.DEPTH):
    mode, proof = None, None
    with matching.cells.workspace(meter):
        found = base.layout(source,meter)
        if found is not None:
            matrix,graphs,supports,legacy = found
            with matching.cells.workspace(meter):
                relaxed,rings = previous.detach(graphs,supports,meter)
                result = base.factored_evidence(matrix,relaxed,supports,source,meter)
                if result is not None:
                    mode,proof = result
                    if rings and mode == 'factored-private-model':
                        previous.restore_model(matrix,rings,proof,meter)
                        mode = 'contact-cycle-model'
                    elif rings:
                        mode = 'contact-cycle-deficit'
            if proof is None:
                with matching.cells.workspace(meter):
                    result = cut_evidence(matrix,graphs,supports,source,meter)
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
