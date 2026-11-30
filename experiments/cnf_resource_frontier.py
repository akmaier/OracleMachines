"""Pack sharing groups while retaining only occupied demands that can be used again."""
from collections import deque
from itertools import chain

from experiments import cnf_resource_components as previous

matching, prior = previous.matching, previous.prior
FORMAT = 'cnf-resource-frontier-bounds-v1'


def boundaries(order, touches, words, meter):
    """The cut after a column consists of demands touched on both sides."""
    prefix, result = 0, []
    for j in order:
        prefix |= touches[j]
        result.append(prefix)
    suffix = 0
    for i in reversed(range(len(order))):
        result[i] &= suffix
        suffix |= touches[order[i]]
    meter.visit('measure_cuts', (4 + 3 * words) * len(order))
    return result


def resource_order(columns, n, meter, policy):
    words = (n + 63) // 64
    touches, by_row = [], [[] for _ in range(n)]
    for j, pairs in enumerate(columns):
        vertices = {v for pair in pairs for v in pair}
        for v in vertices:
            by_row[v].append(j)
        touches.append(sum(1 << v for v in vertices))
        meter.visit('resource_incidence', 3 * len(pairs) + (2 + words) * len(vertices))
    natural = list(range(len(columns)))
    best = natural
    cuts = boundaries(natural, touches, words, meter)
    if policy == 'ordered' and len(columns) > 2:
        # BFS on the bipartite incidence graph. Expand a row bucket just once.
        # A first sweep supplies a peripheral start for the second sweep.
        def sweep(start):
            seen, visited_rows = {start}, set()
            queue, order = deque([start]), []
            while queue:
                j = queue.popleft()
                order.append(j)
                for pair in columns[j]:
                    for v in pair:
                        meter.visit('order_endpoint')
                        if v in visited_rows:
                            continue
                        visited_rows.add(v)
                        for other in by_row[v]:
                            meter.visit('order_neighbor', 2)
                            if other not in seen:
                                seen.add(other)
                                queue.append(other)
            return order

        candidate = sweep(sweep(0)[-1])
        if len(candidate) == len(columns):
            alternate = boundaries(candidate, touches, words, meter)
            # Peak width bounds the largest layer. Total width breaks ties.
            def cost(masks):
                widths = [v.bit_count() for v in masks]
                return max(widths, default=0), sum(widths)
            if cost(alternate) < cost(cuts):
                best, cuts = candidate, alternate
    elif policy not in ('ordered', 'canonical'):
        raise ValueError('Unknown resource order')
    return best, cuts


def optimize(signature, meter, policy='ordered', stats=None):
    n, columns = signature
    words = (n + 63) // 64
    meter.reserve(8 * (n + len(columns) + sum(map(len, columns))))
    with matching.cells.workspace(meter):
        meter.reserve(3 * words * len(columns))  # Incidences and both candidate cuts.
        order, cuts = resource_order(columns, n, meter, policy)
    meter.reserve(words * len(cuts))
    if stats is not None:
        stats['width'] = max(stats.get('width', 0), max((m.bit_count() for m in cuts), default=0))
    scores = {0: 0}
    history, layers = [], []
    for j, live in zip(order, cuts):
        after, parents = {}, {}
        with matching.cells.workspace(meter):
            groups = previous.options(columns[j], n, meter)
            for used, score in scores.items():
                for group in chain((0,), groups):
                    meter.visit('frontier_transition')
                    meter.visit('project_state', 4 + 5 * words)
                    if used & group:
                        continue
                    # Check conflicts before forgetting demands whose final use is here.
                    target = (used | group) & live
                    gain = score + max(0, group.bit_count() - 1)
                    if target not in after:
                        meter.reserve(11 + 3 * words)
                    elif gain <= after[target]:
                        continue
                    after[target] = gain
                    parents[target] = used, group
            del groups
        scores = after
        meter.reserve((11 + 3 * words) * len(scores) + 4)
        history.append(parents)
        layers.append(scores)
        if stats is not None:
            stats['layer_states'] = max(stats.get('layer_states', 0), len(scores))
            stats['states'] = stats.get('states', 0) + len(scores)
    mask = 0
    optimum = scores[mask]
    selected = [0] * len(columns)
    for i in reversed(range(len(order))):
        mask, group = history[i][mask]
        selected[i] = group
    meter.visit('trace_frontier', (2 + words) * len(order))
    return order, optimum, selected, layers


