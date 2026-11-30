"""Resolve one conflict between demand pair types with two resource matchings."""
from collections import deque
from itertools import chain

from experiments import cnf_pair_resource_matching as previous

components, matching, prior = previous.components, previous.matching, previous.prior
FORMAT = 'cnf-pair-resource-split-cover-v1'


def find_split(columns, height, meter):
    """A pivot must occur in every conflict between two distinct pair types."""
    incident = [[] for _ in range(height)]
    domains, candidates = {}, None
    meter.reserve(2 * height + 8)
    for j, column in enumerate(columns):
        for pair in column:
            meter.visit('split_incidence', 6)
            if pair not in domains:
                for v in pair:
                    if len(incident[v]) == 2:
                        return None
                    if incident[v]:
                        conflict = {pair, incident[v][0]}
                        candidates = conflict if candidates is None else candidates & conflict
                        if not candidates:
                            return None
                    incident[v].append(pair)
                meter.reserve(10)
                domains[pair] = []
            meter.reserve(1)
            domains[pair].append(j)
    if candidates:
        return min(candidates), domains
    return None


def cover(graph, mate, active, offset, meter):
    """Read the minimum cover from an exhaustive matching of the active pair types."""
    reached = {i for i in active if mate[i] < 0}
    queue, right = deque(sorted(reached)), set()
    meter.visit('split_cover_roots', (3 + len(active).bit_length()) * len(active))
    while queue:
        i = queue.popleft()
        for v in graph[i]:
            meter.visit('split_cover_edge', 5)
            if mate[i] == v or v in right:
                continue
            right.add(v)
            owner = mate[v]
            if owner < 0:
                raise AssertionError('Exposed resource after maximum matching')
            if owner not in reached:
                reached.add(owner)
                queue.append(owner)
    return dict(pairs=[i for i in active if i not in reached], columns=sorted(v-offset for v in right))


def solve_split(matrix, domains, pivot, source, meter, reuse):
    """Extend the matching of unaffected pairs with either the rivals or the pivot."""
    height, width = len(matrix), len(matrix[0])
    common, rivals = [], []
    for pair in domains:
        if pair == pivot:
            continue
        if pivot[0] in pair or pivot[1] in pair:
            rivals.append(pair)
        else:
            common.append(pair)
    pairs = common + rivals + [pivot]
    offset = len(pairs)
    size = offset + width
    edge_count = sum(map(len, domains.values()))
    meter.reserve(18 * size + 4 * edge_count + 16)
    meter.visit('split_graph', 4 * size + 4 * edge_count)
    graph = matching.demand_graph(size, ((i, offset+j) for i, p in enumerate(pairs) for j in domains[p]))
    prefix = list(range(len(common)))
    meter.visit('split_route')
    needed = height - width

    def extend(mate, roots, count):
        for i in roots:
            if count >= needed:
                break
            meter.visit('split_augmentation')
            if matching.augment(graph, mate, i, meter):
                count += 1
        return count

    initial = [-1] * size
    base = extend(initial, prefix, 0) if reuse else 0
    bounds = []
    for extra in (list(range(len(common), offset-1)), [offset-1]):
        meter.visit('split_branch')
        meter.visit('copy_split_matching', size)
        mate = initial.copy()
        roots = extra if reuse else chain(prefix, extra)
        count = extend(mate, roots, base)
        if count >= needed:
            chosen = {p: mate[i] - offset for i, p in enumerate(pairs) if mate[i] >= 0}
            return 'split-pair-model', previous.source_model(matrix, chosen, source, meter)
        bound = cover(graph, mate, prefix + extra, offset, meter)
        if len(bound['pairs']) + len(bound['columns']) != count:
            raise AssertionError('Branch cover size disagrees with matching')
        bounds.append(bound)
    return 'split-pair-deficit', dict(format=FORMAT, matrix=matrix, pairs=[list(p) for p in pairs], covers=bounds)


def propose(source, meter, depth=matching.DEPTH, *, reuse=True):
    proof = None
    with matching.cells.workspace(meter):
        found = components.layout(source, meter)
        if found is not None:
            matrix, columns = found
            height, width = len(matrix), len(columns)
            with matching.cells.workspace(meter):
                domains = previous.pair_domains(columns, height, meter)
                if domains is not None:
                    meter.visit('pair_resource_route')
                    chosen, bound = previous.match_resources(domains, width, height - width, meter)
                    if bound is None:
                        mode, proof = 'pair-resource-model', previous.source_model(matrix, chosen, source, meter)
                    else:
                        mode, proof = 'pair-resource-deficit', previous.capacity_core(matrix, domains, bound, meter)
            if proof is None:
                with matching.cells.workspace(meter):
                    split = find_split(columns, height, meter)
                    if split is not None:
                        pivot, domains = split
                        mode, proof = solve_split(matrix, domains, pivot, source, meter, reuse)
            if proof is None:
                mode, proof = previous.frontier.evidence(matrix, columns, source, meter, 'ordered', None)
    if proof is None:
        return previous.stars.propose(source, meter, depth)
    words = evidence_words(proof)
    meter.reserve(words)
    meter.visit('retain_evidence', words)
    return mode, proof


