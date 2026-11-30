"""Match disjoint demand pairs to resources and compile deficits into capacity cores."""
from collections import deque

from experiments import cnf_resource_frontier as frontier

components = frontier.previous
stars = components.previous
matching, prior = frontier.matching, frontier.prior
evidence_words = frontier.evidence_words


def pair_domains(columns, height, meter):
    """Identify each pair once, declining when unequal pairs share a demand."""
    partner = [-1] * height
    domains = {}
    meter.reserve(height + 4)
    for j, column in enumerate(columns):
        for a, b in column:
            meter.visit('index_pair_type', 7)
            if partner[a] not in (-1, b) or partner[b] not in (-1, a):
                return None
            partner[a], partner[b] = b, a
            pair = a, b
            if pair not in domains:
                meter.reserve(7)
                domains[pair] = []
            meter.reserve(1)
            domains[pair].append(j)
    return domains


def match_resources(domains, width, needed, meter):
    """Return enough matches, or a vertex cover bounding every matching."""
    pairs = list(domains)
    offset = len(pairs)
    n = offset + width
    edge_count = sum(map(len, domains.values()))
    meter.reserve(12 * n + 4 * edge_count + 8)
    meter.visit('pair_resource_graph', 3 * n + 4 * edge_count)
    graph = [[] for _ in range(n)]
    for left, neighbors in enumerate(domains.values()):
        for j in neighbors:
            graph[left].append(offset + j)
            graph[offset + j].append(left)
    mate = [-1] * n
    size = 0
    for root in range(offset):
        if size >= needed:
            break
        if matching.augment(graph, mate, root, meter):
            size += 1
    if size >= needed:
        return {p: mate[i] - offset for i, p in enumerate(pairs) if mate[i] >= 0}, None

    # Alternating paths from every exposed left vertex give a minimum cover.
    left = {i for i in range(offset) if mate[i] < 0}
    queue = deque(sorted(left))
    right = set()
    meter.visit('cover_roots', n * (2 + n.bit_length()))
    while queue:
        i = queue.popleft()
        for v in graph[i]:
            meter.visit('cover_edge', 5)
            if v in right or mate[i] == v:
                continue
            right.add(v)
            owner = mate[v]
            if owner < 0:
                raise AssertionError('Exposed resource after maximum matching')
            if owner not in left:
                left.add(owner)
                queue.append(owner)
    covered_pairs = {p for i, p in enumerate(pairs) if i not in left}
    covered_columns = {v - offset for v in right}
    if len(covered_pairs) + len(covered_columns) != size:
        raise AssertionError('Cover size and matching size disagree')
    return None, (covered_pairs, covered_columns)


def capacity_core(matrix, domains, cover, meter):
    """Delete one row per covered pair and split each covered column into two cliques."""
    covered_pairs, covered_columns = cover
    omitted = {b for a, b in covered_pairs}
    second = {b for a, b in domains if (a, b) not in covered_pairs}
    rows = [i for i in range(len(matrix)) if i not in omitted]
    width = len(matrix[0])
    size = len(rows) * width
    meter.visit('compile_capacity_core', (9 + size.bit_length()) * size)
    meter.reserve(5 * size + 8 * (len(rows) + width))
    demands = [sorted(matrix[i]) for i in rows]
    groups = []
    for j in range(width):
        if j in covered_columns:
            for side in (False, True):
                group = sorted(matrix[i][j] for i in rows if (i in second) == side)
                if group:
                    groups.append(group)
        else:
            groups.append(sorted(matrix[i][j] for i in rows))
    return dict(format=prior.capacity.FORMAT, demands=demands, groups=groups)


def source_model(matrix, chosen, source, meter):
    size = len(matrix) * len(matrix[0])
    meter.reserve(12 * size + 8)
    meter.visit('pair_model', (7 + size.bit_length()) * size + 2 * prior.source_size(source))
    proof = stars.shared_model(matrix, chosen.keys(), chosen)
    # Tautologies discarded during layout may mention extra variables.
    names = set(proof['names'])
    extra = set()
    for clause in source:
        for lit in clause:
            name = abs(lit)
            if name not in names and name not in extra:
                meter.reserve(8)
                extra.add(name)
    if extra:
        total = len(extra) + size
        meter.visit('complete_model_names', (2 + total.bit_length()) * total)
        values = dict(zip(proof['names'], proof['values']))
        proof['names'] = sorted(names | extra)
        proof['values'] = [values.get(name, False) for name in proof['names']]
    return proof


