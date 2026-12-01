"""Condition on which side of a nearly complete crossing can occupy a private column."""
from experiments import cnf_contact_cutsets as old
from experiments.cnf_triple_occupancy import read_mask

base, matching = old.base, old.matching
FORMAT = 'cnf-private-crossing-contacts-v1'


def branching(graph, live, meter):
    words = (len(graph)+63)//64
    hubs = 0
    for v in base.indices(live):
        meter.visit('crossing_degree', 4+3*words)
        if (graph[v] & live).bit_count() > 2:
            hubs |= 1 << v
    return hubs


def candidate_sides(graph, hubs, meter):
    """In the contact permission graph the sides are components, or joined by one bridge."""
    words = (len(graph)+63)//64
    unseen = hubs
    components, forest = [], []
    while unseen:
        root = (unseen & -unseen).bit_length()-1
        unseen ^= 1 << root
        order, parents = [root], [-1]
        for i,v in enumerate(order):
            children = unseen & ~graph[v]
            unseen ^= children
            meter.visit('span_contact_permissions', (6+3*words)*(1+children.bit_count()))
            for child in base.indices(children):
                order.append(child)
                parents.append(i)
        subtrees = [1 << v for v in order]
        for i in range(len(order)-1,0,-1):
            subtrees[parents[i]] |= subtrees[i]
            meter.visit('collect_contact_subtree', 4+2*words)
        components.append(subtrees[0])
        forest.extend(subtrees[1:])
    if len(components) == 2:
        yield components[0],components[1]
    elif len(components) == 1:
        for side in forest:
            yield side,hubs ^ side


def discover_crossing(graph, live, hubs, meter):
    words = (len(graph)+63)//64
    for left,right in candidate_sides(graph,hubs,meter):
        meter.visit('screen_crossing_sides', 4+2*words)
        if min(left.bit_count(),right.bit_count()) < 2:
            continue
        exceptional = None
        for a in base.indices(left):
            partners = right & ~graph[a]
            meter.visit('inspect_cross_permissions', 5+3*words)
            if partners:
                if exceptional is not None or partners.bit_count() > 1:
                    break
                exceptional = a,partners.bit_length()-1
        else:
            if branching(graph,live ^ left,meter) or branching(graph,live ^ right,meter):
                continue
            best = 0
            for omitted in (left,right):
                meter.visit('crossing_alternative')
                pack = old.pack_paths(graph,live ^ omitted,meter)
                if pack.bit_count() > best.bit_count():
                    best = pack
            if exceptional is not None:
                a,b = exceptional
                meter.visit('crossing_alternative')
                meter.visit('mixed_contact_pair', 8+6*words)
                rest = live & ~(left | right | graph[a] | graph[b])
                pack = (1 << a) | (1 << b) | old.pack_paths(graph,rest,meter)
                if pack.bit_count() > best.bit_count():
                    best = pack
            meter.visit('recognized_contact_crossing')
            return best,left,right
    return None


def crossing_evidence(matrix, graphs, supports, source, meter):
    height, width = len(matrix),len(graphs)
    words = (height+63)//64
    meter.reserve((15+3*words)*height+5*width)
    used = 0
    for rows in supports:
        live = sum(1 << r for r in rows)
        meter.visit('screen_crossing_privacy', (3+words)*(1+len(rows)))
        if used & live:
            return None
        used |= live
    crossings, placements = [], {}
    capacity = width
    for j,rows in enumerate(supports):
        if not rows:
            continue
        live = sum(1 << r for r in rows)
        graph = graphs[j]
        hubs = branching(graph,live,meter)
        if hubs:
            found = discover_crossing(graph,live,hubs,meter)
            if found is None:
                return None
            pack,left,right = found
            crossings.append([j,list(base.indices(left)),list(base.indices(right))])
        else:
            pack = old.pack_paths(graph,live,meter)
        seats = list(base.indices(pack))
        capacity += len(seats)-1
        for v in seats[1:]:
            placements[seats[0],v] = j
    if not crossings:
        return None
    if capacity >= height:
        return 'crossing-contact-model', base.pairs.source_model(matrix,placements,source,meter)
    return 'crossing-contact-deficit', dict(format=FORMAT,matrix=matrix,crossings=crossings)


