"""At double occupancy, peel forced partners before matching pairs to resources."""
from collections import deque

from experiments import cnf_component_matching as previous

components, matching, pairs, split = previous.components, previous.matching, previous.pairs, previous.split
FORMAT = 'cnf-saturated-forced-partners-v1'


def sharing_graph(columns, height, meter):
    """Reject any resource permitting a triple. Index partners and supporting resources."""
    words = (height + 63) // 64
    partners = [0] * height
    domains = {}
    meter.reserve((4 + 2 * words) * height)
    for j, edges in enumerate(columns):
        neighbors = [0] * height
        meter.visit('index_forced_resource', height)
        for a, b in edges:
            meter.visit('test_sharing_triangle', 8 + 4 * words)
            if neighbors[a] & neighbors[b]:
                return None
            neighbors[a] |= 1 << b
            neighbors[b] |= 1 << a
            partners[a] |= 1 << b
            partners[b] |= 1 << a
            if (a, b) not in domains:
                meter.reserve(7)
                domains[a, b] = []
            domains[a, b].append(j)
            meter.reserve(1)
    return partners, domains


def peel(partners, meter):
    height = len(partners)
    words = (height + 63) // 64
    live = (1 << height) - 1
    queue = deque(i for i, mask in enumerate(partners) if mask.bit_count() <= 1)
    trace = []
    meter.reserve(10 * height + 4)
    meter.visit('initialize_leaf_queue', (2 + words) * height)
    while queue:
        a = queue.popleft()
        if not live & (1 << a):
            continue
        choices = partners[a] & live
        if not choices:
            return trace, a
        b = choices.bit_length() - 1
        trace.append([a, b])
        meter.visit('peel_pair', 8 + 6 * words)
        live &= ~((1 << a) | (1 << b))
        affected = partners[b] & live
        while affected:
            bit = affected & -affected
            affected ^= bit
            neighbor = bit.bit_length() - 1
            if (partners[neighbor] & live).bit_count() <= 1:
                queue.append(neighbor)
            meter.visit('update_leaf_degree', 5 + 4 * words)
    return trace, None


def forced_evidence(matrix, columns, source, meter):
    height, width = len(matrix), len(columns)
    if height != 2 * width:
        return None
    graph = sharing_graph(columns, height, meter)
    if graph is None:
        return None
    partners, domains = graph
    trace, stranded = peel(partners, meter)
    if stranded is not None:
        return 'stranded-demand', dict(format=FORMAT, matrix=matrix, trace=trace, stranded=stranded)
    if not trace:
        return None
    meter.visit('collect_forced_support', 6 * len(trace))
    forced = {}
    for a, b in trace:
        pair = (min(a, b), max(a, b))
        forced[pair] = domains[pair]
    chosen, cover = pairs.match_resources(forced, width, len(forced), meter)
    if cover is not None:
        covered, _ = cover
        hall = [i for i, p in enumerate(forced) if p not in covered]
        return 'forced-pair-shortage', dict(format=FORMAT, matrix=matrix, trace=trace, hall=hall)
    if len(forced) == width:
        return 'forced-pair-model', pairs.source_model(matrix, chosen, source, meter)
    return None


def propose(source, meter, depth=matching.DEPTH):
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
                    result = forced_evidence(matrix, columns, source, meter)
                if result is not None:
                    mode, proof = result
            if proof is None:
                parts = components.components(columns, True, meter)
                if len(parts) > 1:
                    mode, proof = previous.local_evidence(matrix, columns, parts, source, meter, True)
                else:
                    mode, proof = previous.frontier.evidence(matrix, columns, source, meter, 'ordered', None)
    if proof is None:
        return pairs.stars.propose(source, meter, depth)
    words = evidence_words(proof)
    meter.reserve(words)
    meter.visit('retain_evidence', words)
    return mode, proof


def evidence_words(proof):
    if not isinstance(proof, dict) or proof.get('format') != FORMAT:
        return previous.evidence_words(proof)
    return 12 + previous.prior.source_size(proof['matrix']) + 4 * len(proof['trace']) + len(proof.get('hall', ()))


def source_permissions(source, matrix, meter):
    """Stream signed demands and binary exclusions into lower triangular column masks."""
    if type(source) not in (tuple, list) or type(matrix) is not list or not matrix or type(matrix[0]) is not list:
        raise ValueError('Missing source or demand rows')
    height, width = len(matrix), len(matrix[0])
    if width < 3 or height != 2 * width:
        raise ValueError('Double occupancy is not forced')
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
            with previous.prior.cut.scratch(meter, 4 * len(raw) + 2):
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


def check_forced(source, proof, meter):
    keys = set(proof)
    fields = {'format', 'matrix', 'trace'}
    if keys not in (fields | {'stranded'}, fields | {'hall'}):
        raise ValueError('Malformed forced-pair evidence')
    columns = source_permissions(source, proof['matrix'], meter)
    height, width = len(proof['matrix']), len(columns)
    words = (height + 63) // 64
    partners = [0] * height
    meter.reserve((7 + words) * height)
    for masks in columns:
        meter.visit('read_resource_masks', height * (1 + words))
        for b, allowed in enumerate(masks):
            partners[b] |= allowed
            while allowed:
                bit = allowed & -allowed
                allowed ^= bit
                a = bit.bit_length() - 1
                # A triangle has one smallest vertex below both other endpoints.
                if masks[a] & masks[b]:
                    raise ValueError('Resource permits triple occupancy')
                partners[a] |= 1 << b
                meter.visit('check_sharing_triangle', 5 + 4 * words)
    live = (1 << height) - 1
    trace = proof['trace']
    if type(trace) is not list or len(trace) > width:
        raise ValueError('Invalid forced-pair trace')
    for pair in trace:
        if type(pair) is not list or len(pair) != 2 or any(type(i) is not int or not 0 <= i < height for i in pair):
            raise ValueError('Invalid demand index')
        leaf, partner = pair
        bits = (1 << leaf) | (1 << partner)
        if leaf == partner or bits & live != bits or partners[leaf] & live & ~(1 << partner):
            raise ValueError('Pair is not forced among remaining demands')
        live ^= bits
        meter.visit('check_forced_step', 6 + 4 * words)
    if 'stranded' in proof:
        row = proof['stranded']
        if type(row) is not int or not 0 <= row < height or not live & (1 << row) or partners[row] & live:
            raise ValueError('Demand can still find a partner')
        return
    hall = proof['hall']
    if (type(hall) is not list or not hall or len(hall) > len(trace)
            or any(type(i) is not int or not 0 <= i < len(trace) for i in hall) or len(set(hall)) != len(hall)):
        raise ValueError('Invalid Hall subset')
    support = set()
    for i in hall:
        a, b = sorted(trace[i])
        support.update(j for j, masks in enumerate(columns) if masks[b] & (1 << a))
        meter.visit('check_forced_support', (3 + words) * width)
    if len(support) >= len(hall):
        raise ValueError('Forced pairs have no certified resource shortage')


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof, dict) and proof.get('format') == FORMAT:
        with matching.cells.workspace(meter):
            check_forced(source, proof, meter)
        return 'unsat'
    return previous.check(source, proof, meter, depth)


def decide(source, meter, depth=matching.DEPTH):
    mode, proof = propose(source, meter, depth)
    verdict = 'open' if proof is None else check(source, proof, meter, depth)
    return mode, matching.cells.Answer(verdict, proof)