def evidence(matrix, edges, source, meter, policy, stats):
    height, width = len(matrix), len(matrix[0])
    size = height + width + sum(map(len, edges))
    meter.reserve(24 * size)
    cache, templates, blocks = {}, [], []
    assigned, savings = {}, 0
    for rows, cols in previous.components(edges, True, meter):
        with matching.cells.workspace(meter):
            signature, rows, cols = previous.describe(rows, cols, edges, meter)
        if signature not in cache:
            with matching.cells.workspace(meter):
                order, best, selected, layers = optimize(signature, meter, policy, stats)
                state_count = sum(map(len, layers))
                retained = (6 + (len(rows)+63)//64) * state_count + 5 * len(cols) + 4 * sum(map(len, signature[1]))
                meter.reserve(retained)
                meter.visit('emit_frontier', retained)
                template = dict(pairs=[[list(e) for e in signature[1][j]] for j in order],
                                layers=[list(map(list, layer.items())) for layer in layers])
                del layers
            meter.reserve(retained)
            cache[signature] = len(templates), order, best, selected
            templates.append(template)
        else:
            meter.visit('frontier_reuse')
        index, order, best, selected = cache[signature]
        cols = [cols[j] for j in order]
        blocks.append(dict(rows=rows, columns=cols, template=index))
        savings += best
        for col, group in zip(cols, selected):
            while group:
                bit = group & -group
                assigned[rows[bit.bit_length()-1]] = col
                group ^= bit
                meter.visit('map_selected', 3 + (len(rows)+63)//64)
    if height - savings > width:
        return 'frontier-deficit', dict(format=FORMAT, matrix=matrix, blocks=blocks, tables=templates)
    used = set(assigned.values())
    free = (j for j in range(width) if j not in used)
    for i in range(height):
        if i not in assigned:
            assigned[i] = next(free)
    meter.visit('frontier_model', 2 * prior.source_size(source) + height * width * (6 + size.bit_length()))
    values = {abs(v): (v > 0) == (assigned[i] == j)
              for i, row in enumerate(matrix) for j, v in enumerate(row)}
    for clause in source:
        for lit in clause:
            if abs(lit) not in values:
                meter.reserve(6)
                values[abs(lit)] = False
    names = sorted(values)
    return 'frontier-model', dict(format=prior.cut.witness.FORMAT, names=names, values=[values[v] for v in names])


def evidence_words(proof):
    if not isinstance(proof, dict) or proof.get('format') != FORMAT:
        return previous.evidence_words(proof)
    return (12 + prior.source_size(proof['matrix'])
            + sum(5 + len(b['rows']) + len(b['columns']) for b in proof['blocks'])
            + sum(4 + sum(2 + 3*len(col) for col in t['pairs'])
                  + sum(2 + sum(3 + (mask.bit_length()+63)//64 for mask, _ in layer) for layer in t['layers'])
                  for t in proof['tables']))


def propose(source, meter, depth=matching.DEPTH, *, order='ordered', stats=None):
    proof = None
    with matching.cells.workspace(meter):
        found = previous.layout(source, meter)
        if found is not None:
            mode, proof = evidence(*found, source, meter, order, stats)
    if proof is None:
        return previous.previous.propose(source, meter, depth)
    words = evidence_words(proof)
    meter.reserve(words)
    meter.visit('retain_evidence', words)
    return mode, proof


def check_table(table, n, count, meter):
    """Replay all moves using the submitted order and independently computed last uses."""
    if type(table) is not dict or set(table) != {'pairs', 'layers'}:
        raise ValueError('Malformed frontier table')
    pairs, layers = table['pairs'], table['layers']
    if (type(pairs) is not list or type(layers) is not list
            or len(pairs) != count or len(layers) != count or not count):
        raise ValueError('Wrong number of frontier layers')
    words = (n + 63)//64
    last = [-1] * n
    for j, column in enumerate(pairs):
        if type(column) is not list:
            raise ValueError('Invalid pair list')
        for pair in column:
            if (type(pair) is not list or len(pair) != 2 or any(type(i) is not int for i in pair)
                    or not 0 <= pair[0] < pair[1] < n):
                raise ValueError('Invalid local pair')
            last[pair[0]] = last[pair[1]] = j
    before, visited = {0: 0}, 0
    old_words = 0
    for j, (column, layer) in enumerate(zip(pairs, layers)):
        if type(layer) is not list or not layer:
            raise ValueError('Empty frontier layer')
        after = {}
        with matching.cells.workspace(meter):
            meter.reserve((3 + words) * n + (4 + words) * len(layer))
            neighbors = [0] * n
            for a, b in column:
                neighbors[a] |= 1 << b
                neighbors[b] |= 1 << a
                visited |= (1 << a) | (1 << b)
            live = visited & sum(1 << v for v, end in enumerate(last) if end > j)
            meter.visit('check_last_use', (3 + 3 * words) * (n + len(column)))
            for entry in layer:
                if type(entry) is not list or len(entry) != 2:
                    raise ValueError('Malformed bound')
                mask, bound = entry
                if (type(mask) is not int or mask < 0 or mask & ~live or mask in after
                        or type(bound) is not int or not 0 <= bound <= n):
                    raise ValueError('Invalid projected state')
                after[mask] = bound
            # Include the skip and every clique of size at least two.
            cliques = [0]
            for v, adjacent in enumerate(neighbors):
                if not adjacent:
                    continue
                for k in range(len(cliques)):
                    meter.visit('verify_group', 4 + 2 * words)
                    if not cliques[k] & ~adjacent:
                        meter.reserve(1 + words)
                        cliques.append(cliques[k] | (1 << v))
            moves = [(s, max(0, s.bit_count()-1)) for s in cliques if s == 0 or s.bit_count() >= 2]
            meter.reserve(3 * len(moves))
            for used, upper in before.items():
                for group, gain in moves:
                    meter.visit('verify_projected_move', 4 + 4 * words)
                    if not used & group and after.get((used | group) & live, -1) < upper + gain:
                        raise ValueError('Unproved projected transition')
            del moves, cliques, neighbors
        meter.release(old_words)
        old_words = (4 + words) * len(after)
        meter.reserve(old_words)
        before = after
    return before[0]


def check_deficit(source, proof, meter):
    if set(proof) != {'format', 'matrix', 'blocks', 'tables'}:
        raise ValueError('Invalid deficit fields')
    matrix, blocks, tables = proof['matrix'], proof['blocks'], proof['tables']
    if (type(matrix) is not list or not matrix or type(matrix[0]) is not list or type(blocks) is not list
            or type(tables) is not list):
        raise ValueError('Malformed frontier certificate')
    height, width = len(matrix), len(matrix[0])
    if height <= width or width < 3:
        raise ValueError('No rectangular deficit possible')
    words = (height + 63)//64
    meter.reserve((16 + words) * height * width + 10 * height)
    positions, demands = {}, set()
    for i, row in enumerate(matrix):
        if type(row) is not list or len(row) != width or any(type(v) is not int or not v for v in row):
            raise ValueError('Malformed demand')
        demands.add(tuple(sorted(row)))
        for j, lit in enumerate(row):
            positions[-lit] = j, i
    if len({abs(v) for v in positions}) != height * width:
        raise ValueError('Demand variables overlap')

    full = (1 << height) - 1
    required = [[full ^ (1 << i) for i in range(height)] for _ in range(width)]
    used_rows, used_cols, checked = set(), set(), {}
    total = 0
    for block in blocks:
        if type(block) is not dict or set(block) != {'rows', 'columns', 'template'}:
            raise ValueError('Invalid component')
        rows, cols, index = block['rows'], block['columns'], block['template']
        if type(index) is not int or not 0 <= index < len(tables):
            raise ValueError('Invalid template reference')
        for local, seen, size in ((rows, used_rows, height), (cols, used_cols, width)):
            if (type(local) is not list or not local or any(type(v) is not int or not 0 <= v < size for v in local)
                    or len(set(local)) != len(local) or seen.intersection(local)):
                raise ValueError('Overlapping or malformed mapping')
            seen.update(local)
        key = index, len(rows), len(cols)
        if key not in checked:
            with matching.cells.workspace(meter):
                checked[key] = check_table(tables[index], len(rows), len(cols), meter)
        total += checked[key]
        for j, pairs in zip(cols, tables[index]['pairs']):
            for u, v in pairs:
                a, b = rows[u], rows[v]
                required[j][a] &= ~(1 << b)
                required[j][b] &= ~(1 << a)
                meter.visit('bind_frontier_pair', 4 + 2 * words)
    if len({index for index, _, _ in checked}) != len(tables):
        raise ValueError('Unused frontier template')
    if total + width >= height:
        raise ValueError('Insufficient frontier deficit')
    # Every pair outside the certified relaxation must actually be excluded.
    for raw in source:
        meter.visit('check_frontier_source', 2 + len(raw))
        if any(type(v) is not int or not v for v in raw):
            raise ValueError('Invalid literal')
        if len(raw) != 2:
            with prior.cut.scratch(meter, 4 * len(raw) + 2):
                meter.visit('check_frontier_demand', (4 + len(raw).bit_length()) * len(raw))
                items = set(raw)
                if any(-v in items for v in items):
                    continue
                if len(items) != 2:
                    demands.discard(tuple(sorted(items)))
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
            meter.visit('check_frontier_exclusion', 5 + 2 * words)
    meter.visit('finish_frontier_binding', (1 + words) * height * width)
    if demands or any(any(column) for column in required):
        raise ValueError('Missing source demand or exclusion')


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof, dict) and proof.get('format') == FORMAT:
        with matching.cells.workspace(meter):
            check_deficit(source, proof, meter)
        return 'unsat'
    return previous.check(source, proof, meter, depth)


def decide(source, meter, depth=matching.DEPTH):
    mode, proof = propose(source, meter, depth)
    verdict = 'open' if proof is None else check(source, proof, meter, depth)
    return mode, matching.cells.Answer(verdict, proof)
