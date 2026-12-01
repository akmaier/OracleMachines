"""Find a degree-two contact partition with a reduced not-all-equal SAT instance."""
from itertools import combinations

from experiments import cnf_matching_crossings as previous

crossing = previous.previous
cut = crossing.old
cycles = cut.previous
base, matching = previous.base, previous.matching
FORMAT = 'cnf-private-contact-components-v1'


def seven_excluded_contacts(graph, hubs, meter):
    """A witnessed seven-clique cannot fit two sides of induced degree at most two."""
    if hubs.bit_count()<7:
        return False
    words = (len(graph)+63)//64
    possible = 0
    for v in base.indices(hubs):
        meter.visit('screen_side_clique',4+3*words)
        if (hubs & graph[v]).bit_count()>=6:
            possible |= 1 << v
    # One greedy attempt is enough for pruning. Failure continues to the exact search.
    for needed in range(7,0,-1):
        meter.visit('screen_side_clique',5+3*words)
        if possible.bit_count()<needed:
            return False
        first = (possible & -possible).bit_length()-1
        possible &= graph[first]
    return True


def side_constraints(graph, live, hubs, meter):
    """Each scope represents the positive and negative clause on its side bits."""
    words = (len(graph)+63)//64
    outside = live ^ hubs
    scopes = set()
    for v in base.indices(hubs):
        degree_outside = (graph[v] & outside).bit_count()
        meter.visit('encode_contact_degrees', 5+3*words)
        if degree_outside>2:
            return None
        neighbors = list(base.indices(graph[v] & hubs))
        for forbidden in combinations(neighbors,3-degree_outside):
            scope = (1 << v) | sum(1 << r for r in forbidden)
            meter.visit('encode_contact_clause_pair', (4+words)*(1+len(forbidden)))
            if scope not in scopes:
                meter.reserve(5+words)
                scopes.add(scope)
    meter.visit('encode_order_clauses', (3+words+len(scopes).bit_length())*len(scopes))
    return sorted(scopes,key=lambda scope:(scope.bit_count(),scope))


def solve_sides(scopes, hubs, meter):
    """Propagate the paired clauses and branch with one fixed bit for side symmetry."""
    if not hubs:
        return None
    words = (hubs.bit_length()+63)//64
    meter.reserve((8+4*words)*hubs.bit_count())
    stack = [(hubs & -hubs,0)]
    while stack:
        left,right = stack.pop()
        meter.visit('side_search_node')
        while True:
            before = left | right
            pivot = 0
            shortest = hubs.bit_count()+1
            for scope in scopes:
                meter.visit('side_search_clause', 9+6*words)
                has_left,has_right = scope & left,scope & right
                if has_left and has_right:
                    continue
                free = scope & ~(left|right)
                if not free:
                    break
                length = free.bit_count()
                if length==1 and (has_left or has_right):
                    if has_left:
                        right |= free
                    else:
                        left |= free
                    meter.visit('side_search_unit')
                elif length<shortest:
                    shortest,pivot = length,free & -free
            else:
                if before != left | right:
                    continue
                if not pivot:
                    # Unmentioned/free bits may be put on either side.
                    left |= hubs & ~(left|right)
                    return left,right
                stack.append((left | pivot,right))
                stack.append((left,right | pivot))
            break
    return None


def shrink_side(graph, outside, side, other, meter):
    """Move contacts to the opposite side while preserving its degree-two bound."""
    words = (len(graph)+63)//64
    saturated = 0
    for v in base.indices(other):
        meter.visit('tighten_index_degrees', 5+3*words)
        if (graph[v] & (outside|other)).bit_count()==2:
            saturated |= 1 << v
    for v in base.indices(side):
        adjacent = graph[v] & other
        degree = (graph[v] & (outside|other)).bit_count()
        meter.visit('tighten_move_contact', 9+5*words)
        if degree>2 or adjacent & saturated:
            continue
        bit = 1 << v
        side ^= bit
        other |= bit
        for u in base.indices(adjacent):
            meter.visit('tighten_update_degrees', 5+3*words)
            if (graph[u] & (outside|other)).bit_count()==2:
                saturated |= 1 << u
        if degree==2:
            saturated |= bit
    return side


