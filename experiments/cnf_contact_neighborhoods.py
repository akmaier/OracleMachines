"""Cover private-column placements by neighborhoods of permitted contact pairs."""
from experiments import cnf_contact_side_sat as previous

base, matching = previous.base, previous.matching
crossing, cut = previous.crossing, previous.cut
FORMAT = 'cnf-private-contact-neighborhoods-v1'


def path_domain(graph, outside, contacts, meter):
    """Only original contacts could have degree above two in this induced graph."""
    live = outside | contacts
    words = (len(graph)+63)//64
    for v in base.indices(contacts):
        meter.visit('screen_neighborhood_degree',5+3*words)
        if (live & graph[v]).bit_count()>2:
            return False
    return True


def connected_masks(adjacency, vertices, meter, counter):
    words = (len(adjacency)+63)//64
    while vertices:
        frontier = vertices & -vertices
        vertices ^= frontier
        component = 0
        while frontier:
            bit = frontier & -frontier
            neighbors = vertices & adjacency[bit.bit_length()-1]
            component |= bit
            vertices ^= neighbors
            frontier = (frontier ^ bit) | neighbors
            meter.visit(counter,9+6*words)
        yield component


def pair_domains(graph, live, hubs, meter):
    """Cover singletons and cliques through each edge, splitting common partners if needed."""
    words = (len(graph)+63)//64
    outside = live ^ hubs
    domains = set()

    def retain(mask):
        if mask not in domains:
            meter.reserve(6+2*words)
            domains.add(mask)

    permitted = [0]*len(graph)
    meter.reserve((6+2*words)*len(graph))
    for a in base.indices(hubs):
        bit = 1 << a
        permitted[a] = hubs & ~graph[a] & ~bit
        meter.visit('index_contact_partners',5+3*words)
        if not permitted[a]:
            if not path_domain(graph,outside,bit,meter):
                return None
            retain(bit)

    while True:
        meter.visit('contact_pair_round')
        meter.visit('scan_deferred_rows',len(graph)+(4+words)*hubs.bit_count())
        pending = [0]*len(graph)
        deferred = settled = 0
        for a in base.indices(hubs):
            for b in base.indices(permitted[a] & ((1 << a)-1)):
                meter.visit('permitted_contact_pair')
                pair = (1 << a) | (1 << b)
                common = permitted[a] & permitted[b]
                domain = pair | common
                meter.visit('form_common_neighborhood',8+5*words)
                if domain in domains or path_domain(graph,outside,domain,meter):
                    retain(domain)
                    settled += 1
                    continue
                pieces = []
                for component in connected_masks(permitted,common,meter,'split_common_permissions'):
                    piece = pair | component
                    if piece==domain or not path_domain(graph,outside,piece,meter):
                        break
                    pieces.append(piece)
                else:
                    if pieces:
                        for piece in pieces:
                            retain(piece)
                        meter.visit('split_pair_neighborhood')
                        settled += 1
                        continue
                pending[a] |= 1 << b
                pending[b] |= 1 << a
                deferred += 1
        meter.visit('deferred_contact_pair',deferred)
        if not deferred:
            break
        if not settled:
            meter.visit('stalled_contact_cover')
            return None
        # Every still-uncovered clique uses only deferred edges.
        permitted = pending
    meter.visit('distinct_pair_domains',len(domains))
    return domains


def consolidate(graph, outside, domains, meter, merge=True):
    """Let one path packing cover multiple domains whenever their union still fits."""
    words = (len(graph)+63)//64
    bags = []
    meter.visit('order_pair_domains',len(domains)*(words+4+len(domains).bit_length()))
    for domain in sorted(domains,key=lambda m:(-m.bit_count(),m)):
        target = None
        best_overlap = -1
        for i,bag in enumerate(bags):
            meter.visit('compare_contact_domains',6+4*words)
            if not domain & ~bag:
                break
            overlap = (bag & domain).bit_count()
            if merge and overlap>best_overlap and path_domain(graph,outside,bag | domain,meter):
                best_overlap,target = overlap,i
        else:
            if target is None:
                bags.append(domain)
            else:
                bags[target] |= domain
                meter.visit('merged_contact_domains')
    return bags


