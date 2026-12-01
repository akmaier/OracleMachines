"""One unmatched demand as a virtual partner, with resource shortages shared across branches."""
from experiments import cnf_singleton_chord as previous

matching, pairs, split = previous.matching, previous.pairs, previous.split
components, forced, tree = previous.components, previous.forced, previous.tree
FORMAT = 'cnf-one-singleton-partner-pools-v1'


def component_masks(graph, meter, removed=0):
    words = (len(graph)+63)//64
    remaining = ((1 << len(graph))-1) & ~removed
    while remaining:
        frontier = remaining & -remaining
        component = 0
        while frontier:
            bit = frontier & -frontier
            row = bit.bit_length()-1
            component |= bit
            remaining ^= bit
            frontier = (frontier ^ bit) | (graph[row] & remaining)
            meter.visit('singleton_component_vertex', 4+5*words)
        yield component


def singleton_component(graph, meter):
    """Only the unique odd component can contain the unmatched demand."""
    odd = 0
    for component in component_masks(graph, meter):
        if component.bit_count() % 2:
            if odd:
                return 0
            odd = component
    return odd


def outside_graph(height, support, pool, meter):
    words = (height+63)//64
    meter.reserve((6+words)*height)
    neighbors = [0]*height
    for (a,b), mask in support.items():
        meter.visit('build_outside_partner_graph', 4+4*words)
        if mask & ~pool:
            neighbors[a] |= 1 << b
            neighbors[b] |= 1 << a
    return neighbors


def odd_shortage(graph, pool, removed, meter):
    odd = sum(component.bit_count() % 2 for component in component_masks(graph, meter, removed))
    # Each removed vertex can match into at most one remaining odd component.
    return odd - removed.bit_count() > 2*pool.bit_count()+1


