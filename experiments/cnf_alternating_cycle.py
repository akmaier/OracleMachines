"""Match the two possible demand pairings of a saturated residual even cycle."""
from experiments import cnf_forced_partners as forced

components, matching, pairs, split = forced.components, forced.matching, forced.pairs, forced.split
FORMAT = 'cnf-saturated-alternating-cycle-v1'


def residual_cycle(partners, live, meter):
    """Return a cyclic ordering only if the entire induced graph is one even cycle."""
    size = live.bit_count()
    if size < 4 or size % 2:
        return None
    words = (len(partners) + 63) // 64
    meter.reserve(2 * size + 4)
    start = (live & -live).bit_length() - 1
    current, remaining = start, live
    order = []
    while remaining & (1 << current):
        choices = partners[current] & live
        meter.visit('trace_residual_cycle', 9 + 5 * words)
        if choices.bit_count() != 2:
            return None
        if order:
            choices &= ~(1 << order[-1])
        order.append(current)
        remaining ^= 1 << current
        current = (choices & -choices).bit_length() - 1
    return order if not remaining and current == start else None


def alternating_pairs(order):
    size = len(order)
    return [[tuple(sorted((order[i], order[(i+1) % size]))) for i in range(parity, size, 2)]
            for parity in (0, 1)]


def solve_cycle(matrix, source, trace, cycle, domains, meter, reuse):
    """Extend the common matching independently with each alternating set of edges."""
    width = len(matrix[0])
    common = [tuple(sorted(pair)) for pair in trace]
    even, odd = alternating_pairs(cycle)
    types = common + even + odd
    offset = len(types)
    n = offset + width
    edge_count = sum(len(domains[p]) for p in types)
    meter.reserve(20*n + 4*edge_count + 16)
    meter.visit('cycle_matching_graph', 7*n + 4*edge_count)
    graph = matching.demand_graph(n, ((i, offset+j) for i,p in enumerate(types) for j in domains[p]))
    prefix = list(range(len(common)))

    def extend(mate, active, begin):
        for pos in range(begin, len(active)):
            meter.visit('cycle_augmentation')
            if not matching.augment(graph, mate, active[pos], meter):
                # Before this root all earlier roots have mates. A failed
                # augmentation makes that prefix deficient by exactly one.
                roots = active[:pos+1]
                bound = split.cover(graph, mate, roots, offset, meter)
                left = set(bound['pairs'])
                meter.visit('extract_cycle_hall', 4 * len(roots))
                return [index for index, root in enumerate(roots) if root not in left]
        return None

    seed = [-1] * n
    if reuse:
        hall = extend(seed, prefix, 0)
        if hall is not None:
            return 'forced-pair-shortage', dict(format=forced.FORMAT, matrix=matrix, trace=trace, hall=hall)
    deficits = []
    for start in (len(common), len(common) + len(even)):
        active = prefix + list(range(start, start + len(even)))
        mate = seed.copy()
        meter.visit('cycle_branch')
        meter.visit('copy_cycle_matching', n + len(active))
        hall = extend(mate, active, len(common) if reuse else 0)
        if hall is None:
            chosen = {types[i]: mate[i]-offset for i in active}
            return 'cycle-model', pairs.source_model(matrix, chosen, source, meter)
        if all(i < len(common) for i in hall):
            return 'forced-pair-shortage', dict(format=forced.FORMAT, matrix=matrix, trace=trace, hall=hall)
        deficits.append(hall)
    return 'cycle-shortage', dict(format=FORMAT, matrix=matrix, trace=trace, cycle=cycle, halls=deficits)


