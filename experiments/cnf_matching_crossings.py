"""Recover contact sides from a pivot and reuse path packings for mixed placements."""
from itertools import combinations

from experiments import cnf_crossing_contacts as previous

base, matching = previous.base, previous.matching
FORMAT = 'cnf-private-matching-crossings-v1'


def contact_splits(graph, live, hubs, meter):
    """A pivot with at most one permitted partner determines its side up to three edits."""
    words = (len(graph)+63)//64
    outside = live ^ hubs
    pivots = []
    for v in base.indices(hubs):
        neighbors = graph[v]
        slots = 2-(neighbors & outside).bit_count()
        if slots < 0:
            return
        excluded = neighbors & hubs
        permitted = hubs & ~neighbors & ~(1 << v)
        degree = excluded.bit_count()
        additions = 1 + (degree if slots else 0) + (degree*(degree-1)//2 if slots==2 else 0)
        pivots.append((additions*(1+permitted.bit_count()),v,slots,excluded,permitted))
    meter.visit('order_contact_pivots', (12+5*words+len(pivots).bit_length())*len(pivots))
    for _,v,slots,excluded,permitted in sorted(pivots):
        meter.visit('trial_contact_pivot')
        possible = list(base.indices(excluded))
        initial = permitted | (1 << v)
        for size in range(slots+1):
            for kept in combinations(possible,size):
                side = initial | sum(1 << r for r in kept)
                yield side,hubs ^ side
                for partner in base.indices(permitted):
                    side_without_partner = side ^ (1 << partner)
                    yield side_without_partner,hubs ^ side_without_partner


def star_options(graph, left, right, meter):
    """Return one forced pair per isolated permission and one center per nontrivial star."""
    words = (len(graph)+63)//64
    right_partners = {}
    seen = []
    pairs,centers = [],[]
    first_partners = {}
    for a in base.indices(left):
        partners = right & ~graph[a]
        meter.visit('index_mixed_permissions', (5+3*words)*(1+partners.bit_count()))
        if not partners:
            continue
        if partners.bit_count() >= 2:
            for prior in seen:
                meter.visit('screen_mixed_square', 3+2*words)
                if (prior & partners).bit_count() >= 2:
                    return None
            seen.append(partners)
            centers.append((a,left))
        else:
            first_partners[a] = partners.bit_length()-1
        for b in base.indices(partners):
            right_partners[b] = right_partners.get(b,0)+1
    for b,count in right_partners.items():
        if count >= 2:
            centers.append((b,right))
    for a,b in first_partners.items():
        if right_partners[b]==1:
            pairs.append((a,b))
    return pairs,centers


def maximal_bicliques(graph, left, right, meter):
    """Intersect permission neighborhoods, retaining each distinct nonempty right side once."""
    words = (len(graph)+63)//64
    neighborhoods = [(a,right & ~graph[a]) for a in base.indices(left)]
    common, known = [right],{right}
    for _,neighbors in neighborhoods:
        # Only the previous prefix's intersections need extending by this row.
        for i in range(len(common)):
            smaller = common[i] & neighbors
            meter.visit('intersect_contact_neighborhoods', 5+3*words)
            if smaller and smaller not in known:
                meter.reserve(5+2*words)
                common.append(smaller)
                known.add(smaller)
    for allowed in common:
        side = 0
        for a,neighbors in neighborhoods:
            meter.visit('complete_contact_biclique', 4+3*words)
            if not allowed & ~neighbors:
                side |= 1 << a
        if side:
            yield side,allowed


def discover_matching(graph, live, hubs, meter):
    words = (len(graph)+63)//64
    if hubs.bit_count()<4:
        return None
    for left,right in contact_splits(graph,live,hubs,meter):
        meter.visit('proposed_contact_split')
        meter.visit('screen_pivot_partition', 6+4*words)
        if min(left.bit_count(),right.bit_count())<2:
            continue
        # Only original hubs could still branch after removing the opposite side.
        for v in base.indices(hubs):
            omitted = right if left & (1 << v) else left
            meter.visit('screen_residual_hub', 6+4*words)
            if (graph[v] & live & ~omitted).bit_count()>2:
                break
        else:
            options = star_options(graph,left,right,meter)
            cache = {}

            def pack(rest):
                meter.visit('mixed_path_lookup', 3+words)
                if rest not in cache:
                    meter.reserve(4+2*words)
                    meter.visit('mixed_distinct_residual')
                    cache[rest] = previous.old.pack_paths(graph,rest,meter)
                return cache[rest]

            best = max((pack(live ^ side) for side in (left,right)),key=int.bit_count)
            if options is None:
                for allowed_left,allowed_right in maximal_bicliques(graph,left,right,meter):
                    meter.visit('mixed_biclique')
                    rest = (live ^ hubs) | allowed_left | allowed_right
                    candidate = pack(rest)
                    if candidate.bit_count()>best.bit_count():
                        best = candidate
            else:
                pairs,centers = options
                for a,b in pairs:
                    meter.visit('mixed_isolated_pair')
                    rest = live & ~(hubs | graph[a] | graph[b])
                    candidate = (1 << a) | (1 << b) | pack(rest)
                    if candidate.bit_count()>best.bit_count():
                        best = candidate
                for center,side in centers:
                    meter.visit('mixed_star_center')
                    rest = live & ~(side | graph[center])
                    candidate = (1 << center) | pack(rest)
                    if candidate.bit_count()>best.bit_count():
                        best = candidate
            meter.visit('accepted_matching_partition')
            return best,left,right
    return None


def matching_evidence(matrix, graphs, supports, source, meter):
    height, width = len(matrix),len(graphs)
    words = (height+63)//64
    meter.reserve((25+6*words)*height+5*width)
    used = set()
    for rows in supports:
        meter.visit('screen_matching_privacy', 1+len(rows))
        if not used.isdisjoint(rows):
            return None
        used.update(rows)
    placements, crossings = {},[]
    capacity = width
    for j,rows in enumerate(supports):
        if not rows:
            continue
        live = sum(1 << r for r in rows)
        graph = graphs[j]
        hubs = previous.branching(graph,live,meter)
        if hubs:
            with matching.cells.workspace(meter):
                result = discover_matching(graph,live,hubs,meter)
            if result is None:
                return None
            packed,left,right = result
            crossings.append([j,list(base.indices(left)),list(base.indices(right))])
        else:
            packed = previous.old.pack_paths(graph,live,meter)
        seats = list(base.indices(packed))
        capacity += len(seats)-1
        for v in seats[1:]:
            placements[seats[0],v] = j
    if not crossings:
        return None
    if capacity >= height:
        return 'matching-crossing-model',base.pairs.source_model(matrix,placements,source,meter)
    return 'matching-crossing-deficit',dict(format=FORMAT,matrix=matrix,crossings=crossings)


def biclique_bound(graph, live, left, right, meter):
    """Traverse intersections in the opposite orientation and verify each induced graph."""
    words = (len(graph)+63)//64
    stack, seen = [left],{left}
    while stack:
        allowed = stack.pop()
        opposite = 0
        for b in base.indices(right):
            smaller = allowed & ~graph[b]
            meter.visit('verify_contact_intersection', 6+4*words)
            if smaller==allowed:
                opposite |= 1 << b
            elif smaller and smaller not in seen:
                meter.reserve(5+2*words)
                seen.add(smaller)
                stack.append(smaller)
        if opposite:
            residual = (live & ~(left|right)) | allowed | opposite
            yield previous.path_bound(graph,residual,meter)


def mixed_bound(graph, live, left, right, meter):
    """Independently bound every mixed placement from the supplied contact sides."""
    words = (len(graph)+63)//64
    best = max(previous.path_bound(graph,live ^ side,meter) for side in (left,right))
    # A pair of left vertices cannot both be permitted with two right vertices.
    # Otherwise a mixed placement may have no unique contact on either side.
    for a,b in combinations(base.indices(left),2):
        meter.visit('verify_mixed_square', 6+4*words)
        if (right & ~(graph[a] | graph[b])).bit_count() >= 2:
            for bound in biclique_bound(graph,live,left,right,meter):
                best = max(best,bound)
            return best
    for own,other in ((left,right),(right,left)):
        for v in base.indices(own):
            permitted = other & ~graph[v]
            meter.visit('verify_mixed_center', 5+3*words)
            # All mixed sets with a single left contact are covered on the
            # first pass. The second pass covers those with two or more left.
            if not permitted or (own==right and permitted.bit_count()<2):
                continue
            rest = live & ~(own | graph[v])
            best = max(best,1+previous.path_bound(graph,rest,meter))
    return best


def check_bound(source, proof, meter):
    if set(proof)!={'format','matrix','crossings'} or type(proof['crossings']) is not list or not proof['crossings']:
        raise ValueError('Invalid mixed contact certificate')
    columns = previous.source_columns(source,proof['matrix'],meter)
    height = len(proof['matrix'])
    words = (height+63)//64
    meter.reserve((12+3*words)*height+5*len(columns))
    sides = {}
    for entry in proof['crossings']:
        if type(entry) is not list or len(entry)!=3:
            raise ValueError('Malformed crossing descriptor')
        j,a,b = entry
        if type(j) is not int or not 0 <= j < len(columns) or j in sides:
            raise ValueError('Invalid crossing column')
        left,right = previous.read_mask(a,height),previous.read_mask(b,height)
        if not left or not right or left & right:
            raise ValueError('Empty or overlapping contact sides')
        sides[j] = left,right
    total = 0
    for j,graph in enumerate(columns):
        live = sum(1 << i for i,neighbors in enumerate(graph) if neighbors.bit_count()!=height-1)
        meter.visit('verify_mixed_support', (5+3*words)*height)
        if j in sides:
            left,right = sides[j]
            if (left|right) & ~live:
                raise ValueError('Contacts outside sharing support')
            bound = mixed_bound(graph,live,left,right,meter)
        else:
            bound = previous.path_bound(graph,live,meter)
        total += max(1,bound)
    if total >= height:
        raise ValueError('No strict mixed capacity deficit')
    return total


def evidence_words(proof):
    if isinstance(proof,dict) and proof.get('format')==FORMAT:
        return 6+base.prior.source_size(proof['matrix'])+sum(5+len(a)+len(b) for _,a,b in proof['crossings'])
    return previous.evidence_words(proof)


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof,dict) and proof.get('format')==FORMAT:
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
                relaxed,rings = previous.old.previous.detach(graphs,supports,meter)
                result = base.factored_evidence(matrix,relaxed,supports,source,meter)
                if result is not None:
                    mode,proof = result
                    if rings and mode == 'factored-private-model':
                        previous.old.previous.restore_model(matrix,rings,proof,meter)
                        mode = 'contact-cycle-model'
                    elif rings:
                        mode = 'contact-cycle-deficit'
            if proof is None:
                with matching.cells.workspace(meter):
                    result = previous.crossing_evidence(matrix,graphs,supports,source,meter)
                if result is not None:
                    mode,proof = result
            if proof is None:
                with matching.cells.workspace(meter):
                    result = previous.old.cut_evidence(matrix,graphs,supports,source,meter)
                if result is not None:
                    mode,proof = result
            if proof is None:
                with matching.cells.workspace(meter):
                    result = matching_evidence(matrix,graphs,supports,source,meter)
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
