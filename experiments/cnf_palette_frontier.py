"""Recover private pair domains from raw rectangles and solve their binary constraints."""
from collections import defaultdict, deque

from . import cnf_linked_columns as linked
from . import cnf_palette_correspondence as correspondence
from . import cnf_palette_cover as covering
from . import cnf_palette_blocks as blocks

packed = linked.packed


def coordinates(source, meter):
    """Use a row with exactly width exclusions to each other row as a column pivot."""
    demands = []
    width = None
    for clause in source:
        meter.visit('scan_for_demands', 2)
        if not isinstance(clause, (list, tuple)):
            raise ValueError('invalid-clause')
        if len(clause) == 2:
            continue
        if len(clause) < 3 or (width is not None and len(clause) != width):
            raise ValueError('nonrectangular-demands')
        width = len(clause)
        meter.reserve(2)
        demands.append(clause)
    height = len(demands)
    if not width or height <= width:
        raise ValueError('no-row-surplus')
    with linked.workspace(meter):
        meter.reserve(height*height + 12*height*width + 7*height + 8*width)
        owner = {}
        for r, row in enumerate(demands):
            meter.visit('index_signed_rows', 8*width)
            for lit in row:
                if type(lit) is not int or not lit or lit in owner or -lit in owner:
                    raise ValueError('overlapping-or-invalid-demands')
                owner[-lit] = r
        counts = [[0]*height for _ in demands]
        meter.visit('initialize_row_counts', height*height)
        for clause in source:
            meter.visit('count_row_pair_occurrences', 2)
            if len(clause) != 2:
                continue
            x, y = clause
            meter.visit('bind_occurrence_owners', 9)
            if type(x) is not int or type(y) is not int or x not in owner or y not in owner:
                raise ValueError('unbound-exclusion')
            a, b = owner[x], owner[y]
            counts[a][b] += 1
            counts[b][a] += 1
        for pivot, row in enumerate(counts):
            meter.visit('find_complete_pivot', 2*height)
            if all(count == width for i, count in enumerate(row) if i != pivot):
                break
        else:
            raise ValueError('no-complete-pivot')
        address = {-lit: j for j, lit in enumerate(demands[pivot])}
        matrix = [[0]*width for _ in demands]
        matrix[pivot] = list(demands[pivot])
        meter.visit('initialize_pivot_coordinates', height*width + 3*width)
        for clause in source:
            meter.visit('scan_pivot_incidences', 5)
            if len(clause) != 2:
                continue
            x, y = clause
            if y in address:
                x, y = y, x
            if x in address:
                r, j = owner[y], address[x]
                meter.visit('place_pivot_neighbor', 5)
                if matrix[r][j]:
                    raise ValueError('ambiguous-pivot')
                matrix[r][j] = -y
        meter.visit('verify_coordinate_coverage', 6*height*width)
        if any(0 in row or set(row) != set(demand) for row, demand in zip(matrix, demands)):
            raise ValueError('incomplete-pivot')
    meter.reserve(height*(width+4))
    return matrix


def project(lower, links, meter):
    """Accept private triples, one spare star and links only between pair choices."""
    width, height = len(lower), len(lower[0])
    domains = defaultdict(list)
    star = None
    words = (height+63)//64
    meter.reserve(12*height + 20*width + 16*len(links))
    for j, column in enumerate(lower):
        pairs = []
        meter.visit('inspect_column_permissions', height*(2+words))
        for b, mask in enumerate(column):
            while mask:
                bit = mask & -mask
                meter.visit('decode_palette_pair', 4+2*words)
                pairs.append((bit.bit_length()-1, b))
                if len(pairs) > 3:
                    raise ValueError('nonprivate-column')
                mask ^= bit
        if len(pairs) == 1:
            domains[pairs[0]].append(j)
        elif pairs:
            center = set.intersection(*(set(pair) for pair in pairs))
            if star is not None or len(pairs) != 3 or len(center) != 1:
                raise ValueError('nonprivate-column')
            star = j, pairs
    if star is None or height-width != len(domains)+1:
        raise ValueError('wrong-required-saving')
    used = {r for pair in star[1] for r in pair}
    rows, choices, owner = [], [], {}
    for pair, cols in sorted(domains.items()):
        meter.visit('index_palette_domains', 12 + len(domains).bit_length() + 6*len(cols))
        if len(cols) != 3 or used.intersection(pair):
            raise ValueError('overlapping-or-nonternary-pairs')
        used.update(pair)
        for j in cols:
            for r in pair:
                owner[j, r] = len(rows)
        rows.append(pair)
        choices.append(tuple(cols))
    graph = [set() for _ in rows]
    denied = set()
    for left, right in links:
        meter.visit('project_signed_conflict', 12)
        a, b = owner.get(left), owner.get(right)
        if a is None or b is None or a == b:
            raise ValueError('link-outside-private-pairs')
        graph[a].add(b)
        graph[b].add(a)
        # Column identifiers are globally private. Row permutations and local
        # permutations of a three-choice domain need no canonical color names.
        denied.add((left[0], right[0]))
        denied.add((right[0], left[0]))
    return rows, choices, graph, denied, (star[0], star[1][0])