def saturated_evidence(matrix, columns, source, meter, reuse=True):
    height, width = len(matrix), len(columns)
    if height != 2 * width:
        return None
    graph = forced.sharing_graph(columns, height, meter)
    if graph is None:
        return None
    partners, domains = graph
    trace, stranded = forced.peel(partners, meter)
    if stranded is not None:
        return 'stranded-demand', dict(format=forced.FORMAT, matrix=matrix, trace=trace, stranded=stranded)
    if len(trace) < width:
        live = (1 << height) - 1
        for a, b in trace:
            live ^= (1 << a) | (1 << b)
        meter.visit('collect_cycle_residual', (3 + (height+63)//64) * (1 + len(trace)))
        cycle = residual_cycle(partners, live, meter)
        if cycle is not None:
            return solve_cycle(matrix, source, trace, cycle, domains, meter, reuse)
    if not trace:
        return None
    meter.visit('collect_forced_support', 6 * len(trace))
    required = {}
    for a, b in trace:
        pair = min(a, b), max(a, b)
        required[pair] = domains[pair]
    chosen, cover = pairs.match_resources(required, width, len(required), meter)
    if cover is not None:
        covered, _ = cover
        hall = [i for i, p in enumerate(required) if p not in covered]
        return 'forced-pair-shortage', dict(format=forced.FORMAT, matrix=matrix, trace=trace, hall=hall)
    if len(trace) == width:
        return 'forced-pair-model', pairs.source_model(matrix, chosen, source, meter)
    return None


def propose(source, meter, depth=matching.DEPTH, *, reuse=True):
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
                    result = saturated_evidence(matrix, columns, source, meter, reuse)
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


def evidence_words(proof):
    if not isinstance(proof, dict) or proof.get('format') != FORMAT:
        return forced.evidence_words(proof)
    return (16 + forced.previous.prior.source_size(proof['matrix']) + 4 * len(proof['trace'])
            + len(proof['cycle']) + sum(map(len, proof['halls'])))


def check_cycle(source, proof, meter):
    """Validate the two branch shortages against one scan of the original clauses."""
    if set(proof) != {'format', 'matrix', 'trace', 'cycle', 'halls'}:
        raise ValueError('Malformed cycle evidence')
    columns = forced.source_permissions(source, proof['matrix'], meter)
    height, width = len(proof['matrix']), len(columns)
    trace, cycle, halls = proof['trace'], proof['cycle'], proof['halls']
    if (type(trace) is not list or type(cycle) is not list or len(cycle) < 4 or len(cycle) % 2
            or 2 * len(trace) + len(cycle) != height or type(halls) is not list or len(halls) != 2):
        raise ValueError('Invalid cycle partition or missing branch')
    words = (height + 63) // 64
    # allowed[row] bounds all of its partners. An eliminated partner can
    # still be a neighbor of a later leaf. It cannot be used a second time.
    all_rows = (1 << height) - 1
    allowed = [all_rows] * height
    removed = 0
    meter.reserve((10 + 2 * words) * height)
    meter.visit('bind_cycle_partition', (8 + 5 * words) * height)
    for pair in trace:
        if type(pair) is not list or len(pair) != 2 or any(type(i) is not int or not 0 <= i < height for i in pair):
            raise ValueError('Invalid forced pair')
        a, b = pair
        bits = (1 << a) | (1 << b)
        if a == b or removed & bits:
            raise ValueError('Overlapping forced pairs')
        allowed[a] = removed | (1 << b)
        removed |= bits
    if (any(type(i) is not int or not 0 <= i < height or removed & (1 << i) for i in cycle)
            or len(set(cycle)) != len(cycle)):
        raise ValueError('Invalid residual demand order')
    for pos, row in enumerate(cycle):
        allowed[row] = removed | (1 << cycle[pos-1]) | (1 << cycle[(pos+1) % len(cycle)])

    for masks in columns:
        meter.visit('read_cycle_resource', (2 + words)*height)
        for b, edges in enumerate(masks):
            if edges & ~allowed[b]:
                raise ValueError('Additional partner in signed source')
            while edges:
                bit = edges & -edges
                edges ^= bit
                a = bit.bit_length() - 1
                if masks[a] & masks[b]:
                    raise ValueError('Resource permits triple occupancy')
                if not allowed[a] & (1 << b):
                    raise ValueError('Additional partner in signed source')
                meter.visit('check_cycle_permission', 7 + 4 * words)

    for branch, hall in zip(alternating_pairs(cycle), halls):
        selected = trace + branch
        if (type(hall) is not list or not hall or len(hall) > width
                or any(type(i) is not int or not 0 <= i < width for i in hall) or len(set(hall)) != len(hall)):
            raise ValueError('Invalid branch Hall subset')
        support = set()
        for i in hall:
            a, b = sorted(selected[i])
            support.update(j for j, masks in enumerate(columns) if masks[b] & (1 << a))
            meter.visit('check_cycle_hall', (3 + words) * width)
        if len(support) >= len(hall):
            raise ValueError('Branch has no certified resource shortage')


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof, dict) and proof.get('format') == FORMAT:
        with matching.cells.workspace(meter):
            check_cycle(source, proof, meter)
        return 'unsat'
    return forced.check(source, proof, meter, depth)


def decide(source, meter, depth=matching.DEPTH, *, reuse=True):
    mode, proof = propose(source, meter, depth, reuse=reuse)
    verdict = 'open' if proof is None else check(source, proof, meter, depth)
    return mode, matching.cells.Answer(verdict, proof)