def source_columns(source, matrix, meter):
    """Bind the submitted signed rows and reconstruct their within-column exclusions."""
    if type(source) not in (list,tuple) or type(matrix) is not list or not matrix or type(matrix[0]) is not list:
        raise ValueError('Missing signed demands')
    h,w = len(matrix),len(matrix[0])
    if w < 3 or h <= w:
        raise ValueError('Invalid deficit dimensions')
    words = (h+63)//64
    meter.reserve((16+words)*h*w+10*h)
    meter.visit('bind_crossing_matrix', h*w*(7+w.bit_length()+words))
    pending, position = set(),{}
    for r,row in enumerate(matrix):
        if type(row) is not list or len(row)!=w or any(type(v) is not int or not v for v in row):
            raise ValueError('Invalid signed demand')
        pending.add(tuple(sorted(row)))
        for j,v in enumerate(row):
            position[-v] = j,r
    if len({abs(v) for v in position}) != h*w:
        raise ValueError('Repeated demand variable')
    columns = [[0]*h for _ in range(w)]
    for raw in source:
        if type(raw) not in (tuple,list) or any(type(v) is not int or not v for v in raw):
            raise ValueError('Invalid source clause')
        meter.visit('scan_crossing_source', 2+len(raw))
        if len(raw)==2:
            x,y = raw
        else:
            with base.prior.cut.scratch(meter,4*len(raw)+2):
                meter.visit('normalize_crossing_clause', (4+len(raw).bit_length())*len(raw))
                items = set(raw)
                if len(items)!=2:
                    pending.discard(tuple(sorted(items)))
                    continue
                x,y = items
        a,b = position.get(x),position.get(y)
        if a is not None and b is not None and a[0]==b[0] and a[1]!=b[1]:
            col = columns[a[0]]
            col[a[1]] |= 1 << b[1]
            col[b[1]] |= 1 << a[1]
            meter.visit('bind_crossing_exclusion', 7+4*words)
    if pending:
        raise ValueError('Missing source demand')
    return columns


def path_bound(graph, live, meter):
    """Cold replay counts vertices and edges of each connected residual component."""
    unseen, total = live,0
    words = (len(graph)+63)//64
    while unseen:
        queue = unseen & -unseen
        unseen ^= queue
        count = degree_sum = 0
        while queue:
            bit = queue & -queue
            adjacent = graph[bit.bit_length()-1] & live
            degree = adjacent.bit_count()
            meter.visit('check_crossing_component', 11+7*words)
            if degree > 2:
                raise ValueError('Crossing leaves a branching residual')
            degree_sum += degree
            count += 1
            added = adjacent & unseen
            unseen ^= added
            queue = (queue ^ bit) | added
        total += (count+int(degree_sum < 2*count))//2
    return total


def check_bound(source, proof, meter):
    if set(proof)!={'format','matrix','crossings'} or type(proof['crossings']) is not list or not proof['crossings']:
        raise ValueError('Invalid crossing certificate')
    columns = source_columns(source,proof['matrix'],meter)
    height = len(proof['matrix'])
    words = (height+63)//64
    meter.reserve((12+3*words)*height+5*len(columns))
    all_rows = (1 << height)-1
    sides = {}
    for entry in proof['crossings']:
        if type(entry) is not list or len(entry)!=3:
            raise ValueError('Malformed crossing descriptor')
        j,a,b = entry
        if type(j) is not int or not 0 <= j < len(columns) or j in sides:
            raise ValueError('Invalid crossing column')
        left,right = read_mask(a,height),read_mask(b,height)
        if not left or not right or left & right:
            raise ValueError('Overlapping or empty crossing sides')
        sides[j] = left,right
    total = 0
    for j,graph in enumerate(columns):
        # A universally excluded row can only occupy the column alone.
        live = sum(1 << v for v in range(height) if graph[v] != all_rows ^ (1 << v))
        meter.visit('verify_sharing_rows', (5+3*words)*height)
        if j not in sides:
            bound = path_bound(graph,live,meter)
        else:
            left,right = sides[j]
            if (left|right) & ~live:
                raise ValueError('Contact outside sharing support')
            bound = max(path_bound(graph,live & ~left,meter),path_bound(graph,live & ~right,meter))
            mixed = 0
            for a in base.indices(left):
                meter.visit('verify_contact_partners', 5+3*words)
                for b in base.indices(right & ~graph[a]):
                    mixed += 1
                    if mixed > 1:
                        raise ValueError('Multiple permitted cross pairs')
                    rest = live & ~(left | right | graph[a] | graph[b])
                    bound = max(bound,2+path_bound(graph,rest,meter))
        total += max(1,bound)
    if total >= height:
        raise ValueError('No strict crossing capacity deficit')
    return total


def evidence_words(proof):
    if isinstance(proof,dict) and proof.get('format')==FORMAT:
        return 6+base.prior.source_size(proof['matrix'])+sum(5+len(a)+len(b) for _,a,b in proof['crossings'])
    return old.evidence_words(proof)


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof,dict) and proof.get('format')==FORMAT:
        with matching.cells.workspace(meter):
            check_bound(source,proof,meter)
        return 'unsat'
    return old.check(source,proof,meter,depth)


def propose(source, meter, depth=matching.DEPTH):
    mode, proof = None, None
    with matching.cells.workspace(meter):
        found = base.layout(source,meter)
        if found is not None:
            matrix,graphs,supports,legacy = found
            with matching.cells.workspace(meter):
                relaxed,rings = old.previous.detach(graphs,supports,meter)
                result = base.factored_evidence(matrix,relaxed,supports,source,meter)
                if result is not None:
                    mode,proof = result
                    if rings and mode == 'factored-private-model':
                        old.previous.restore_model(matrix,rings,proof,meter)
                        mode = 'contact-cycle-model'
                    elif rings:
                        mode = 'contact-cycle-deficit'
            if proof is None:
                with matching.cells.workspace(meter):
                    result = crossing_evidence(matrix,graphs,supports,source,meter)
                if result is not None:
                    mode,proof = result
            if proof is None:
                with matching.cells.workspace(meter):
                    result = old.cut_evidence(matrix,graphs,supports,source,meter)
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