def tighten_sides(graph, live, left, right, meter):
    hubs = left | right
    outside = live ^ hubs
    small_left = shrink_side(graph,outside,left,right,meter)
    small_right = shrink_side(graph,outside,right,left,meter)
    if small_left.bit_count() <= small_right.bit_count():
        return small_left,hubs ^ small_left
    return hubs ^ small_right,small_right


def partition_pack(graph, live, left, right, meter):
    """Seat rows in each omission or mixed biclique, reusing the degree-two path solver."""
    pack = cut.pack_paths
    best = max((pack(graph,live ^ side,meter) for side in (left,right)),key=int.bit_count)
    outside = live ^ (left | right)
    for allowed_left,allowed_right in previous.maximal_bicliques(graph,left,right,meter):
        meter.visit('side_packing_biclique')
        candidate = pack(graph,outside | allowed_left | allowed_right,meter)
        if candidate.bit_count()>best.bit_count():
            best = candidate
    return best


def component_pack(graph, live, hubs, meter):
    """Occupied contacts must be in a single connected component of the permission graph."""
    words = (len(graph)+63)//64
    outside = live ^ hubs
    unseen = hubs
    groups = []
    while unseen:
        frontier = unseen & -unseen
        group = 0
        unseen ^= frontier
        while frontier:
            bit = frontier & -frontier
            new = unseen & ~graph[bit.bit_length()-1]
            group |= bit
            unseen ^= new
            frontier = (frontier ^ bit) | new
            meter.visit('contact_permission_walk', 9+6*words)
        groups.append(group)
    if len(groups)<2:
        return None
    best = 0
    for group in groups:
        residual = outside | group
        if crossing.branching(graph,residual,meter):
            return None
        pack = cut.pack_paths(graph,residual,meter)
        if pack.bit_count()>best.bit_count():
            best = pack
    meter.visit('contact_component_alternatives',len(groups))
    return best,[list(base.indices(g)) for g in groups]


def evidence_words(proof):
    if isinstance(proof,dict) and proof.get('format')==FORMAT:
        return (8+base.prior.source_size(proof['matrix'])
                +sum(5+len(a)+len(b) for _,a,b in proof['crossings'])
                +sum(5+sum(2+len(g) for g in groups) for _,groups in proof['components']))
    return previous.evidence_words(proof)


def check_components(source, proof, meter):
    """Verify group exclusions and residual upper bounds directly against the signed matrix."""
    if (set(proof)!={'format','matrix','components','crossings'} or type(proof['components']) is not list
            or not proof['components'] or type(proof['crossings']) is not list):
        raise ValueError('Invalid component deficit')
    columns = crossing.source_columns(source,proof['matrix'],meter)
    height = len(proof['matrix'])
    words = (height+63)//64
    meter.reserve((15+4*words)*height+6*len(columns))
    plans = {}
    for kind,width in (('components',2),('crossings',3)):
        for entry in proof[kind]:
            if type(entry) is not list or len(entry)!=width:
                raise ValueError('Invalid component plan')
            j = entry[0]
            if type(j) is not int or not 0<=j<len(columns) or j in plans:
                raise ValueError('Invalid or repeated plan column')
            groups = entry[1] if kind=='components' else entry[1:]
            if type(groups) is not list or len(groups)<2:
                raise ValueError('Expected distinct contact groups')
            masks,covered = [],0
            for group in groups:
                meter.reserve(2+words)
                mask = crossing.read_mask(group,height)
                if not mask or mask & covered:
                    raise ValueError('Empty or overlapping contact groups')
                covered |= mask
                masks.append(mask)
            plans[j] = kind,masks,covered
    total = 0
    for j,graph in enumerate(columns):
        live = sum(1 << i for i,adj in enumerate(graph) if adj.bit_count()!=height-1)
        meter.visit('verify_component_support', (5+3*words)*height)
        if j not in plans:
            bound = crossing.path_bound(graph,live,meter)
        else:
            kind,masks,covered = plans[j]
            if covered & ~live:
                raise ValueError('Submitted contact outside sharing support')
            if kind=='crossings':
                bound = previous.mixed_bound(graph,live,*masks,meter)
            else:
                bound = 0
                for group in masks:
                    others = covered ^ group
                    for v in base.indices(group):
                        meter.visit('verify_exclusive_contact_groups', 4+3*words)
                        if others & ~graph[v]:
                            raise ValueError('Contacts in different groups may share')
                    bound = max(bound,crossing.path_bound(graph,(live ^ covered) | group,meter))
        total += max(1,bound)
    if total>=height:
        raise ValueError('No strict component capacity deficit')
    return total


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof,dict) and proof.get('format')==FORMAT:
        with matching.cells.workspace(meter):
            check_components(source,proof,meter)
        return 'unsat'
    return previous.check(source,proof,meter,depth)


