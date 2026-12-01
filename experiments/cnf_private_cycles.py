"""Pack odd cycles and bipartite pieces of private-column exclusion graphs."""
from itertools import combinations

from experiments import cnf_private_columns as previous

matching, pairs, split = previous.matching, previous.pairs, previous.split
components, prior = previous.components, previous.pairs.prior
indices = previous.previous.tree.indices
FORMAT = 'cnf-capacity-with-odd-rings-v1'


def layout(source, meter):
    """Bind signed choices and their actual exclusion masks before expanding permitted pairs."""
    demands, shortened = set(), []
    width = None
    for raw in source:
        meter.visit('scan_demands')
        if len(raw) == 2:
            continue
        meter.visit('normalize_demand', (4 + len(raw).bit_length()) * len(raw))
        if any(type(v) is not int or v == 0 for v in raw):
            raise ValueError('Invalid literal')
        with prior.cut.scratch(meter, 4 * len(raw) + 2):
            items = set(raw)
            if any(-v in items for v in items):
                continue
            row = tuple(sorted(items))
            if len(row) < 2:
                return None
            if len(row) == 2:
                shortened.append(row)
                meter.reserve(3)
                continue
            if width is None:
                width = len(row)
            if len(row) != width:
                return None
            if row not in demands:
                demands.add(row)
                meter.reserve(3 + width)
    height = len(demands)
    if height < 3:
        return None
    count, words = height * width, (height + 63) // 64
    meter.reserve((15 + words) * count + 4 * height)
    meter.visit('index_demands', count * (3 + height.bit_length()))
    literals = [v for row in sorted(demands) for v in row]
    if len({abs(v) for v in literals}) != count:
        return None
    positions = {v: i for i, v in enumerate(literals)}
    parent = list(range(count))
    masks = [0] * count

    def root(i):
        while parent[i] != i:
            meter.visit('union_walk', 3)
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def exclude(x, y):
        meter.visit('index_exclusion', 8 + 4 * words)
        if type(x) is not int or type(y) is not int or not x or not y:
            raise ValueError('Invalid literal')
        if x == -y:
            return True
        a, b = positions.get(-x), positions.get(-y)
        if a is None or b is None or a // width == b // width:
            return False
        masks[a] |= 1 << (b // width)
        masks[b] |= 1 << (a // width)
        parent[root(a)] = root(b)
        return True

    for raw in source:
        if len(raw) == 2 and not exclude(*raw):
            return None
    for pair in shortened:
        if not exclude(*pair):
            return None

    columns = {}
    for i in range(count):
        columns.setdefault(root(i), []).append(i)
    ordered = list(columns.values())
    disconnected = len(ordered) != width
    if disconnected:
        # After recovering w-1 spanning columns, the remaining cell in
        # each demand belongs to the last column even when it is disconnected.
        full = [col for col in ordered if len(col) == height]
        if len(full) != width-1:
            return None
        meter.visit('recovered_private_column')
        rest = sorted(i for col in ordered if len(col) != height for i in col)
        if len(rest) != height:
            return None
        meter.visit('recover_disconnected_column', count + height * (1 + height.bit_length()))
        ordered = full + [rest]

    unusual = active = 0
    nonstar = False
    supports = []
    for col in ordered:
        meter.visit('column_degrees', height * (5 + words))
        if len(col) != height or any(cell // width != i for i, cell in enumerate(col)):
            return None
        degrees = [height - 1 - masks[cell].bit_count() for cell in col]
        missing = sum(degrees) // 2
        unusual += missing > 1
        active += missing > 0
        nonstar |= max(degrees) < missing
        supports.append([i for i, degree in enumerate(degrees) if degree])
    legacy = not disconnected and unusual > 2 and nonstar
    if not legacy and not (active == 1 and nonstar):
        return None
    if legacy:
        first = ordered[0]
        meter.visit('compare_columns', count * (1 + words))
        if all(all(masks[a] == masks[b] for a, b in zip(first, col)) for col in ordered[1:]):
            return None
    matrix = [[literals[cell] for cell in row] for row in zip(*ordered)]
    graphs = [[masks[cell] for cell in col] for col in ordered]
    meter.reserve(count + sum(map(len, supports)))
    meter.visit('bind_exclusion_masks', 2 * count)
    return matrix, graphs, supports, legacy


def permission_lists(graphs, meter):
    columns = []
    for col in graphs:
        edges = []
        words = (len(col)+63)//64
        for row, mask in enumerate(col):
            for other in indices(((1 << row)-1) & ~mask):
                meter.reserve(3)
                meter.visit('sharing_edge', 3+3*words)
                edges.append((other,row))
        columns.append(edges)
    return columns


def odd_ring(graph, connected, words, meter):
    """Follow both neighbors of a connected 2-regular graph in cyclic order."""
    if len(connected) % 2 == 0 or any(graph[i].bit_count()!=2 for i in connected):
        return None
    start = connected[0]
    prior_row, row = start, next(indices(graph[start]))
    ring = [start]
    while row != start:
        ring.append(row)
        meter.visit('walk_exclusion_cycle', 4 + words)
        prior_row, row = row, next(indices(graph[row] ^ (1 << prior_row)))
    return ring


def local_packing(rows, exclusions, meter):
    """Return a maximum independent set, exclusion classes and cyclic bounds."""
    live = sum(1 << r for r in rows)
    words = (len(exclusions)+63)//64
    meter.reserve((14+words)*len(rows))
    graph = {r: exclusions[r] & live for r in rows}
    packing, classes, rings = [], [], []
    while live:
        start = (live & -live).bit_length()-1
        todo = 1 << start
        live ^= todo
        connected = []
        while todo:
            bit = todo & -todo
            row = bit.bit_length()-1
            connected.append(row)
            adjacent = graph[row] & live
            live ^= adjacent
            todo = (todo ^ bit) | adjacent
            meter.visit('factor_exclusions', 7+5*words)
        if len(connected) <= 2:
            packing.append(start)
            classes.append(connected)
            continue
        ring = odd_ring(graph, connected, words, meter)
        if ring:
            rings.append(ring)
            packing.extend(ring[1::2])
            continue
        # The existing bipartite optimum only needs pairs from this component.
        with matching.cells.workspace(meter):
            size = len(connected)
            meter.visit('local_permission_pairs', (3+words)*size*(size-1)//2)
            allowed = []
            for a, b in combinations(connected, 2):
                if not graph[a] & (1 << b):
                    meter.reserve(3)
                    allowed.append((a, b))
            result = previous.private_optimum(connected, allowed, meter)
        if result is None:
            meter.visit('unsupported_private_component')
            return None
        chosen, bounds = result
        packing.extend(chosen)
        classes.extend(bounds)
    return packing, classes, rings


def factored_evidence(matrix, graphs, supports, source, meter):
    height, width = len(matrix), len(graphs)
    used = set()
    for rows in supports:
        meter.visit('test_private_support', 1+len(rows))
        if not used.isdisjoint(rows):
            return None
        used.update(rows)
    optima = {}
    capacity = width
    meter.reserve(20*height + 5*width)
    for j, rows in enumerate(supports):
        if not rows:
            continue
        with matching.cells.workspace(meter):
            result = local_packing(rows, graphs[j], meter)
        if result is None:
            return None
        optima[j] = result
        capacity += len(result[0])-1
        for ring in result[2]:
            meter.visit('certified_private_cycle')
            meter.visit('cycle_rows',len(ring))

    if capacity >= height:
        chosen = {}
        for j,(packing,_,_) in optima.items():
            for row in packing[1:]:
                chosen[packing[0],row] = j
        return 'factored-private-model', pairs.source_model(matrix,chosen,source,meter)

    size = height*width
    meter.reserve(6*size+8*(height+width))
    meter.visit('emit_private_capacity', (10+size.bit_length())*size)
    groups, cycles = [], []
    for j, col in enumerate(zip(*matrix)):
        if j not in optima:
            groups.append(sorted(col))
            continue
        _, classes, rings = optima[j]
        inside = set(supports[j])
        outside = [col[i] for i in range(height) if i not in inside]
        for group in classes:
            groups.append(sorted(outside + [col[i] for i in group]))
            outside = []
        for ring in rings:
            bags = [[col[i]] for i in ring]
            bags[0] = sorted(bags[0]+outside)
            cycles.append(bags)
            outside = []
    demands = [sorted(row) for row in matrix]
    if cycles:
        return 'private-cycle-deficit', dict(format=FORMAT, demands=demands, groups=groups, cycles=cycles)
    return 'private-column-deficit', dict(format=pairs.prior.capacity.FORMAT, demands=demands, groups=groups)


def inherited_evidence(matrix, columns, source, meter):
    """Run the previous connected-column portfolio on already bound permissions."""
    occupancy = previous.previous
    mode, proof = None, None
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
                result = occupancy.previous.singleton_evidence(matrix, columns, source, meter)
            else:
                result = occupancy.forced_saturated.saturated_evidence(matrix, columns, source, meter)
        if result is not None:
            mode, proof = result
    if proof is None:
        parts = components.components(columns, True, meter)
        private = parts and all(len(cols) == 1 for _, cols in parts)
        with matching.cells.workspace(meter):
            result = None
            if private:
                result = previous.private_evidence(matrix, columns, parts, source, meter)
            elif parts and height in (2*width-1, 2*width):
                result = occupancy.occupancy_evidence(matrix, columns, source, meter)
        if result is not None:
            mode, proof = result
        elif len(parts) > 1:
            mode, proof = occupancy.forced.previous.local_evidence(matrix, columns, parts, source, meter, True)
        else:
            mode, proof = occupancy.forced.previous.frontier.evidence(matrix, columns, source, meter, 'ordered', None)
    return mode, proof


def propose(source, meter, depth=matching.DEPTH):
    mode, proof = None, None
    with matching.cells.workspace(meter):
        found = layout(source, meter)
        if found is not None:
            matrix, graphs, supports, legacy = found
            with matching.cells.workspace(meter):
                result = factored_evidence(matrix, graphs, supports, source, meter)
            if result is not None:
                mode, proof = result
            elif legacy:
                columns = permission_lists(graphs, meter)
                mode, proof = inherited_evidence(matrix, columns, source, meter)
    if proof is None:
        return pairs.stars.propose(source, meter, depth)
    words = evidence_words(proof)
    meter.reserve(words)
    meter.visit('retain_evidence', words)
    return mode, proof


def evidence_words(proof):
    if isinstance(proof, dict) and proof.get('format') == FORMAT:
        return (8 + prior.source_size(proof['demands']) + prior.source_size(proof['groups'])
                + sum(2 + prior.source_size(bags) for bags in proof['cycles']))
    return previous.evidence_words(proof)


def canonical_literals(row):
    return (type(row) is list and bool(row)
            and all(type(v) is int and v != 0 for v in row) and row == sorted(set(row)))


def check_cycle_bound(source, proof, meter):
    """Check demand clauses, bag cliques and cyclic adjacency directly on the source."""
    if (type(source) not in (tuple, list) or type(proof) is not dict
            or set(proof) != {'format', 'demands', 'groups', 'cycles'}
            or any(type(proof[k]) is not list for k in ('demands', 'groups', 'cycles'))):
        raise ValueError('Malformed cycle capacity proof')
    groups, cycles = proof['groups'], proof['cycles']
    if not cycles or any(type(ring) is not list or len(ring) < 3 or len(ring) % 2 == 0 for ring in cycles):
        raise ValueError('Expected odd cycles of length at least three')
    if len(groups) + sum(len(ring)//2 for ring in cycles) >= len(proof['demands']):
        raise ValueError('No strict cycle capacity deficit')
    pending, vertices = set(), set()
    for demand in proof['demands']:
        if type(demand) is not list:
            raise ValueError('Malformed demand')
        meter.reserve(6*len(demand)+4)
        meter.visit('bind_core_demand', (4+len(demand).bit_length())*(1+len(demand)))
        if not canonical_literals(demand) or vertices.intersection(demand):
            raise ValueError('Malformed or overlapping demands')
        vertices.update(demand)
        pending.add(tuple(demand))
    address, missing = {}, []

    def bind(bags):
        if any(type(bag) is not list for bag in bags):
            raise ValueError('Malformed bag')
        n = sum(map(len, bags))
        words = (n+63)//64
        meter.reserve((10+words)*n+4)
        meter.visit('bind_cycle_block', (8+words+n.bit_length())*(n+len(bags)))
        block = len(missing)
        masks = []
        first = previous_bag = 0
        for i, bag in enumerate(bags):
            if not canonical_literals(bag):
                raise ValueError('Malformed bag')
            adjacent = previous_bag | (first if i == len(bags)-1 else 0)
            within = 0
            for literal in bag:
                if literal in address:
                    raise ValueError('Overlapping capacity bags')
                k = len(masks)
                masks.append(adjacent | within)
                address[literal] = block, k
                within |= 1 << k
            if i == 0:
                first = within
            previous_bag = within
        missing.append(masks)

    for group in groups:
        bind([group])
    for ring in cycles:
        bind(ring)
    if vertices != address.keys():
        raise ValueError('Capacity bags must partition demands')
    for raw in source:
        if type(raw) not in (tuple, list) or any(type(v) is not int or v == 0 for v in raw):
            raise ValueError('Malformed source clause')
        meter.visit('scan_core_source', 2+len(raw))
        if len(raw) != 2 or raw[0] == raw[1]:
            with prior.cut.scratch(meter, 4*len(raw)+2):
                meter.visit('normalize_core_clause', (4+len(raw).bit_length())*len(raw))
                items = set(raw)
                if any(-v in items for v in items):
                    continue
                key = tuple(sorted(items))
                pending.discard(key)
                if len(key) != 2:
                    continue
                x, y = key
        else:
            x, y = raw
            if x == -y:
                continue
            pending.discard((min(x,y), max(x,y)))
        a, b = address.get(-x), address.get(-y)
        if a is not None and b is not None and a[0] == b[0]:
            low, high = sorted((a[1], b[1]))
            meter.visit('bind_core_exclusion', 5+(high+63)//64)
            missing[a[0]][high] &= ~(1 << low)
    meter.visit('finish_core', len(vertices)+len(missing))
    if pending or any(any(masks) for masks in missing):
        raise ValueError('Missing source demand or exclusion')


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof, dict) and proof.get('format') == FORMAT:
        with matching.cells.workspace(meter):
            check_cycle_bound(source, proof, meter)
        return 'unsat'
    return previous.check(source, proof, meter, depth)


def decide(source, meter, depth=matching.DEPTH):
    mode, proof = propose(source, meter, depth)
    verdict = 'open' if proof is None else check(source, proof, meter, depth)
    return mode, matching.cells.Answer(verdict, proof)
