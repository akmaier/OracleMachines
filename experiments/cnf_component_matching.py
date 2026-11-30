"""Combine independently checked matching, split-matching and frontier optima."""
from itertools import combinations

from experiments import cnf_pair_resource_split as split

pairs = split.previous
frontier, components, matching, prior = pairs.frontier, split.components, split.matching, split.prior
FORMAT = 'cnf-component-packing-optima-v1'


def matching_optimum(domains, pivot, width, meter):
    """Keep the best packing and a cover for every eligible matching branch."""
    types = sorted(domains)
    offset = len(types)
    n = offset + width
    edge_count = sum(map(len, domains.values()))
    meter.reserve(18*n + 4*edge_count + 16)
    meter.visit('component_graph', (4 + offset.bit_length()) * n + 4 * edge_count)
    graph = matching.demand_graph(n, ((i, offset+j) for i, p in enumerate(types) for j in domains[p]))
    common = [i for i, p in enumerate(types) if pivot is None or set(p).isdisjoint(pivot)]
    extra_sets = [[]]
    pivot_index = None
    if pivot is not None:
        pivot_index = types.index(pivot)
        extra_sets = [[i for i, p in enumerate(types) if p != pivot and not set(p).isdisjoint(pivot)], [pivot_index]]

    def extend(mate, roots, count):
        for i in roots:
            if count == width:
                break
            if matching.augment(graph, mate, i, meter):
                count += 1
        return count

    base = [-1] * n
    common_count = extend(base, common, 0)
    best, packing, bounds = -1, None, []
    for extra in extra_sets:
        meter.visit('local_branch', n)
        mate = base.copy()
        gain = extend(mate, extra, common_count)
        bound = split.cover(graph, mate, common + extra, offset, meter)
        if len(bound['pairs']) + len(bound['columns']) != gain:
            raise AssertionError('Mismatched local cover')
        bounds.append(bound)
        if gain > best:
            best, packing = gain, [0] * width
            for i, (a, b) in enumerate(types):
                if mate[i] >= 0:
                    packing[mate[i] - offset] = (1 << a) | (1 << b)
    return best, packing, dict(pivot=pivot_index, covers=bounds)


def compile_local(signature, meter):
    n, columns = signature
    order = list(range(len(columns)))
    pivot = None
    domains = pairs.pair_domains(columns, n, meter)
    if domains is None:
        found = split.find_split(columns, n, meter)
        if found is not None:
            pivot, domains = found
    if domains is None:
        meter.visit('local_frontier')
        order, best, packing, layers = frontier.optimize(signature, meter)
        upper = dict(layers=[list(map(list, layer.items())) for layer in layers])
    else:
        meter.visit('local_matching' if pivot is None else 'local_split')
        best, packing, upper = matching_optimum(domains, pivot, len(columns), meter)
    upper['pairs'] = [[list(p) for p in columns[j]] for j in order]
    return best, order, dict(packing=packing, upper=upper)