def find_separator(height, support, pool, meter, separate):
    with matching.cells.workspace(meter):
        neighbors = outside_graph(height, support, pool, meter)
        if odd_shortage(neighbors, pool, 0, meter):
            return []
        if not separate:
            return None
        # Removing the common neighbor of multiple leaves exposes odd components.
        leaves_seen = removed = 0
        for mask in neighbors:
            meter.visit('find_leaf_centers', 3+3*((height+63)//64))
            if mask.bit_count() == 1:
                removed |= leaves_seen & mask
                leaves_seen |= mask
        if removed and odd_shortage(neighbors, pool, removed, meter):
            return list(tree.indices(removed))
    return None


def solve_partners(matrix, graph, domains, source, meter, reuse=True, learn=True, parity=True, separate=True):
    height, width = len(graph), len(matrix[0])
    words = (height+64)//64
    meter.reserve((28+6*words)*height + (7+words)*len(domains))
    eligible = singleton_component(graph, meter)
    proof = dict(format=FORMAT, matrix=matrix, pools=[])
    if not eligible:
        return 'singleton-component-parity', proof
    marker = 1 << height
    partners = [neighbors | (marker if eligible & (1 << i) else 0) for i,neighbors in enumerate(graph)]
    partners.append(eligible)
    support = {}
    for pair, cols in domains.items():
        meter.visit('index_partner_pool', (3+words)*(1+len(cols)))
        support[pair] = sum(1 << j for j in cols)
    pools = {}
    active = []

    def overloaded(pair):
        for mask, original in pools.items():
            meter.visit('test_partner_pool', 3+words)
            if support[pair] & ~mask:
                continue
            confined = []
            for selected in active:
                meter.visit('count_confined_pairs', 3+words)
                if not support[selected] & ~mask:
                    confined.append(selected)
            if len(confined) > mask.bit_count():
                meter.visit('reused_partner_pool')
                meter.visit('compare_pool_witness', 2*(len(confined)+len(original)))
                if not original.issubset(confined):
                    meter.visit('new_pairs_in_reused_pool')
                return True
        return False

    def remember(hall):
        mask = 0
        for slot in hall:
            mask |= support[active[slot]]
        meter.visit('learn_partner_pool', (4+words)*len(hall))
        if mask not in pools:
            meter.reserve(8+words+5*len(hall)+mask.bit_count())
            pools[mask] = frozenset(active[slot] for slot in hall)
            cols = list(tree.indices(mask))
            proof['pools'].append(cols)
            if parity:
                removed = find_separator(height, support, mask, meter, separate)
                if removed is not None:
                    meter.reserve(4+len(removed))
                    return dict(format=FORMAT, matrix=matrix, odd_pool=cols, removed=removed)
        return None

    def visit(live, owner, changes):
        if not live:
            chosen = {active[slot]: j for j, slot in enumerate(owner) if slot >= 0}
            return pairs.source_model(matrix, chosen, source, meter)
        meter.visit('select_singleton_partner', (5+3*words)*live.bit_count())
        row = min(tree.indices(live), key=lambda i: (partners[i] & live).bit_count())
        options = partners[row] & live
        remaining = live ^ (1 << row)
        for other in tree.indices(options):
            meter.visit('visit_singleton_branch')
            meter.visit('remove_partner_vertices', 4+3*words)
            child = remaining ^ (1 << other)
            if row == height or other == height:
                # The unmatched demand gets the column left over by the real pairs.
                model = visit(child, owner, changes)
                if model is not None:
                    return model
                continue
            pair = previous.edge(row, other)
            active.append(pair)
            if not learn or not overloaded(pair):
                rebuild = not reuse and options.bit_count() > 1
                child_owner, journal = owner, changes
                if rebuild:
                    meter.reserve(width)
                    meter.visit('rebuild_partner_seed', width)
                    child_owner, journal = [-1]*width, []
                    for i in range(len(active)-1):
                        if tree.augment(active,i,domains,child_owner,journal,meter) is not None:
                            raise AssertionError('Previously matched prefix has a shortage')
                mark = len(journal)
                hall = tree.augment(active,len(active)-1,domains,child_owner,journal,meter)
                if hall is None:
                    model = visit(child, child_owner, journal)
                    if model is not None:
                        return model
                else:
                    refutation = remember(hall)
                    if refutation is not None:
                        return refutation
                if rebuild:
                    meter.release(width + 3*len(journal))
                else:
                    tree.rollback(child_owner, journal, mark, meter)
            active.pop()
        return None

    answer = visit((marker << 1)-1, [-1]*width, [])
    if answer is not None:
        return ('singleton-odd-pool' if 'odd_pool' in answer else 'singleton-partner-model'), answer
    return 'singleton-partner-shortage', proof


def singleton_evidence(matrix, columns, source, meter, reuse=True, learn=True, parity=True, separate=True):
    if len(matrix) != 2*len(columns)-1:
        return None
    graph = forced.sharing_graph(columns, len(matrix), meter)
    if graph is None:
        return None
    partners, domains = graph
    cycle_rule = previous.previous
    parts = cycle_rule.paths_and_cycle(partners, meter)
    if parts is not None:
        paths, cycle = parts
        if not cycle:
            return cycle_rule.previous.solve_paths(matrix, paths, domains, source, meter)
        return cycle_rule.solve_cycle(matrix, paths, cycle, domains, source, meter)
    partition = previous.chord_partition(partners, meter)
    if partition is not None:
        return previous.solve_chord(matrix, *partition, domains, source, meter)
    return solve_partners(matrix, partners, domains, source, meter, reuse, learn, parity, separate)


def propose(source, meter, depth=matching.DEPTH, *, reuse=True, learn=True, parity=True, separate=True):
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
                        result = singleton_evidence(matrix, columns, source, meter, reuse, learn, parity, separate)
                    else:
                        result = previous.previous.previous.previous.saturated_evidence(matrix, columns, source, meter)
                if result is not None:
                    mode, proof = result
            if proof is None:
                parts = components.components(columns, True, meter)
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


def source_permissions(source, matrix, meter):
    """Stream signed demands and binary exclusions into lower triangular column masks."""
    if type(source) not in (tuple, list) or type(matrix) is not list or not matrix or type(matrix[0]) is not list:
        raise ValueError('Missing source or demand rows')
    height, width = len(matrix), len(matrix[0])
    if width < 3 or height != 2 * width - 1:
        raise ValueError('Exactly one singleton is required')
    words = (height + 63) // 64
    meter.reserve((16 + words) * height * width + 10 * height)
    meter.visit('index_saturated_rows', height * width * (5 + width.bit_length() + words))
    pending, positions = set(), {}
    for i, row in enumerate(matrix):
        if type(row) is not list or len(row) != width or any(type(v) is not int or v == 0 for v in row):
            raise ValueError('Invalid signed demand')
        pending.add(tuple(sorted(row)))
        for j, literal in enumerate(row):
            positions[-literal] = j, i
    if len({abs(v) for v in positions}) != height * width:
        raise ValueError('Repeated demand variable')
    columns = [[(1 << i) - 1 for i in range(height)] for _ in range(width)]
    for raw in source:
        if type(raw) not in (tuple, list) or any(type(v) is not int or v == 0 for v in raw):
            raise ValueError('Invalid source clause')
        meter.visit('scan_forced_source', 2 + len(raw))
        if len(raw) != 2:
            with tree.scratch(meter, 4 * len(raw) + 2):
                meter.visit('normalize_forced_clause', (4 + len(raw).bit_length()) * len(raw))
                items = set(raw)
                if len(items) != 2:
                    pending.discard(tuple(sorted(items)))
                    continue
                x, y = items
        else:
            x, y = raw
        left, right = positions.get(x), positions.get(y)
        if left is not None and right is not None and left[0] == right[0]:
            a, b = sorted((left[1], right[1]))
            columns[left[0]][b] &= ~(1 << a)
            meter.visit('bind_saturated_exclusion', 4 + words)
    if pending:
        raise ValueError('Missing source demand')
    return columns


def evidence_words(proof):
    if not isinstance(proof, dict) or proof.get('format') != FORMAT:
        return previous.evidence_words(proof)
    pools = [proof['odd_pool']] if 'odd_pool' in proof else proof['pools']
    return 16 + forced.previous.prior.source_size(proof['matrix']) + len(proof.get('removed', ())) + sum(4+len(pool) for pool in pools)


def check_pools(source, proof, meter):
    """Check all singleton locations and real partner choices against the submitted column pools."""
    field = 'odd_pool' if 'odd_pool' in proof else 'pools'
    keys = {'format', 'matrix', field}
    if field == 'odd_pool':
        keys.add('removed')
    if set(proof) != keys or type(proof[field]) is not list:
        raise ValueError('Malformed singleton partner proof')
    columns = source_permissions(source, proof['matrix'], meter)
    width, height = len(columns), len(proof['matrix'])
    words = (height+63)//64
    meter.reserve((20+5*words)*height)
    graph, support = [0]*height, {}
    for j, col in enumerate(columns):
        meter.visit('verify_partner_column', (2+words)*height)
        for b, mask in enumerate(col):
            graph[b] |= mask
            for a in tree.indices(mask):
                if col[a] & mask:
                    raise ValueError('A resource permits triple occupancy')
                graph[a] |= 1 << b
                if (a,b) not in support:
                    meter.reserve(6+words)
                support[a,b] = support.get((a,b),0) | (1 << j)
                meter.visit('verify_partner_support', 8+5*words)

    pools = []
    for cols in ([proof[field]] if field == 'odd_pool' else proof[field]):
        if (type(cols) is not list or not 0 < len(cols) < width
                or any(type(j) is not int or not 0 <= j < width for j in cols)
                or len(set(cols)) != len(cols)):
            raise ValueError('Malformed resource pool')
        pools.append(sum(1 << j for j in cols))
        meter.reserve(6+words)
        meter.visit('read_partner_pool', (4+words)*len(cols))
    if field == 'odd_pool':
        rows = proof['removed']
        if (type(rows) is not list or len(rows) > height or any(type(i) is not int or not 0 <= i < height for i in rows)
                or len(rows) != len(set(rows))):
            raise ValueError('Invalid separator rows')
        meter.visit('bind_separator_rows', (3+words)*len(rows))
        removed = sum(1 << i for i in rows)
        neighbors = outside_graph(height, support, pools[0], meter)
        if not odd_shortage(neighbors, pools[0], removed, meter):
            raise ValueError('Too few odd components outside the pool')
        return
    capacity = [mask.bit_count() for mask in pools]
    counts = [0]*len(pools)
    confined = {}
    for pair, domain in support.items():
        meter.visit('verify_pool_containment', (4+words)*(1+len(pools)))
        ids = [i for i, mask in enumerate(pools) if not domain & ~mask]
        meter.reserve(5+len(ids))
        confined[pair] = ids

    def uncovered(live):
        if not live:
            return True
        meter.visit('verify_singleton_pivot', (5+3*words)*live.bit_count())
        row = min(tree.indices(live), key=lambda i: (graph[i] & live).bit_count())
        for other in tree.indices(graph[row] & live):
            ids = confined[previous.edge(row,other)]
            meter.visit('verify_singleton_option', 5+3*words+5*len(ids))
            if any(counts[i] == capacity[i] for i in ids):
                continue
            for i in ids:
                counts[i] += 1
            if uncovered(live ^ (1 << row) ^ (1 << other)):
                return True
            for i in ids:
                counts[i] -= 1
        return False

    live = (1 << height)-1
    eligible = singleton_component(graph, meter)
    for singleton in tree.indices(eligible):
        if uncovered(live ^ (1 << singleton)):
            raise ValueError('An uncovered singleton pairing remains')


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof, dict) and proof.get('format') == FORMAT:
        with matching.cells.workspace(meter):
            check_pools(source, proof, meter)
        return 'unsat'
    return previous.check(source, proof, meter, depth)


def decide(source, meter, depth=matching.DEPTH, *, reuse=True, learn=True, parity=True, separate=True):
    mode, proof = propose(source, meter, depth, reuse=reuse, learn=learn, parity=parity, separate=separate)
    verdict = 'open' if proof is None else check(source, proof, meter, depth)
    return mode, matching.cells.Answer(verdict, proof)
