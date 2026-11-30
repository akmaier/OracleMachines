"""Compose exact savings from components of permitted resource sharing."""
from itertools import chain, combinations, permutations, product

from experiments import cnf_star_resources as previous

matching, prior = previous.matching, previous.prior
FORMAT = 'cnf-resource-component-bounds-v1'


def layout(source, meter):
    """Recover spanning exclusion components with one signed choice in every row."""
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
    if len(columns) != width:
        return None
    unusual, nonstar = 0, False
    for col in columns.values():
        meter.visit('column_degrees', height * (5 + words))
        # Cells were scanned in row order, so this also excludes repeated demands.
        if len(col) != height or any(cell // width != i for i, cell in enumerate(col)):
            return None
        deficits = [height - 1 - masks[cell].bit_count() for cell in col]
        missing = sum(deficits) // 2
        unusual += missing > 1
        nonstar |= max(deficits) < missing
    if unusual <= 2 or not nonstar:
        return None
    # Identical columns describe ordinary graph coloring. Its compact source
    # search avoids listing all independent vertex sets on sparse graphs.
    ordered_columns = list(columns.values())
    first = ordered_columns[0]
    meter.visit('compare_columns', count * (1 + words))
    if all(all(masks[a] == masks[b] for a, b in zip(first, col)) for col in ordered_columns[1:]):
        return None

    matrix = [[] for _ in range(height)]
    edges = []
    for col in columns.values():
        pairs = []
        for i, cell in enumerate(col):
            matrix[i].append(literals[cell])
            # Only rows before i are needed. Repeated binary clauses set the same bit.
            allowed = ((1 << i) - 1) & ~masks[cell]
            while allowed:
                bit = allowed & -allowed
                allowed ^= bit
                meter.reserve(3)
                meter.visit('sharing_edge', 3 + 3 * words)
                pairs.append((bit.bit_length() - 1, i))
        edges.append(pairs)
    return matrix, edges


def components(edges, factor, meter):
    """Join resources that touch the same demand in at least one permitted pair."""
    by_row = {}
    for j, pairs in enumerate(edges):
        for a, b in pairs:
            meter.visit('index_incidence', 4)
            by_row.setdefault(a, set()).add(j)
            by_row.setdefault(b, set()).add(j)
    active = {j for j, pairs in enumerate(edges) if pairs}
    if not factor:
        return [(sorted(by_row), sorted(active))] if active else []
    groups = []
    for start in range(len(edges)):
        if start not in active:
            continue
        active.remove(start)
        pending, rows, columns = [start], set(), []
        while pending:
            j = pending.pop()
            columns.append(j)
            for pair in edges[j]:
                for v in pair:
                    meter.visit('component_incidence')
                    if v in rows:
                        continue
                    rows.add(v)
                    for other in by_row[v]:
                        meter.visit('component_neighbor')
                        if other in active:
                            active.remove(other)
                            pending.append(other)
        groups.append((sorted(rows), sorted(columns)))
    return groups


def describe(rows, columns, edges, meter):
    """Bind row and column names to an exact local edge description."""
    size = len(rows) + len(columns) + sum(len(edges[j]) for j in columns)
    meter.visit('profile_rows', size * (5 + size.bit_length()))
    profile = {v: [] for v in rows}
    for j in columns:
        degrees = {}
        for a, b in edges[j]:
            degrees[a] = degrees.get(a, 0) + 1
            degrees[b] = degrees.get(b, 0) + 1
        for v, degree in degrees.items():
            profile[v].append((len(edges[j]), degree))
    classes = {}
    for v in rows:
        classes.setdefault(tuple(sorted(profile[v])), []).append(v)
    classes = [classes[key] for key in sorted(classes)]
    trials = 1
    for group in classes:
        for i in range(2, len(group) + 1):
            trials *= i
            if trials > 24:
                break
        if trials > 24:
            break
    if trials <= 24:
        meter.reserve(3 * trials * (len(rows) + 1))
        orders = (tuple(chain.from_iterable(parts)) for parts in product(*(permutations(g) for g in classes)))
    else:
        orders = (tuple(chain.from_iterable(classes)),)
    best = None
    for order in orders:
        meter.visit('describe_component', size * (4 + size.bit_length()))
        index = {v: i for i, v in enumerate(order)}
        local = []
        for j in columns:
            pairs = tuple(sorted((min(index[a], index[b]), max(index[a], index[b])) for a, b in edges[j]))
            local.append((pairs, j))
        local.sort()
        signature = tuple(pairs for pairs, _ in local)
        if best is None or signature < best:
            best = signature
            mapped_rows = list(order)
            mapped_cols = [j for _, j in local]
    return (len(rows), best), mapped_rows, mapped_cols


def options(pairs, n, meter):
    """Generate each permitted clique of size at least two by its increasing row order."""
    neighbors = [0] * n
    for a, b in pairs:
        neighbors[a] |= 1 << b
    words = (n + 63) // 64
    stack = [(1 << a, neighbors[a]) for a in range(n) if neighbors[a]]
    result = []
    while stack:
        chosen, candidates = stack.pop()
        while candidates:
            bit = candidates & -candidates
            candidates ^= bit
            extended = chosen | bit
            meter.visit('extend_clique', 5 + 6 * words)
            meter.reserve(4 + 3 * words)
            result.append(extended)
            later = candidates & neighbors[bit.bit_length() - 1]
            if later:
                stack.append((extended, later))
    return result


def optimize(signature, meter):
    """A layer maps occupied rows to the greatest savings attainable so far."""
    n, columns = signature
    words = (n + 63) // 64
    layers, choices = [{0: 0}], []
    for pairs in columns:
        groups = options(pairs, n, meter)
        choices.append(groups)
        before = layers[-1]
        meter.reserve((4 + words) * len(before))
        meter.visit('skip_resource', (2 + words) * len(before))
        after = before.copy()
        for mask, gain in before.items():
            for group in groups:
                meter.visit('packing_transition')
                meter.visit('packing_mask', 3 + 4 * words)
                if mask & group:
                    continue
                target = mask | group
                score = gain + group.bit_count() - 1
                if target not in after:
                    meter.reserve(4 + words)
                if score > after.get(target, -1):
                    after[target] = score
        layers.append(after)
    last = layers[-1]
    meter.visit('choose_optimum', (2 + words) * len(last))
    used = max(last, key=last.get)
    optimum = last[used]
    selected = [0] * len(columns)
    for j in reversed(range(len(columns))):
        score = layers[j+1][used]
        if layers[j].get(used) == score:
            continue
        for group in choices[j]:
            meter.visit('recover_group', 4 + 4 * words)
            if group & used == group and layers[j].get(used ^ group) == score - group.bit_count() + 1:
                selected[j] = group
                used ^= group
                break
        else:
            raise AssertionError('Missing packing predecessor')
    return optimum, selected, layers[1:]


def evidence(matrix, edges, source, meter, factor=True, reuse=True):
    height, width = len(matrix), len(matrix[0])
    size = height + width + sum(map(len, edges))
    meter.reserve(24 * size)
    cache, templates, blocks = {}, [], []
    assigned, savings = {}, 0
    for rows, cols in components(edges, factor, meter):
        meter.visit('packing_component')
        with matching.cells.workspace(meter):
            signature, rows, cols = describe(rows, cols, edges, meter)
        if reuse and signature in cache:
            index, optimum, selected = cache[signature]
            meter.visit('packing_reuse')
        else:
            index = len(templates)
            with matching.cells.workspace(meter):
                optimum, selected, layers = optimize(signature, meter)
                states = sum(map(len, layers))
                retained = (5 + (len(rows)+63)//64) * states + 3 * len(cols)
                meter.reserve(retained)
                meter.visit('encode_layers', 3 * states)
                table = [list(map(list, layer.items())) for layer in layers]
                del layers
            meter.reserve(retained)
            templates.append(table)
            if reuse:
                cache[signature] = index, optimum, selected
        savings += optimum
        blocks.append(dict(rows=rows, columns=cols, template=index))
        for col, group in zip(cols, selected):
            for i, v in enumerate(rows):
                if group & (1 << i):
                    assigned[v] = col
        meter.visit('map_groups', len(cols) * len(rows) * (1 + (len(rows)+63)//64))
    if height - savings > width:
        return 'component-deficit', dict(format=FORMAT, matrix=matrix, blocks=blocks, tables=templates)
    used = set(assigned.values())
    free = (j for j in range(width) if j not in used)
    for i in range(height):
        if i not in assigned:
            assigned[i] = next(free)
    meter.visit('component_model', prior.source_size(source) * 2 + height * width * (6 + size.bit_length()))
    values = {abs(v): (v > 0) == (assigned[i] == j)
              for i, row in enumerate(matrix) for j, v in enumerate(row)}
    # Tautologies may introduce names outside the recovered matrix.
    for clause in source:
        for lit in clause:
            name = abs(lit)
            if name not in values:
                meter.reserve(6)
                values[name] = False
    names = sorted(values)
    return 'component-model', dict(format=prior.cut.witness.FORMAT, names=names, values=[values[v] for v in names])


def propose(source, meter, depth=matching.DEPTH, *, factor=True, reuse=True):
    proof = None
    with matching.cells.workspace(meter):
        found = layout(source, meter)
        if found is not None:
            mode, proof = evidence(*found, source, meter, factor, reuse)
    if proof is None:
        return previous.propose(source, meter, depth)
    words = evidence_words(proof)
    meter.reserve(words)
    meter.visit('retain_evidence', words)
    return mode, proof


def evidence_words(proof):
    if not isinstance(proof, dict) or proof.get('format') != FORMAT:
        return previous.evidence_words(proof)
    return (12 + prior.source_size(proof['matrix'])
            + sum(5 + len(b['rows']) + len(b['columns']) for b in proof['blocks'])
            + sum(2 + sum(2 + sum(3 + (mask.bit_length()+63)//64 for mask, _ in layer) for layer in table)
                  for table in proof['tables']))


def check_table(table, columns, n, meter):
    """Every feasible transition from a submitted upper bound must have a successor."""
    words = (n + 63) // 64
    if type(table) is not list or len(table) != len(columns):
        raise ValueError('Wrong number of resource layers')
    before = {0: 0}
    before_words = 0
    for pairs, layer in zip(columns, table):
        if type(layer) is not list or not layer:
            raise ValueError('Missing bound layer')
        after = {}
        for entry in layer:
            if type(entry) is not list or len(entry) != 2:
                raise ValueError('Malformed state')
            mask, bound = entry
            if (type(mask) is not int or mask < 0 or mask.bit_length() > n or mask in after
                    or type(bound) is not int or not 0 <= bound <= n):
                raise ValueError('Invalid state or bound')
            after[mask] = bound
        meter.reserve((4 + words) * len(after))
        meter.visit('read_bounds', (4 + words) * len(after))
        with matching.cells.workspace(meter):
            # Independent clique enumeration, extending prior cliques one vertex at a time.
            neighbors = [0] * n
            for a, b in pairs:
                neighbors[a] |= 1 << b
                neighbors[b] |= 1 << a
            cliques = [0]
            for i, adjacent in enumerate(neighbors):
                if not adjacent:
                    continue
                initial = len(cliques)
                for k in range(initial):
                    meter.visit('check_clique', 3 + 3 * words)
                    mask = cliques[k]
                    if not (mask & ~adjacent):
                        meter.reserve(words + 1)
                        cliques.append(mask | (1 << i))
            groups = [(s, s.bit_count()-1) for s in cliques if s.bit_count() >= 2]
            meter.reserve(3 * len(groups))
            for used, bound in before.items():
                if after.get(used, -1) < bound:
                    raise ValueError('Missing or insufficient skip bound')
                for group, gain in groups:
                    meter.visit('check_transition', 4 + 4 * words)
                    if not used & group and after.get(used | group, -1) < bound + gain:
                        raise ValueError('Missing or insufficient occupancy bound')
        if before_words:
            meter.release(before_words)
        before_words = (4 + words) * len(after)
        before = after
    return max(before.values())


def check_deficit(source, proof, meter):
    if set(proof) != {'format', 'matrix', 'blocks', 'tables'}:
        raise ValueError('Invalid component certificate fields')
    matrix, blocks, tables = proof['matrix'], proof['blocks'], proof['tables']
    if (type(matrix) is not list or not matrix or type(matrix[0]) is not list
            or type(blocks) is not list or type(tables) is not list):
        raise ValueError('Malformed component certificate')
    height, width = len(matrix), len(matrix[0])
    if height <= width or width < 3:
        raise ValueError('No rectangular deficit possible')
    words = (height + 63) // 64
    meter.reserve((14 + words) * height * width + 10 * height)
    positions, demands = {}, set()
    for i, row in enumerate(matrix):
        if type(row) is not list or len(row) != width or any(type(v) is not int or not v for v in row):
            raise ValueError('Malformed demand')
        demands.add(tuple(sorted(row)))
        for j, v in enumerate(row):
            positions[-v] = j, i
    if len({abs(v) for v in positions}) != height * width:
        raise ValueError('Repeated demand variable')
    excluded = [[0] * height for _ in range(width)]
    # Only matrix demands and within-column exclusions contribute to this refutation.
    # Additional clauses can be ignored, including exclusions between columns.
    for raw in source:
        meter.visit('read_bound_source', 2 + len(raw))
        if any(type(v) is not int or not v for v in raw):
            raise ValueError('Invalid source literal')
        if len(raw) != 2:
            with prior.cut.scratch(meter, 4 * len(raw) + 2):
                meter.visit('check_bound_demand', (4 + len(raw).bit_length()) * len(raw))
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
        if left is not None and right is not None and left[0] == right[0] and left[1] != right[1]:
            j, a = left
            b = right[1]
            meter.visit('bound_exclusion', 5 + 2 * words)
            excluded[j][a] |= 1 << b
            excluded[j][b] |= 1 << a
    if demands:
        raise ValueError('Missing source demand')

    row_map, col_map = {}, {}
    for k, block in enumerate(blocks):
        if (type(block) is not dict or set(block) != {'rows', 'columns', 'template'}
                or type(block['template']) is not int or not 0 <= block['template'] < len(tables)):
            raise ValueError('Invalid component reference')
        for field, mapping, limit in [('rows', row_map, height), ('columns', col_map, width)]:
            if type(block[field]) is not list or not block[field]:
                raise ValueError('Empty or invalid component mapping')
            for i, x in enumerate(block[field]):
                if type(x) is not int or not 0 <= x < limit or x in mapping:
                    raise ValueError('Overlapping or invalid component mapping')
                mapping[x] = k, i

    edges = [[[] for _ in b['columns']] for b in blocks]
    for j, column in enumerate(excluded):
        for a, b in combinations(range(height), 2):
            meter.visit('check_pair_binding', 5)
            if column[a] & (1 << b):
                continue
            if j not in col_map or a not in row_map or b not in row_map:
                raise ValueError('Uncovered permitted pair')
            k, c = col_map[j]
            if row_map[a][0] != k or row_map[b][0] != k:
                raise ValueError('Pair crosses submitted components')
            u, v = row_map[a][1], row_map[b][1]
            edges[k][c].append((min(u, v), max(u, v)))
            meter.reserve(3)
    total, bounds = 0, {}
    for block, local in zip(blocks, edges):
        index, n = block['template'], len(block['rows'])
        key = index, n, tuple(tuple(sorted(col)) for col in local)
        meter.visit('bind_template', (3 + n.bit_length()) * (1 + len(local) + sum(map(len, local))))
        if key not in bounds:
            meter.reserve(4 + len(local) + sum(map(len, local)))
            with matching.cells.workspace(meter):
                bounds[key] = check_table(tables[index], local, n, meter)
        total += bounds[key]
    if width + total >= height:
        raise ValueError('Component bounds permit enough savings')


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