def template_words(template):
    upper = template['upper']
    size = 10 + sum(1 + (m.bit_length()+63)//64 for m in template['packing'])
    size += sum(3 + 3*len(col) for col in upper['pairs'])
    if 'layers' in upper:
        return size + sum(2 + sum(3 + (m.bit_length()+63)//64 for m, _ in layer) for layer in upper['layers'])
    return size + sum(5 + len(c['pairs']) + len(c['columns']) for c in upper['covers'])


def local_evidence(matrix, columns, parts, source, meter, reuse):
    size = len(matrix) + len(columns) + sum(map(len, columns))
    meter.reserve(24 * size)
    savings, selected = 0, {}
    cache, templates, blocks = {}, [], []
    for rows, cols in parts:
        with matching.cells.workspace(meter):
            signature, rows, cols = components.describe(rows, cols, columns, meter)
        if signature in cache:
            meter.visit('local_reuse')
            index, optimum, order = cache[signature]
        else:
            with matching.cells.workspace(meter):
                optimum, order, template = compile_local(signature, meter)
                words = template_words(template)
                meter.reserve(words)
                meter.visit('emit_local_optimum', words)
            meter.reserve(words)
            index = len(templates)
            templates.append(template)
            if reuse:
                cache[signature] = index, optimum, order
        cols = [cols[j] for j in order]
        blocks.append(dict(rows=rows, columns=cols, template=index))
        savings += optimum
        for j, mask in zip(cols, templates[index]['packing']):
            if not mask:
                continue
            # One anchor paired with each other clique member assigns the entire
            # group to one resource in the existing source-model constructor.
            bit = mask & -mask
            anchor = rows[bit.bit_length()-1]
            mask ^= bit
            while mask:
                meter.visit('lift_local_member', 4 + (len(rows)+63)//64)
                bit = mask & -mask
                selected[anchor, rows[bit.bit_length()-1]] = j
                mask ^= bit
    if len(columns) + savings >= len(matrix):
        return 'component-model', pairs.source_model(matrix, selected, source, meter)
    return 'component-deficit', dict(format=FORMAT, matrix=matrix, blocks=blocks, templates=templates)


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
                    chosen, bound = pairs.match_resources(domains, width, height-width, meter)
                    if bound is None:
                        mode, proof = 'pair-resource-model', pairs.source_model(matrix, chosen, source, meter)
                    else:
                        mode, proof = 'pair-resource-deficit', pairs.capacity_core(matrix, domains, bound, meter)
            if proof is None:
                with matching.cells.workspace(meter):
                    found_split = split.find_split(columns, height, meter)
                    if found_split is not None:
                        pivot, domains = found_split
                        mode, proof = split.solve_split(matrix, domains, pivot, source, meter, True)
            if proof is None:
                parts = components.components(columns, True, meter)
                if len(parts) > 1:
                    mode, proof = local_evidence(matrix, columns, parts, source, meter, reuse)
                else:
                    mode, proof = frontier.evidence(matrix, columns, source, meter, 'ordered', None)
    if proof is None:
        return pairs.stars.propose(source, meter, depth)
    words = evidence_words(proof)
    meter.reserve(words)
    meter.visit('retain_evidence', words)
    return mode, proof


def evidence_words(proof):
    if not isinstance(proof, dict) or proof.get('format') != FORMAT:
        return split.evidence_words(proof)
    return (14 + prior.source_size(proof['matrix']) + sum(template_words(t) for t in proof['templates'])
            + sum(5 + len(b['rows']) + len(b['columns']) for b in proof['blocks']))


def check_template(template, n, width, meter):
    if type(template) is not dict or set(template) != {'upper', 'packing'}:
        raise ValueError('Malformed local template')
    upper, packing = template['upper'], template['packing']
    if (type(upper) is not dict or type(upper.get('pairs')) is not list or len(upper['pairs']) != width
            or type(packing) is not list or len(packing) != width):
        raise ValueError('Wrong number of local resources')
    domains = {}
    occupied = gain = 0
    words = (n+63)//64
    for j, (column, used) in enumerate(zip(upper['pairs'], packing)):
        if (type(column) is not list or type(used) is not int or used < 0 or used.bit_length() > n
                or used & occupied or used.bit_count() == 1):
            raise ValueError('Invalid local packing')
        allowed = set()
        meter.reserve(4 + 8 * len(column))
        for p in column:
            if (type(p) is not list or len(p) != 2 or any(type(v) is not int for v in p)
                    or not 0 <= p[0] < p[1] < n or tuple(p) in allowed):
                raise ValueError('Invalid or repeated permitted pair')
            pair = tuple(p)
            allowed.add(pair)
            domains.setdefault(pair, []).append(j)
        members = [v for v in range(n) if used & (1 << v)]
        meter.visit('check_local_packing', (3 + words)*n + 5*len(column) + len(members)**2)
        if any(p not in allowed for p in combinations(members, 2)):
            raise ValueError('Selected group is not a clique')
        occupied |= used
        gain += max(0, len(members)-1)
    if 'layers' in upper:
        ceiling = frontier.check_table(upper, n, width, meter)
    else:
        if set(upper) != {'pivot', 'covers', 'pairs'}:
            raise ValueError('Unknown local upper bound')
        meter.visit('index_local_bound', (5 + len(domains).bit_length()) * len(domains) + width)
        types = sorted(domains)
        pivot, covers = upper['pivot'], upper['covers']
        if pivot is not None and (type(pivot) is not int or not 0 <= pivot < len(types)):
            raise ValueError('Invalid split pair')
        regular = [i for i in range(len(types)) if i != pivot]
        if len({v for i in regular for v in types[i]}) != 2 * len(regular):
            raise ValueError('Overlapping regular pair types')
        branches = [regular]
        if pivot is not None:
            branches.append([i for i, p in enumerate(types) if i == pivot or set(p).isdisjoint(types[pivot])])
        if type(covers) is not list or len(covers) != len(branches):
            raise ValueError('Missing local cover')
        ceiling = 0
        for active, cover in zip(branches, covers):
            if type(cover) is not dict or set(cover) != {'pairs', 'columns'}:
                raise ValueError('Malformed local cover')
            left, right = cover['pairs'], cover['columns']
            active_set = set(active)
            if (type(left) is not list or type(right) is not list
                    or any(type(i) is not int or i not in active_set for i in left)
                    or any(type(j) is not int or not 0 <= j < width for j in right)
                    or len(set(left)) != len(left) or len(set(right)) != len(right)):
                raise ValueError('Invalid cover vertices')
            covered_pairs, covered_columns = set(left), set(right)
            for i in active:
                meter.visit('check_local_cover', 4 + 3*len(domains[types[i]]))
                if i not in covered_pairs and any(j not in covered_columns for j in domains[types[i]]):
                    raise ValueError('Uncovered pair-resource incidence')
            ceiling = max(ceiling, len(left) + len(right))
    if ceiling != gain:
        raise ValueError('Local upper bound and exhibited savings disagree')
    return gain


def check_composition(source, proof, meter):
    """Check disjoint maps and every exclusion outside the submitted local graphs."""
    if (type(proof) is not dict or set(proof) != {'format', 'matrix', 'blocks', 'templates'}
            or proof['format'] != FORMAT):
        raise ValueError('Malformed component certificate')
    matrix, blocks, templates = proof['matrix'], proof['blocks'], proof['templates']
    if (type(matrix) is not list or not matrix or type(matrix[0]) is not list or type(blocks) is not list
            or type(templates) is not list or type(source) not in (tuple, list)):
        raise ValueError('Missing demand matrix or component maps')
    height, width = len(matrix), len(matrix[0])
    if height <= width or width < 3:
        raise ValueError('No rectangular shortage possible')
    words = (height+63)//64
    meter.reserve((16 + words)*height*width + 12*(height + width + len(templates)))
    meter.visit('bind_component_matrix', height*width*(5 + width.bit_length() + words))
    positions, pending = {}, set()
    for i, row in enumerate(matrix):
        if type(row) is not list or len(row) != width or any(type(v) is not int or not v for v in row):
            raise ValueError('Invalid signed demand')
        pending.add(tuple(sorted(row)))
        for j, v in enumerate(row):
            positions[-v] = j, i
    if len({abs(v) for v in positions}) != height*width:
        raise ValueError('Repeated demand variable')

    missing = [[(1 << i)-1 for i in range(height)] for _ in range(width)]
    used_rows, used_cols, checked = set(), set(), {}
    total = 0
    for block in blocks:
        if type(block) is not dict or set(block) != {'rows', 'columns', 'template'}:
            raise ValueError('Malformed component')
        rows, cols, index = block['rows'], block['columns'], block['template']
        if type(index) is not int or not 0 <= index < len(templates):
            raise ValueError('Invalid template reference')
        for local, seen, size in ((rows, used_rows, height), (cols, used_cols, width)):
            if (type(local) is not list or not local or any(type(v) is not int or not 0 <= v < size for v in local)
                    or len(set(local)) != len(local) or seen.intersection(local)):
                raise ValueError('Overlapping or invalid component mapping')
            seen.update(local)
        key = index, len(rows), len(cols)
        if key not in checked:
            with matching.cells.workspace(meter):
                checked[key] = check_template(templates[index], len(rows), len(cols), meter)
        total += checked[key]
        for j, allowed in zip(cols, templates[index]['upper']['pairs']):
            for u, v in allowed:
                a, b = sorted((rows[u], rows[v]))
                missing[j][b] &= ~(1 << a)
                meter.visit('bind_local_pair', 4 + words)
    if len({index for index, _, _ in checked}) != len(templates) or width + total >= height:
        raise ValueError('Unused template or insufficient total deficit')

    for raw in source:
        if type(raw) not in (tuple, list) or any(type(v) is not int or not v for v in raw):
            raise ValueError('Invalid source clause')
        meter.visit('check_composed_source', 2 + len(raw))
        if len(raw) != 2:
            with prior.cut.scratch(meter, 4*len(raw) + 2):
                meter.visit('normalize_composed_clause', (4 + len(raw).bit_length()) * len(raw))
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
            a, b = sorted((left[1], right[1]))
            missing[left[0]][b] &= ~(1 << a)
            meter.visit('bind_composed_exclusion', 4 + words)
    if pending or any(any(col) for col in missing):
        raise ValueError('Missing source demand or exclusion')


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof, dict) and proof.get('format') == FORMAT:
        with matching.cells.workspace(meter):
            check_composition(source, proof, meter)
        return 'unsat'
    return split.check(source, proof, meter, depth)


def decide(source, meter, depth=matching.DEPTH, *, reuse=True):
    mode, proof = propose(source, meter, depth, reuse=reuse)
    verdict = 'open' if proof is None else check(source, proof, meter, depth)
    return mode, matching.cells.Answer(verdict, proof)