def reduced_evidence(matrix, graphs, supports, source, meter, tighten=True, factor=True):
    height,width = len(matrix),len(graphs)
    words = (height+63)//64
    meter.reserve((15+3*words)*height+5*width)
    used = set()
    for rows in supports:
        meter.visit('side_private_rows', 1+len(rows))
        if not used.isdisjoint(rows):
            return None
        used.update(rows)
    placements,crossings,components = {},[],[]
    capacity = width
    for j,rows in enumerate(supports):
        if not rows:
            continue
        graph = graphs[j]
        live = sum(1 << r for r in rows)
        hubs = crossing.branching(graph,live,meter)
        factored = component_pack(graph,live,hubs,meter) if hubs and factor else None
        if factored is not None:
            packed,groups = factored
            components.append([j,groups])
        elif hubs:
            with matching.cells.workspace(meter):
                if seven_excluded_contacts(graph,hubs,meter):
                    meter.visit('seven_contact_clique')
                    meter.visit('infeasible_side_instance')
                    return None
                scopes = side_constraints(graph,live,hubs,meter)
                if scopes is None:
                    meter.visit('infeasible_side_instance')
                    return None
                meter.visit('side_variables',hubs.bit_count())
                meter.visit('side_clause_pairs',len(scopes))
                sides = solve_sides(scopes,hubs,meter)
                if sides is None:
                    meter.visit('infeasible_side_instance')
                    return None
                left,right = sides
                if tighten:
                    left,right = tighten_sides(graph,live,left,right,meter)
                # Independently validate the handles to the path solver before packing.
                if (not left or not right or crossing.branching(graph,live ^ left,meter)
                        or crossing.branching(graph,live ^ right,meter)):
                    raise AssertionError('Reduced side model violates a residual degree bound')
                packed = partition_pack(graph,live,left,right,meter)
            crossings.append([j,list(base.indices(left)),list(base.indices(right))])
        else:
            packed = cut.pack_paths(graph,live,meter)
        seats = list(base.indices(packed))
        capacity += len(seats)-1
        for v in seats[1:]:
            placements[seats[0],v] = j
    if not crossings and not components:
        return None
    if capacity>=height:
        mode = 'component-side-model' if components else 'side-sat-model'
        return mode,base.pairs.source_model(matrix,placements,source,meter)
    if components:
        return 'component-side-deficit',dict(format=FORMAT,matrix=matrix,crossings=crossings,components=components)
    return 'side-sat-deficit',dict(format=previous.FORMAT,matrix=matrix,crossings=crossings)


def propose(source, meter, depth=matching.DEPTH, *, tighten=True, factor=True):
    mode, proof = None, None
    with matching.cells.workspace(meter):
        found = base.layout(source,meter)
        if found is not None:
            matrix,graphs,supports,legacy = found
            with matching.cells.workspace(meter):
                relaxed,rings = cycles.detach(graphs,supports,meter)
                result = base.factored_evidence(matrix,relaxed,supports,source,meter)
                if result is not None:
                    mode,proof = result
                    if rings and mode == 'factored-private-model':
                        cycles.restore_model(matrix,rings,proof,meter)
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
                    result = previous.matching_evidence(matrix,graphs,supports,source,meter)
                if result is not None:
                    mode,proof = result
            if proof is None:
                with matching.cells.workspace(meter):
                    result = reduced_evidence(matrix,graphs,supports,source,meter,tighten,factor)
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