def propose(source, meter, depth=matching.DEPTH):
    proof = None
    with matching.cells.workspace(meter):
        found = components.layout(source, meter)
        if found is not None:
            matrix, columns = found
            height, width = len(matrix), len(columns)
            with matching.cells.workspace(meter):
                domains = pair_domains(columns, height, meter)
                if domains is not None:
                    meter.visit('pair_resource_route')
                    chosen, cover = match_resources(domains, width, height - width, meter)
                    if cover is None:
                        mode, proof = 'pair-resource-model', source_model(matrix, chosen, source, meter)
                    else:
                        mode, proof = 'pair-resource-deficit', capacity_core(matrix, domains, cover, meter)
            if proof is None:
                mode, proof = frontier.evidence(matrix, columns, source, meter, 'ordered', None)
    if proof is None:
        return stars.propose(source, meter, depth)
    words = evidence_words(proof)
    meter.reserve(words)
    meter.visit('retain_evidence', words)
    return mode, proof


def check_capacity(source, proof, meter):
    """Stream source clauses against the original demand/capacity proof format."""
    if (type(source) not in (tuple, list) or type(proof) is not dict
            or set(proof) != {'format', 'demands', 'groups'} or proof['format'] != prior.capacity.FORMAT
            or type(proof['demands']) is not list or type(proof['groups']) is not list):
        raise ValueError('Malformed capacity proof')
    demands, groups = proof['demands'], proof['groups']
    if len(demands) <= len(groups):
        raise ValueError('No strict capacity deficit')
    vertices, pending = set(), set()
    for demand in demands:
        if type(demand) is not list or any(type(v) is not int or not v for v in demand):
            raise ValueError('Malformed demand')
        meter.reserve(6 * len(demand) + 4)
        meter.visit('bind_core_demand', (4 + len(demand).bit_length()) * (1 + len(demand)))
        key = tuple(demand)
        if demand != sorted(set(demand)) or key in pending or vertices.intersection(demand):
            raise ValueError('Repeated or overlapping demand')
        pending.add(key)
        vertices.update(demand)

    # Bit i in mask k is the obligation to exclude group members i and k (i < k).
    address, missing = {}, []
    for j, group in enumerate(groups):
        if type(group) is not list or not group or any(type(v) is not int or not v for v in group):
            raise ValueError('Malformed capacity group')
        words = (len(group) + 63) // 64
        meter.reserve((9 + words) * len(group) + 4)
        meter.visit('bind_core_group', (5 + words + len(group).bit_length()) * len(group))
        if group != sorted(set(group)):
            raise ValueError('Noncanonical group')
        masks = []
        for k, lit in enumerate(group):
            if lit in address:
                raise ValueError('Overlapping groups')
            mask = (1 << k) - 1
            opposite = address.get(-lit)
            if opposite is not None and opposite[0] == j:
                mask ^= 1 << opposite[1]
            masks.append(mask)
            address[lit] = j, k
        missing.append(masks)
    if vertices != address.keys():
        raise ValueError('Groups must partition the demand literals')

    binary_demands = any(len(d) == 2 for d in pending)
    for raw in source:
        if type(raw) not in (list, tuple) or any(type(v) is not int or not v for v in raw):
            raise ValueError('Malformed source clause')
        meter.visit('scan_core_source', 2 + len(raw))
        if len(raw) != 2:
            with prior.cut.scratch(meter, 4 * len(raw) + 2):
                meter.visit('normalize_core_clause', (4 + len(raw).bit_length()) * len(raw))
                items = set(raw)
                if any(-v in items for v in items):
                    continue
                if len(items) != 2:
                    pending.discard(tuple(sorted(items)))
                    continue
                x, y = items
        else:
            x, y = raw
            if x == -y:
                continue
            if x == y:
                pending.discard((x,))
                continue
        if binary_demands:
            pending.discard((min(x, y), max(x, y)))
        a, b = address.get(-x), address.get(-y)
        if a is not None and b is not None and a[0] == b[0]:
            j = a[0]
            low, high = sorted((a[1], b[1]))
            meter.visit('bind_core_exclusion', 5 + (high + 63) // 64)
            missing[j][high] &= ~(1 << low)
    meter.visit('finish_core', len(vertices) + len(groups))
    if pending or any(any(masks) for masks in missing):
        raise ValueError('Missing source demand or exclusion')


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof, dict) and proof.get('format') == prior.capacity.FORMAT:
        with matching.cells.workspace(meter):
            check_capacity(source, proof, meter)
        return 'unsat'
    return frontier.check(source, proof, meter, depth)


def decide(source, meter, depth=matching.DEPTH):
    mode, proof = propose(source, meter, depth)
    verdict = 'open' if proof is None else check(source, proof, meter, depth)
    return mode, matching.cells.Answer(verdict, proof)