def layer_order(graph, meter):
    """Sweep by distance from a farthest vertex in each connected component."""
    def distances(root):
        depth = {root: 0}
        queue = deque([root])
        while queue:
            u = queue.popleft()
            meter.visit('traverse_order_graph', 4+4*len(graph[u]))
            for v in graph[u]:
                if v not in depth:
                    depth[v] = depth[u]+1
                    queue.append(v)
        return depth

    order, seen = [], set()
    for seed in range(len(graph)):
        meter.visit('find_order_component')
        if seed in seen:
            continue
        first = distances(seed)
        start = min(first, key=lambda v: (-first[v], v))
        depth = distances(start)
        meter.visit('order_distance_layers', (8+4*len(depth).bit_length())*len(depth))
        order.extend(sorted(depth, key=lambda v: (depth[v], len(graph[v]), v)))
        seen.update(depth)
    return order


def frontier(choices, graph, denied, order, meter, stats, merge=True):
    """Keep a single predecessor per reached boundary tuple for model lifting."""
    n = len(order)
    meter.reserve(24*n + 8)
    meter.visit('index_frontier_positions', 5*n)
    position = {v: i for i, v in enumerate(order)}
    last = [max((position[u] for u in peers), default=-1) for peers in graph]
    meter.visit('compute_last_neighbor', 3*n+3*sum(map(len, graph)))
    boundary, states, history = [], [()], []
    stats.update(max_boundary=0, peak_states=1, attempts=0, states_retained=0, layers=0)
    state_words = 4
    meter.reserve(state_words)
    for i, v in enumerate(order):
        size = len(boundary)
        meter.visit('prepare_frontier_layer', 7*(size+1))
        peers = [p for p, u in enumerate(boundary) if u in graph[v]]
        keep = [p for p, u in enumerate(boundary) if last[u] > i]
        following = [boundary[p] for p in keep]
        retain_v = last[v] > i
        if retain_v:
            following.append(v)
        next_states, parents, seen = [], [], set()
        next_words = 0
        for parent, state in enumerate(states):
            for col in choices[v]:
                meter.visit('try_frontier_choice', 4+3*len(peers))
                stats['attempts'] += 1
                if any((state[p], col) in denied for p in peers):
                    continue
                meter.visit('form_frontier_tuple', 3+(2 if merge else 1)*len(following))
                key = tuple(state[p] for p in keep) + ((col,) if retain_v else ())
                if merge and key in seen:
                    continue
                meter.reserve(9+len(key) + (4 if merge else 0))
                next_words += 5+len(key)
                if merge:
                    seen.add(key)
                next_states.append(key)
                parents.append((parent, col))
        history.append(parents)
        meter.release(state_words + (4*len(next_states) if merge else 0))
        state_words = next_words
        boundary, states = following, next_states
        stats['layers'] += 1
        stats['states_retained'] += len(states)
        stats['peak_states'] = max(stats['peak_states'], len(states))
        stats['max_boundary'] = max(stats['max_boundary'], len(boundary))
        if not states:
            return None
    model, index = [None]*n, 0
    for v, parents in zip(reversed(order), reversed(history)):
        meter.visit('trace_frontier_witness', 4)
        index, model[v] = parents[index]
    return model