def evidence_words(proof):
    if not isinstance(proof, dict) or proof.get('format') != FORMAT:
        return previous.evidence_words(proof)
    return (16 + prior.source_size(proof['matrix']) + 3 * len(proof['pairs'])
            + sum(len(c['pairs']) + len(c['columns']) + 4 for c in proof['covers']))


def check_split(source, proof, meter):
    """Bind both upper bounds to one relaxation of the signed source."""
    if (type(source) not in (tuple, list) or type(proof) is not dict
            or set(proof) != {'format', 'matrix', 'pairs', 'covers'} or proof['format'] != FORMAT):
        raise ValueError('Malformed split proof')
    matrix, pairs, covers = proof['matrix'], proof['pairs'], proof['covers']
    if (type(matrix) is not list or not matrix or type(matrix[0]) is not list
            or type(pairs) is not list or len(pairs) < 2 or type(covers) is not list or len(covers) != 2):
        raise ValueError('Missing matrix, pair types or branch')
    height, width = len(matrix), len(matrix[0])
    if height <= width or width < 3:
        raise ValueError('No rectangular shortage possible')
    words = (height + 63) // 64
    meter.reserve((16 + words) * height * width + 14 * (height + width + len(pairs)))
    meter.visit('bind_split_matrix', height * width * (4 + width.bit_length()))
    positions, pending = {}, set()
    for i, row in enumerate(matrix):
        if type(row) is not list or len(row) != width or any(type(v) is not int or not v for v in row):
            raise ValueError('Invalid demand')
        pending.add(tuple(sorted(row)))
        for j, v in enumerate(row):
            positions[-v] = j, i
    if len({abs(v) for v in positions}) != height * width:
        raise ValueError('Repeated demand variable')

    for p in pairs:
        if (type(p) is not list or len(p) != 2 or any(type(v) is not int for v in p)
                or not 0 <= p[0] < p[1] < height):
            raise ValueError('Invalid demand pair')
    regular = pairs[:-1]
    endpoints = {v for p in regular for v in p}
    pivot = pairs[-1]
    if len(endpoints) != 2 * len(regular) or pivot in regular or endpoints.isdisjoint(pivot):
        raise ValueError('Invalid pivot or overlapping ordinary pairs')

    # An ordinary pair disjoint from the pivot is eligible in BOTH branches.
    # Any actual supporting column must satisfy every cover applicable to it.
    branches = [set(range(len(regular))),
                {i for i, p in enumerate(pairs) if p == pivot or set(p).isdisjoint(pivot)}]
    membership = []
    for active, bound in zip(branches, covers):
        if type(bound) is not dict or set(bound) != {'pairs', 'columns'}:
            raise ValueError('Malformed cover')
        left, right = bound['pairs'], bound['columns']
        if (type(left) is not list or type(right) is not list
                or any(type(i) is not int or i not in active for i in left)
                or any(type(j) is not int or not 0 <= j < width for j in right)
                or len(set(left)) != len(left) or len(set(right)) != len(right)
                or width + len(left) + len(right) >= height):
            raise ValueError('Invalid cover or insufficient deficit')
        membership.append((set(left), set(right)))
    meter.visit('split_cover_types', 12 * (height + width + len(pairs)))
    full = (1 << height) - 1
    required = [[full ^ (1 << a) for a in range(height)] for _ in range(width)]
    for j, masks in enumerate(required):
        meter.visit('split_allowed', (10 + 3 * words) * (height + len(pairs)))
        for i, (a, b) in enumerate(pairs):
            if all(i not in active or i in left or j in right
                   for active, (left, right) in zip(branches, membership)):
                masks[a] &= ~(1 << b)
                masks[b] &= ~(1 << a)

    for raw in source:
        if type(raw) not in (tuple, list):
            raise ValueError('Malformed source clause')
        meter.visit('check_split_source', 2 + len(raw))
        if any(type(v) is not int or not v for v in raw):
            raise ValueError('Invalid source literal')
        if len(raw) != 2:
            with prior.cut.scratch(meter, 4 * len(raw) + 2):
                meter.visit('normalize_split_demand', (4 + len(raw).bit_length()) * len(raw))
                items = set(raw)
                if any(-v in items for v in items):
                    continue
                if len(items) != 2:
                    pending.discard(tuple(sorted(items)))
                    continue
                x, y = items
        else:
            x, y = raw
        left, right = positions.get(x), positions.get(y)
        if left is not None and right is not None and left[0] == right[0]:
            j, a = left
            b = right[1]
            required[j][a] &= ~(1 << b)
            required[j][b] &= ~(1 << a)
            meter.visit('bind_split_exclusion', 5 + 2 * words)
    if pending or any(any(masks) for masks in required):
        raise ValueError('Missing source demand or exclusion')


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof, dict) and proof.get('format') == FORMAT:
        with matching.cells.workspace(meter):
            check_split(source, proof, meter)
        return 'unsat'
    return previous.check(source, proof, meter, depth)


def decide(source, meter, depth=matching.DEPTH, *, reuse=True):
    mode, proof = propose(source, meter, depth, reuse=reuse)
    verdict = 'open' if proof is None else check(source, proof, meter, depth)
    return mode, matching.cells.Answer(verdict, proof)