def pack_column(graph, live, hubs, meter, merge, factor):
    parts = connected_masks(graph,live,meter,'factor_contact_exclusions') if factor else [live]
    chosen,plans = 0,[]
    for part in parts:
        contacts = hubs & part
        if contacts:
            with matching.cells.workspace(meter):
                domains = pair_domains(graph,part,contacts,meter)
                if domains is None:
                    return None
                outside = part ^ contacts
                bags = consolidate(graph,outside,domains,meter,merge)
                chosen |= max((cut.pack_paths(graph,outside | bag,meter) for bag in bags),key=int.bit_count)
                descriptor = [list(base.indices(bag)) for bag in bags]
                meter.visit('packed_contact_domains',len(bags))
        else:
            chosen |= cut.pack_paths(graph,part,meter)
            descriptor = []
        meter.reserve(6+part.bit_count()+sum(2+len(bag) for bag in descriptor))
        plans.append([list(base.indices(part)),descriptor])
    meter.visit('extra_exclusion_factors',len(plans)-1)
    return chosen,plans


def cover_evidence(matrix, graphs, supports, source, meter, merge=True, factor=True):
    height,width = len(matrix),len(graphs)
    words = (height+63)//64
    used,capacity = 0,width
    plans,placements = [],{}
    meter.reserve((18+4*words)*height+5*width)
    for j,rows in enumerate(supports):
        if not rows:
            continue
        graph = graphs[j]
        live = sum(1 << v for v in rows)
        meter.visit('private_neighborhood_rows',(3+words)*len(rows))
        if used & live:
            return None
        used |= live
        hubs = crossing.branching(graph,live,meter)
        if hubs:
            result = pack_column(graph,live,hubs,meter,merge,factor)
            if result is None:
                return None
            best,parts = result
            plans.append([j,parts])
        else:
            best = cut.pack_paths(graph,live,meter)
        seats = list(base.indices(best))
        capacity += len(seats)-1
        for v in seats[1:]:
            placements[seats[0],v] = j
    if not plans:
        return None
    if capacity>=height:
        return 'contact-neighborhood-model',base.pairs.source_model(matrix,placements,source,meter)
    return 'contact-neighborhood-deficit',dict(format=FORMAT,matrix=matrix,covers=plans)


def evidence_words(proof):
    if isinstance(proof,dict) and proof.get('format')==FORMAT:
        return (8+base.prior.source_size(proof['matrix'])
                +sum(5+sum(5+len(rows)+sum(2+len(bag) for bag in bags)
                           for rows,bags in parts) for _,parts in proof['covers']))
    return previous.evidence_words(proof)


def common_covered(edges, common, choices, membership, words, bag_words, meter):
    """Intersect the possible owners over each connected set of remaining partners."""
    while common:
        seed = common & -common
        stack = [seed.bit_length()-1]
        common ^= seed
        owners = choices
        while stack:
            v = stack.pop()
            owners &= membership[v]
            meter.visit('verify_common_component',10+6*words+bag_words)
            if not owners:
                return False
            neighbors = common & edges[v]
            stack.extend(base.indices(neighbors))
            common ^= neighbors
            meter.visit('verify_partner_walk',1+neighbors.bit_count())
    return True