def projected_model(choices, graph, denied, meter, info, advance, *, scheme, order_policy, merge):
    if scheme in blocks.SCHEMES:
        # Keep the lift for each eliminated layer and share exact tables across layers.
        layers, history = [], []
        cache = {} if scheme == 'block-reuse' else None
        info['block_layers'] = layers
        while True:
            advance('block_discovery')
            start = meter.work
            layer = {}
            with linked.workspace(meter):
                found = blocks.discover(graph, meter, layer)
            layer['discovery_work'] = meter.work-start
            if not found:
                info['final_block_scan_work'] = layer['discovery_work']
                break
            meter.reserve(11*len(found)+36)
            advance('block_projection')
            start = meter.work
            n = len(graph)
            live, choices, graph, denied, records = blocks.reduce_graph(
                choices, graph, denied, found, meter, layer, cache)
            history.append((n, live, records))
            layer['projection_work'] = meter.work-start
            layers.append(layer)
        if cache is not None:
            meter.release(32*len(cache))
            del cache
        start = meter.work
        model = projected_model(choices, graph, denied, meter, info, advance,
                                scheme='cover-mixed', order_policy=order_policy, merge=merge)
        info.update(residual_work=meter.work-start, block_lift_work=0)
        if model is not None and history:
            advance('block_lift')
            start = meter.work
            for n,live,records in reversed(history):
                model = blocks.restore(n, live, model, records, meter)
            info['block_lift_work'] = meter.work-start
        return model

    def ordered(domains, neighbors):
        advance('order')
        meter.reserve(16*len(domains) + 10)
        if order_policy == 'layers':
            order = layer_order(neighbors, meter)
        else:
            meter.visit('input_vertex_order', len(domains))
            order = list(range(len(domains)))
        advance('frontier')
        return frontier(domains, neighbors, denied, order, meter, info, merge)

    if scheme == 'frontier':
        return ordered(choices, graph)
    if scheme != 'transport':
        advance('edge_loads')
        with linked.workspace(meter):
            load = correspondence.edge_loads(choices, graph, denied, meter)
            advance('peel')
            removed, live = correspondence.peel(graph, load, meter)
            del load
        meter.reserve(len(graph)+8)
    else:
        advance('transport_setup')
        meter.reserve(len(graph)+4)
        meter.visit('enumerate_transport_vertices', len(graph))
        removed, live = [], list(range(len(graph)))
    info.update(peeled=len(removed), core=len(live))
    core_model = []
    info['method'] = 'peel'
    if live:
        advance('transport')
        with linked.workspace(meter):
            core_model = correspondence.transport(choices, graph, denied, live, meter, info)
        info['method'] = 'transport'
        if core_model is None:
            info['method'] = 'frontier'
            if removed:
                advance('induce_core')
                incidences = sum(len(graph[v]) for v in live)
                meter.reserve(14*len(live)+5*incidences)
                meter.visit('induce_palette_core', 7*len(live)+4*incidences)
                index = {v:i for i,v in enumerate(live)}
                domains = [choices[v] for v in live]
                neighbors = [{index[u] for u in graph[v] if u in index} for v in live]
            else:
                domains, neighbors = choices, graph
            cover = None
            if scheme in covering.SCHEMES:
                advance('find_cover')
                with linked.workspace(meter):
                    cover = covering.find_cover(neighbors, meter)
                meter.reserve(len(cover)+4)
                info['cover_size'] = len(cover)
            if cover is not None and len(cover) <= covering.QUERY_LIMIT:
                advance('cover')
                info['method'] = scheme
                core_model = covering.decide(cover, domains, neighbors, denied, meter, info, scheme,
                                             profile=scheme=='cover-mixed')
            else:
                info['method'] = 'frontier'
                core_model = ordered(domains, neighbors)
        else:
            meter.reserve(len(live)+4)
    if core_model is None or not removed:
        return core_model
    advance('restore')
    return correspondence.restore(choices, graph, denied, live, core_model, removed, meter, info)


def solve(source, limits, *, order_policy='layers', merge=True, scheme='frontier'):
    """Return a checked verdict or an explicit recognition/resource boundary."""
    if order_policy not in ('layers', 'input'):
        raise ValueError('unknown order policy')
    if scheme not in ('frontier', 'transport', 'peel-transport', *covering.SCHEMES, *blocks.SCHEMES):
        raise ValueError('unknown palette scheme')
    info = dict(verdict='open', stages={})
    try:
        meter = packed.Meter(limits=limits)
    except packed.LimitReached as stop:
        return dict(verdict='open', stages={}, work=0, peak_words=0,
                    stopped_in='coordinates', stop=stop.resource, required=stop.required)
    stage, previous = 'coordinates', meter.work
    def advance(name):
        nonlocal stage, previous
        info['stages'][stage] = info['stages'].get(stage, 0) + meter.work-previous
        stage, previous = name, meter.work

    try:
        matrix = coordinates(source, meter)
        advance('relations')
        lower, links = linked.relations(source, matrix, meter)
        advance('projection')
        rows, choices, graph, denied, star = project(lower, links, meter)
        model = projected_model(choices, graph, denied, meter, info, advance,
                                scheme=scheme, order_policy=order_policy, merge=merge)
        if model is None:
            info['verdict'] = 'unsat'
        else:
            advance('lift')
            groups = [star, *zip(model, rows)]
            placement = linked.completion(len(matrix), len(matrix[0]), groups, (), meter)
            # Recheck the lifted assignment against every signed source clause.
            meter.reserve(8*len(matrix)*len(matrix[0]))
            meter.visit('bind_lifted_assignment', 5*len(matrix)*len(matrix[0]))
            true = {v if placement[r] == j else -v
                    for r, row in enumerate(matrix) for j, v in enumerate(row)}
            for clause in source:
                meter.visit('check_lifted_clause', 2+len(clause))
                if not any(v in true for v in clause):
                    raise AssertionError('frontier lift failed a source clause')
            info['verdict'] = 'sat'
    except ValueError as error:
        info.update(stop=str(error), stopped_in=stage)
    except packed.LimitReached as stop:
        info.update(stop=stop.resource, required=stop.required, stopped_in=stage)
    advance('finished')
    info.update(work=meter.work, peak_words=meter.peak)
    return info
