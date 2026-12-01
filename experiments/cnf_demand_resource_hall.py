"""Refute saturated partner search with a Hall shortage among incompatible demands."""
from experiments import cnf_partner_search as previous

forced, pairs, matching = previous.forced, previous.pairs, previous.matching
components, split = previous.components, previous.split
FORMAT = 'cnf-saturated-demand-resource-hall-v1'


def independent_classes(order, partners, words, meter):
    """First-fit coloring of the sharing graph. Every resulting class needs distinct slots."""
    masks, classes = [], []
    for row in order:
        bit = 1 << row
        for i, used in enumerate(masks):
            meter.visit('color_demand', 3 + words)
            if not partners[row] & used:
                masks[i] |= bit
                classes[i].append(row)
                break
        else:
            meter.reserve(3 + words)
            masks.append(bit)
            classes.append([row])
    return classes


def projected_rows(columns, partners, meter, *, equal_only=False):
    height, width = len(partners), len(columns)
    row_words, col_words = (height+63)//64, (width+63)//64
    meter.reserve((12 + 2*col_words)*height + width + 10)
    support = [0]*height
    for j, edges in enumerate(columns):
        bit = 1 << j
        for a,b in edges:
            support[a] |= bit
            support[b] |= bit
        meter.visit('project_resources', (4 + 2*col_words) * (1 + len(edges)))
    groups = {}
    for row, mask in enumerate(support):
        groups.setdefault(mask, []).append(row)
    meter.visit('group_demand_domains', (4 + col_words)*height)
    for mask, rows in groups.items():
        capacity = mask.bit_count()
        if len(rows) <= capacity:
            continue
        with matching.cells.workspace(meter):
            meter.reserve(2*len(rows))
            for independent in independent_classes(rows, partners, row_words, meter):
                if len(independent) > capacity:
                    meter.visit('equal_domain_shortage')
                    return independent[:capacity+1]
    if equal_only:
        return None

    # Short domains are considered first so restricted rows can enter the same
    # class before their less constrained neighbors. Coloring is a discovery heuristic.
    order = sorted(range(height), key=lambda i: (support[i].bit_count(), partners[i].bit_count(), i))
    meter.visit('order_projected_rows', (4 + height.bit_length() + row_words + col_words)*height)
    classes = independent_classes(order, partners, row_words, meter)
    domains = {}
    for row in order:
        domains[row] = list(previous.indices(support[row]))
        meter.reserve(3 + len(domains[row]))
        meter.visit('index_projected_domains', (2 + 3*col_words)*(1 + len(domains[row])))
    rows = match_classes(classes, domains, width, meter)
    if rows is not None or len(classes) <= 2:
        return rows
    # Greedy coloring can split either side of a bipartite sharing graph.
    # Recover its two sides before committing to a tree of partner choices.
    sides = bipartition(partners, order, row_words, meter)
    return match_classes(sides, domains, width, meter)


def bipartition(partners, order, words, meter):
    """Return two independent classes, or no classes if an odd cycle exists."""
    meter.reserve(4*len(partners) + 6)
    colors = [-1]*len(partners)
    sides = [[], []]
    for root in order:
        if colors[root] >= 0:
            continue
        colors[root] = 0
        stack = [root]
        while stack:
            row = stack.pop()
            color = colors[row]
            sides[color].append(row)
            meter.visit('bipartition_row', 5 + words)
            for neighbor in previous.indices(partners[row]):
                meter.visit('bipartition_neighbor', 6 + 3*words)
                if colors[neighbor] == color:
                    return []
                if colors[neighbor] < 0:
                    colors[neighbor] = 1-color
                    stack.append(neighbor)
    return sides


def match_classes(classes, domains, width, meter):
    for rows in classes:
        owner = [-1]*width
        meter.visit('initialize_row_matching', width)
        for i in range(len(rows)):
            changes = []
            hall = previous.augment(rows, i, domains, owner, changes, meter)
            # Later augmentations can reassign earlier rows. Only the current
            # matching is needed because different color classes never branch.
            meter.release(3*len(changes))
            meter.visit('projected_augmentation')
            if hall is not None:
                meter.visit('mixed_domain_shortage')
                return [rows[k] for k in hall]
    return None


def saturated_evidence(matrix, columns, source, meter, reuse=True, factor=True, equal_only=False):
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
        cycle = previous.previous.residual_cycle(partners, live, meter)
        if cycle is not None:
            return previous.previous.solve_cycle(matrix, source, trace, cycle, domains, meter, reuse)
        # Separate resource-sharing components can use their established local solvers.
        parts = components.components(columns, factor, meter)
        if len(parts) == 1:
            with matching.cells.workspace(meter):
                rows = projected_rows(columns, partners, meter, equal_only=equal_only)
            if rows is not None:
                return 'demand-resource-shortage', dict(format=FORMAT, matrix=matrix, rows=rows)
            return previous.search(matrix, source, partners, domains, trace, live, meter, reuse)
    else:
        parts = []
    if not trace:
        return forced.previous.local_evidence(matrix, columns, parts, source, meter, True)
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
    return forced.previous.local_evidence(matrix, columns, parts, source, meter, True)


def propose(source, meter, depth=matching.DEPTH, *, reuse=True, factor=True, equal_only=False):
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
                    result = saturated_evidence(matrix, columns, source, meter, reuse, factor, equal_only)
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
        return previous.evidence_words(proof)
    return 8 + forced.previous.prior.source_size(proof['matrix']) + len(proof['rows'])


def check_shortage(source, proof, meter):
    if set(proof) != {'format', 'matrix', 'rows'} or type(proof['rows']) is not list:
        raise ValueError('Malformed demand-resource certificate')
    columns = forced.source_permissions(source, proof['matrix'], meter)
    height = len(proof['matrix'])
    rows = proof['rows']
    if (not rows or len(rows) > height or any(type(i) is not int or not 0 <= i < height for i in rows)
            or len(set(rows)) != len(rows)):
        raise ValueError('Invalid or repeated demand')
    words = (height+63)//64
    selected = sum(1 << i for i in rows)
    meter.reserve(4*len(rows) + 3*words)
    meter.visit('bind_projected_rows', (3 + words)*len(rows))
    count = 0
    for masks in columns:
        touched = False
        meter.visit('check_projected_resource', (4 + 3*words)*height)
        for b, allowed in enumerate(masks):
            lower = allowed & selected
            if selected & (1 << b):
                if lower:
                    raise ValueError('Selected demands can share a resource')
                touched |= bool(allowed)
            touched |= bool(lower)
            for a in previous.indices(allowed):
                meter.visit('check_projected_triangle', 4 + 4*words)
                if masks[a] & masks[b]:
                    raise ValueError('Resource permits triple occupancy')
        count += touched
    if count >= len(rows):
        raise ValueError('Demand resource union has no strict shortage')


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof, dict) and proof.get('format') == FORMAT:
        with matching.cells.workspace(meter):
            check_shortage(source, proof, meter)
        return 'unsat'
    return previous.check(source, proof, meter, depth)


def decide(source, meter, depth=matching.DEPTH, *, reuse=True, factor=True, equal_only=False):
    mode, proof = propose(source, meter, depth, reuse=reuse, factor=factor, equal_only=equal_only)
    verdict = 'open' if proof is None else check(source, proof, meter, depth)
    return mode, matching.cells.Answer(verdict, proof)