def cover_bound(graph, live, submitted, meter):
    height = len(graph)
    words = (height+63)//64
    hubs = crossing.branching(graph,live,meter)
    if type(submitted) is not list or not submitted or not hubs:
        raise ValueError('Missing contact cover')
    meter.reserve((8+words)*len(submitted)+height*(2+(len(submitted)+63)//64))
    masks = []
    membership = [0]*height
    best = 0
    for i,bag in enumerate(submitted):
        mask = crossing.read_mask(bag,height)
        if not mask or mask & ~hubs:
            raise ValueError('Invalid contact domain')
        for v in bag:
            membership[v] |= 1 << i
        meter.visit('bind_contact_domain',(5+words+(len(submitted)+63)//64)*len(bag))
        masks.append(mask)
        best = max(best,crossing.path_bound(graph,(live ^ hubs) | mask,meter))

    # Remove each verified edge immediately. Any clique still needing a bound
    # uses only edges still present. A pass without progress rejects the cover.
    remaining_edges = [0]*height
    bag_words = (len(masks)+63)//64
    for a in base.indices(hubs):
        if not membership[a]:
            raise ValueError('Uncovered single contact')
        remaining_edges[a] = hubs & ~graph[a] & ~(1 << a)
        meter.visit('verify_contact_partners',5+3*words)
    while True:
        deferred = settled = 0
        meter.visit('scan_remaining_edges',(4+words)*hubs.bit_count())
        for a in base.indices(hubs):
            for b in base.indices(remaining_edges[a] & ((1 << a)-1)):
                choices = membership[a] & membership[b]
                if not choices:
                    raise ValueError('Uncovered permitted pair')
                common = remaining_edges[a] & remaining_edges[b]
                for i in base.indices(choices):
                    meter.visit('verify_pair_domain',8+5*words+bag_words)
                    if not common & ~masks[i]:
                        break
                else:
                    if not common_covered(remaining_edges,common,choices,membership,words,bag_words,meter):
                        deferred += 1
                        continue
                remaining_edges[a] ^= 1 << b
                remaining_edges[b] ^= 1 << a
                settled += 1
        if not deferred:
            break
        if not settled:
            raise ValueError('Uncovered common-partner component')
    return best


def factor_bound(graph, live, parts, meter):
    if type(parts) is not list or not parts:
        raise ValueError('Missing exclusion factors')
    seen,total = 0,0
    words = (len(graph)+63)//64
    for part in parts:
        if type(part) is not list or len(part)!=2 or type(part[1]) is not list:
            raise ValueError('Invalid exclusion factor')
        rows,bags = part
        mask = crossing.read_mask(rows,len(graph))
        if not mask or mask & (seen | ~live):
            raise ValueError('Overlapping or invalid exclusion factors')
        for v in rows:
            meter.visit('verify_exclusion_factor',5+3*words)
            if graph[v] & (live ^ mask):
                raise ValueError('Exclusion between submitted factors')
        seen |= mask
        with matching.cells.workspace(meter):
            total += cover_bound(graph,mask,bags,meter) if bags else crossing.path_bound(graph,mask,meter)
    if seen!=live:
        raise ValueError('Incomplete exclusion factor partition')
    return total


def check_bound(source, proof, meter):
    if set(proof)!={'format','matrix','covers'} or type(proof['covers']) is not list or not proof['covers']:
        raise ValueError('Invalid neighborhood deficit')
    columns = crossing.source_columns(source,proof['matrix'],meter)
    height = len(proof['matrix'])
    words = (height+63)//64
    meter.reserve((15+4*words)*height+6*len(columns))
    plans = {}
    for entry in proof['covers']:
        if type(entry) is not list or len(entry)!=2:
            raise ValueError('Invalid contact column')
        j,bags = entry
        if type(j) is not int or not 0<=j<len(columns) or j in plans:
            raise ValueError('Invalid or repeated contact column')
        plans[j] = bags
    total = 0
    for j,graph in enumerate(columns):
        live = sum(1 << r for r,adj in enumerate(graph) if adj.bit_count()!=height-1)
        meter.visit('verify_neighborhood_support',(5+3*words)*height)
        if j in plans:
            with matching.cells.workspace(meter):
                bound = factor_bound(graph,live,plans[j],meter)
        else:
            bound = crossing.path_bound(graph,live,meter)
        total += max(1,bound)
    if total>=height:
        raise ValueError('No strict neighborhood deficit')
    return total


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof,dict) and proof.get('format')==FORMAT:
        with matching.cells.workspace(meter):
            check_bound(source,proof,meter)
        return 'unsat'
    return previous.check(source,proof,meter,depth)


def propose(source, meter, depth=matching.DEPTH, *, merge=True, factor=True):
    mode, proof = None, None
    with matching.cells.workspace(meter):
        found = base.layout(source,meter)
        if found is not None:
            matrix,graphs,supports,legacy = found
            with matching.cells.workspace(meter):
                relaxed,rings = previous.cycles.detach(graphs,supports,meter)
                result = base.factored_evidence(matrix,relaxed,supports,source,meter)
                if result is not None:
                    mode,proof = result
                    if rings and mode == 'factored-private-model':
                        previous.cycles.restore_model(matrix,rings,proof,meter)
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
                    result = cover_evidence(matrix,graphs,supports,source,meter,merge,factor)
                if result is not None:
                    mode,proof = result
            if proof is None:
                with matching.cells.workspace(meter):
                    result = previous.previous.matching_evidence(matrix,graphs,supports,source,meter)
                if result is not None:
                    mode,proof = result
            if proof is None:
                with matching.cells.workspace(meter):
                    result = previous.reduced_evidence(matrix,graphs,supports,source,meter)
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
