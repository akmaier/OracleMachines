"""Branch on partners in a saturated rectangle, sharing the partial resource matching."""
from collections import deque

from experiments import cnf_alternating_cycle as previous

forced, pairs, matching = previous.forced, previous.pairs, previous.matching
components, split = previous.components, previous.split
scratch = forced.previous.prior.cut.scratch
FORMAT = 'cnf-saturated-partner-tree-v1'


def indices(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


def augment(active, root, domains, owner, changes, meter):
    """Match one extra pair, or return the Hall set reached by its failed search."""
    meter.visit('partner_augmentation')
    with scratch(meter, 10*(root+1) + 4*len(owner) + 8):
        parent = {root: None}
        queue = deque([root])
        seen = set()
        while queue:
            pair = queue.popleft()
            for resource in domains[active[pair]]:
                meter.visit('partner_search_incidence', 5)
                if resource in seen:
                    continue
                seen.add(resource)
                occupant = owner[resource]
                if occupant == -1:
                    while True:
                        meter.reserve(3)
                        changes.append((resource, owner[resource]))
                        owner[resource] = pair
                        meter.visit('partner_owner_write', 4)
                        if pair == root:
                            return None
                        pair, resource = parent[pair]
                if occupant not in parent:
                    parent[occupant] = pair, resource
                    queue.append(occupant)
        meter.visit('partner_hall_leaf')
        meter.visit('partner_hall_set', (2 + len(parent).bit_length()) * len(parent))
        return sorted(parent)


def rollback(owner, changes, mark, meter):
    while len(changes) > mark:
        resource, old = changes.pop()
        owner[resource] = old
        meter.release(3)
        meter.visit('partner_owner_restore', 4)


def search(matrix, source, partners, domains, trace, live, meter, reuse):
    """Depth-first partner search. Keep refutations in preorder for cold replay."""
    width, height = len(matrix[0]), len(matrix)
    words = (height + 63) // 64
    meter.reserve(16*height + width + 10)
    active, tape = [], []
    owner, changes = [-1]*width, []

    def emit(label, items):
        meter.reserve(5 + len(items))
        meter.visit('emit_partner_node', 5 + len(items))
        tape.append([label, items])
        meter.visit('partner_tree_node')

    for a,b in trace:
        active.append((min(a,b), max(a,b)))
        hall = augment(active, len(active)-1, domains, owner, changes, meter)
        if hall is not None:
            return 'forced-pair-shortage', dict(format=forced.FORMAT, matrix=matrix, trace=trace[:len(active)], hall=hall)
        emit(a, [b])

    def visit(remaining, owners, journal):
        if not remaining:
            chosen = {active[i]:j for j,i in enumerate(owners)}
            return pairs.source_model(matrix, chosen, source, meter)
        meter.visit('select_partner_row', (5 + 3*words) * remaining.bit_count())
        row = min(indices(remaining), key=lambda i: (partners[i] & remaining).bit_count())
        options = list(indices(partners[row] & remaining))
        emit(row, options)
        if len(options) > 1:
            meter.visit('partner_split')
        for other in options:
            child, log = owners, journal
            rebuild = len(options) > 1 and not reuse
            if rebuild:
                meter.reserve(width)
                child, log = [-1]*width, []
                meter.visit('rebuild_partner_seed', width)
                for i in range(len(active)):
                    if augment(active, i, domains, child, log, meter) is not None:
                        raise AssertionError('Previously matched prefix has a shortage')
            mark = len(log)
            active.append((min(row,other), max(row,other)))
            hall = augment(active, len(active)-1, domains, child, log, meter)
            if hall is not None:
                emit('hall', hall)
            else:
                model = visit(remaining ^ (1 << row) ^ (1 << other), child, log)
                if model is not None:
                    return model
            active.pop()
            if rebuild:
                meter.release(width + 3*len(log))
            else:
                rollback(child, log, mark, meter)
        return None

    model = visit(live, owner, changes)
    if model is not None:
        return 'partner-tree-model', model
    return 'partner-tree-deficit', dict(format=FORMAT, matrix=matrix, tape=tape)


def saturated_evidence(matrix, columns, source, meter, reuse=True, factor=True):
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
        cycle = previous.residual_cycle(partners, live, meter)
        if cycle is not None:
            return previous.solve_cycle(matrix, source, trace, cycle, domains, meter, reuse)
        # Separate resource-sharing components can use their established local solvers.
        parts = components.components(columns, factor, meter)
        if len(parts) == 1:
            return search(matrix, source, partners, domains, trace, live, meter, reuse)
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


def propose(source, meter, depth=matching.DEPTH, *, reuse=True, factor=True):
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
                    result = saturated_evidence(matrix, columns, source, meter, reuse, factor)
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
    return 12 + forced.previous.prior.source_size(proof['matrix']) + sum(5 + len(items) for _,items in proof['tape'])


def check_tree(source, proof, meter):
    """Replay a complete partner partition and its leaves without constructing a matching."""
    if set(proof) != {'format', 'matrix', 'tape'} or type(proof['tape']) is not list:
        raise ValueError('Malformed partner tree')
    columns = forced.source_permissions(source, proof['matrix'], meter)
    height, width = len(proof['matrix']), len(columns)
    words = (height+63)//64
    partners = [0]*height
    meter.reserve((18 + 2*words)*height)
    for masks in columns:
        meter.visit('bind_partner_resource', (2 + words)*height)
        for b, allowed in enumerate(masks):
            partners[b] |= allowed
            for a in indices(allowed):
                if masks[a] & masks[b]:
                    raise ValueError('Resource permits triple occupancy')
                partners[a] |= 1 << b
                meter.visit('bind_partner_permission', 6 + 4*words)

    nodes = iter(proof['tape'])
    active = []

    def verify(live):
        node = next(nodes, None)
        if type(node) is not list or len(node) != 2 or type(node[1]) is not list:
            raise ValueError('Missing or malformed partner-tree node')
        row, entries = node
        if row == 'hall':
            if (not entries or len(entries) > len(active)
                    or any(type(i) is not int or not 0 <= i < len(active) for i in entries)
                    or len(entries) != len(set(entries))):
                raise ValueError('Invalid Hall subset')
            support = set()
            for i in entries:
                a,b = active[i]
                support.update(j for j,masks in enumerate(columns) if masks[b] & (1 << a))
                meter.visit('check_tree_hall', (3 + words)*width)
            if len(support) >= len(entries):
                raise ValueError('Tree leaf has no strict resource shortage')
            return
        if type(row) is not int or not 0 <= row < height or not live & (1 << row):
            raise ValueError('Invalid pivot demand')
        if len(entries) > height:
            raise ValueError('Too many partners')
        available = live ^ (1 << row)
        submitted = 0
        for other in entries:
            if type(other) is not int or not 0 <= other < height or not available & (1 << other) or submitted & (1 << other):
                raise ValueError('Invalid or repeated partner')
            submitted |= 1 << other
        meter.visit('check_partner_choices', (5 + 3*words)*(1 + len(entries)))
        if partners[row] & available & ~submitted:
            raise ValueError('Missing partner branch')
        for other in entries:
            active.append((min(row,other), max(row,other)))
            verify(available ^ (1 << other))
            active.pop()

    verify((1 << height)-1)
    end = object()
    if next(nodes, end) is not end:
        raise ValueError('Unused partner-tree nodes')


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof, dict) and proof.get('format') == FORMAT:
        with matching.cells.workspace(meter):
            check_tree(source, proof, meter)
        return 'unsat'
    return previous.check(source, proof, meter, depth)


def decide(source, meter, depth=matching.DEPTH, *, reuse=True, factor=True):
    mode, proof = propose(source, meter, depth, reuse=reuse, factor=factor)
    verdict = 'open' if proof is None else check(source, proof, meter, depth)
    return mode, matching.cells.Answer(verdict, proof)
