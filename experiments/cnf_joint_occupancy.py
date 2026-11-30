"""Join two resource occupancy families and match the remaining ordinary demands."""
from collections import Counter
from itertools import combinations, product

from experiments import cnf_exceptional_resource as previous

matching = previous.matching
prior = matching.prior
FORMAT = 'cnf-two-resource-occupancies-v1'


def layout(source, meter):
    """Peel regular columns, then color exclusion components opposite across each row."""
    meter.visit('joint_normalize', prior.canonical_cost(source))
    clauses = prior.capacity.canonical(source, Counter())
    rows = [c for c in clauses if len(c) >= 3]
    height = len(rows)
    if height < 3 or any(len(r) != len(rows[0]) for r in rows):
        return None
    width = len(rows[0])
    owner = {lit: i for i, row in enumerate(rows) for lit in row}
    names = {abs(v) for c in source for v in c}
    if len(names) != height * width or {abs(v) for v in owner} != names:
        return None
    neighbors = {v: set() for v in owner}
    for c in clauses:
        meter.visit('joint_clause', 2 + len(c))
        if len(c) >= 3:
            continue
        if len(c) != 2:
            return None
        a, b = -c[0], -c[1]
        if a not in owner or b not in owner or owner[a] == owner[b]:
            return None
        neighbors[a].add(b)
        neighbors[b].add(a)

    matrix = [[] for _ in rows]
    seen, parts, supports = set(), [], {}
    remaining = 0
    for start in owner:
        if start in seen:
            continue
        seen.add(start)
        stack, component = [start], []
        while stack:
            v = stack.pop()
            component.append(v)
            meter.visit('joint_component', 4 + 2 * len(neighbors[v]))
            for w in neighbors[v]:
                if w not in seen:
                    seen.add(w)
                    stack.append(w)
        if len({owner[v] for v in component}) != len(component):
            return None
        degree = sum(len(neighbors[v]) for v in component)
        if len(component) != height or degree < height * (height - 1) - 2:
            remaining += len(component)
            if remaining > 2 * height:
                return None
            parts.append(component)
            continue
        ends = tuple(sorted(owner[v] for v in component if len(neighbors[v]) < height - 1))
        if ends:
            supports.setdefault(ends, len(matrix[0]))
        for v in component:
            matrix[owner[v]].append(v)

    count = width - len(matrix[0])
    if count not in (1, 2):
        return None
    slots = [[] for _ in rows]
    for index, part in enumerate(parts):
        for v in part:
            slots[owner[v]].append((index, v))
    if any(len(row) != count for row in slots):
        return None
    color = [0] * len(parts)
    if count == 2:
        opposite = [[] for _ in parts]
        for (a, _), (b, _) in slots:
            opposite[a].append(b)
            opposite[b].append(a)
        color = [-1] * len(parts)
        for index in range(len(parts)):
            if color[index] >= 0:
                continue
            color[index] = 0
            stack = [index]
            while stack:
                i = stack.pop()
                meter.visit('orient_parts', 2 + 3 * len(opposite[i]))
                for j in opposite[i]:
                    if color[j] < 0:
                        color[j] = 1 - color[i]
                        stack.append(j)
                    elif color[i] == color[j]:
                        return None

    words = (height + 63) // 64
    meter.reserve(count * height * words)
    conflicts = [[0] * height for _ in range(count)]
    for i, row in enumerate(slots):
        for index, v in sorted(row, key=lambda entry: color[entry[0]]):
            matrix[i].append(v)
            meter.visit('exception_masks', 1 + words * len(neighbors[v]))
            conflicts[color[index]][i] = sum(1 << owner[w] for w in neighbors[v])
    return matrix, supports, conflicts


def occupancy_family(conflicts, meter):
    """Extend maximal compatible sets on a prefix, then discard dominated subsets."""
    height = len(conflicts)
    words = (height + 63) // 64
    with matching.cells.workspace(meter):
        groups = [0]
        meter.reserve(words + 1)
        for i, forbidden in enumerate(conflicts):
            old_words = (1 + words) * len(groups)
            with prior.cut.scratch(meter, 8 * old_words + 8):
                meter.visit('extend_occupancies', (4 + 4 * words + len(groups).bit_length()) * len(groups))
                candidates = set(groups)
                candidates.update((group & ~forbidden) | (1 << i) for group in groups)
                kept = []
                for mask in sorted(candidates, key=lambda m: (-m.bit_count(), m)):
                    for other in kept:
                        meter.visit('subsume_occupancy', 1 + words)
                        if mask & other == mask:
                            break
                    else:
                        kept.append(mask)
            meter.release(old_words)
            groups = kept
            meter.reserve((1 + words) * len(groups))
        return groups


def verify_family(groups, conflicts, meter):
    """An extension-closed cover contains every feasible set, by induction on size."""
    height = len(conflicts)
    words = (height + 63) // 64
    if type(groups) is not list or not groups:
        raise ValueError('Missing occupancy family')
    for mask in groups:
        if type(mask) is not int or mask <= 0 or mask.bit_length() > height:
            raise ValueError('Invalid occupancy')
    for i, forbidden in enumerate(conflicts):
        meter.visit('index_occupancies', (2 + words) * len(groups))
        bit = 1 << i
        containing = [mask for mask in groups if mask & bit]
        if not containing or any(mask & forbidden for mask in containing):
            raise ValueError('Uncovered demand or conflicting occupants')
        for mask in groups:
            if mask & bit:
                continue
            extension = (mask & ~forbidden) | bit
            for target in containing:
                meter.visit('check_extension', 2 + words)
                if target & extension == extension:
                    break
            else:
                raise ValueError('Missing compatible extension')


def residuals(families, supports, height, meter):
    """For identical surviving matching edges, retain the largest covered union."""
    result = {}
    for left, right in product(*families):
        meter.visit('occupancy_join')
        meter.visit('union_masks', 2 + 2 * ((height + 63) // 64))
        union = left | right
        edges = previous.active_pairs(supports, union, height, meter)
        covered = union.bit_count()
        if edges not in result:
            meter.reserve(8 + 2 * len(edges))
        elif result[edges][0] >= covered:
            continue
        result[edges] = covered, left, right
    meter.visit('residual_classes', len(result))
    return result


def lift(matrix, supports, left, right, pairs):
    regular = len(matrix[0]) - 2
    chosen = {}
    for i in range(len(matrix)):
        if left & (1 << i):
            chosen[i] = regular
        elif right & (1 << i):
            chosen[i] = regular + 1
    occupied = set()
    for a, b in pairs:
        col = supports[a, b]
        chosen[a] = chosen[b] = col
        occupied.add(col)
    free = (j for j in range(regular) if j not in occupied)
    for i in range(len(matrix)):
        if i not in chosen:
            chosen[i] = next(free)
    values = {abs(lit): (lit > 0) == (chosen[i] == j)
              for i, row in enumerate(matrix) for j, lit in enumerate(row)}
    names = sorted(values)
    return dict(format=prior.cut.witness.FORMAT, names=names, values=[values[n] for n in names])


def bipartite_split(conflicts, meter):
    """A bipartition of all exclusions gives a model using just two columns."""
    height = len(conflicts[0])
    colors = [-1] * height
    words = (height + 63) // 64
    for start in range(height):
        if colors[start] >= 0:
            continue
        colors[start] = 0
        pending = [start]
        while pending:
            i = pending.pop()
            adjacent = conflicts[0][i] | conflicts[1][i]
            meter.visit('color_exclusions', 2 + words)
            while adjacent:
                bit = adjacent & -adjacent
                adjacent ^= bit
                j = bit.bit_length() - 1
                meter.visit('color_edge', 3 + 3 * words)
                if colors[j] == -1:
                    colors[j] = 1 - colors[i]
                    pending.append(j)
                elif colors[j] == colors[i]:
                    return None
    left = sum(1 << i for i, color in enumerate(colors) if color == 0)
    return left, ((1 << height) - 1) ^ left


def joint_evidence(matrix, supports, conflicts, meter, try_coloring=True):
    height, regular = len(matrix), len(matrix[0]) - 2
    lift_cost = prior.source_size(matrix) * (6 + (height * (regular + 2)).bit_length())
    if try_coloring:
        split = bipartite_split(conflicts, meter)
        if split is not None:
            meter.visit('joint_model', lift_cost)
            return 'colored-model', lift(matrix, supports, *split, [])
    families = []
    for graph in conflicts:
        groups = occupancy_family(graph, meter)
        meter.reserve((1 + (height + 63) // 64) * len(groups))
        families.append(groups)
    barriers = set()
    for edges, (covered, left, right) in residuals(families, supports, height, meter).items():
        meter.visit('joint_matching_call')
        pairs, barrier = previous.residual_matching(edges, height - regular - covered, meter)
        if barrier is None:
            meter.visit('joint_model', lift_cost)
            return 'joint-model', lift(matrix, supports, left, right, pairs)
        if barrier not in barriers:
            meter.reserve(4 + 2 * len(barrier))
            barriers.add(barrier)
    return 'joint-deficit', dict(format=FORMAT, matrix=matrix, families=families,
                                 barriers=[list(b) for b in sorted(barriers)])


def propose(source, meter, depth=matching.DEPTH, *, try_coloring=True):
    mode, proof = matching.structural_evidence(source, meter)
    if proof is None:
        with matching.cells.workspace(meter):
            meter.reserve(12 * prior.source_size(source) + 16)
            found = layout(source, meter)
            if found is not None:
                matrix, supports, conflicts = found
                meter.reserve(12 * prior.source_size(matrix) + 32 * len(matrix) + 16)
                if len(conflicts) == 2:
                    mode, proof = joint_evidence(matrix, supports, conflicts, meter, try_coloring)
                else:
                    if not supports:
                        mode, proof = 'exception-capacity', previous.capacity_cover(matrix, conflicts[0], meter)
                    if proof is None:
                        mode, proof = previous.conditioned(matrix, supports, conflicts[0], meter, reuse=True)
    if proof is None:
        engine = matching.cells.CellSolver(source, meter)
        mode, proof = 'search', prior.solve_cell(engine, [], depth, meter).evidence
    if proof is not None:
        words = evidence_words(proof)
        meter.reserve(words)
        meter.visit('retain_evidence', words)
    return mode, proof


def evidence_words(proof):
    if isinstance(proof, dict) and proof.get('format') == FORMAT:
        height = len(proof['matrix'])
        return (12 + prior.source_size(proof['matrix']) + prior.source_size(proof['barriers'])
                + sum(len(g) for g in proof['families']) * (1 + (height + 63) // 64))
    return previous.evidence_words(proof)


def check_joint(source, proof, meter):
    if set(proof) != {'format', 'matrix', 'families', 'barriers'}:
        raise ValueError('Invalid joint certificate fields')
    matrix, families, barriers = proof['matrix'], proof['families'], proof['barriers']
    if (type(matrix) is not list or not matrix or type(matrix[0]) is not list
            or type(families) is not list or len(families) != 2 or type(barriers) is not list):
        raise ValueError('Invalid joint certificate')
    height, width = len(matrix), len(matrix[0])
    if width < 3 or height <= width or not barriers:
        raise ValueError('No possible strict rectangular deficit')
    words = (height + 63) // 64
    meter.reserve(10 * (prior.source_size(source) + height * (width + 1)) + 2 * height * words + 16)
    meter.visit('check_matrix', prior.canonical_cost(source) + height * width * (4 + width.bit_length()))
    source_rows = set(prior.capacity.canonical(source, Counter()))
    names = set()
    for row in matrix:
        if (type(row) is not list or len(row) != width or any(type(v) is not int or not v for v in row)
                or tuple(sorted(row)) not in source_rows):
            raise ValueError('Missing demand')
        names.update(abs(v) for v in row)
    if len(names) != height * width:
        raise ValueError('Demand variables overlap')
    for barrier in barriers:
        if (type(barrier) is not list or len(barrier) > height
                or any(type(i) is not int or not 0 <= i < height for i in barrier)
                or len(set(barrier)) != len(barrier)):
            raise ValueError('Invalid joint barrier')

    regular = width - 2
    edges = set()
    conflicts = [[0] * height for _ in range(2)]
    for j, column in enumerate(zip(*matrix)):
        missing = None
        for (a, x), (b, y) in combinations(enumerate(column), 2):
            meter.visit('source_pair', 4 + (2 * words if j >= regular else 0))
            excluded = (min(-x, -y), max(-x, -y)) in source_rows
            if j >= regular:
                if excluded:
                    conflicts[j - regular][a] |= 1 << b
                    conflicts[j - regular][b] |= 1 << a
            elif not excluded:
                if missing is not None:
                    raise ValueError('Multiple exceptions in an ordinary column')
                missing = a, b
        if missing is not None:
            edges.add(missing)

    for groups, graph in zip(families, conflicts):
        if type(groups) is not list:
            raise ValueError('Invalid occupancy family')
        with prior.cut.scratch(meter, 2 * len(groups) + 8):
            verify_family(groups, graph, meter)
    # Reconstruct each obligation directly from its actual outside vertex set.
    # Equal surviving edges share a bound; isolated vertices affect only the threshold.
    bounds = {}
    meter.visit('order_residual_edges', len(edges) * (1 + len(edges).bit_length()))
    ordered_edges = sorted(edges)
    for left, right in product(*families):
        outside = ((1 << height) - 1) ^ (left | right)
        meter.visit('check_join', (3 + 3 * words) * (1 + len(edges)))
        surviving = tuple((a, b) for a, b in ordered_edges if outside & (1 << a) and outside & (1 << b))
        required = outside.bit_count() - regular
        if surviving not in bounds:
            vertices = sorted({v for e in surviving for v in e})
            index = {v: i for i, v in enumerate(vertices)}
            graph = matching.demand_graph(len(vertices), ((index[a], index[b]) for a, b in surviving))
            upper = len(vertices) // 2
            for barrier in barriers:
                meter.visit('project_barrier', 1 + len(barrier))
                projected = [index[i] for i in barrier if i in index]
                upper = min(upper, matching.matching_bound(graph, projected, meter))
            meter.reserve(4 + 2 * len(surviving))
            bounds[surviving] = upper
        if bounds[surviving] >= required:
            raise ValueError('Unproved joint occupancy deficit')


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof, dict) and proof.get('format') == FORMAT:
        with matching.cells.workspace(meter):
            check_joint(source, proof, meter)
        return 'unsat'
    return previous.check(source, proof, meter, depth)


def decide(source, meter, depth=matching.DEPTH):
    mode, proof = propose(source, meter, depth)
    verdict = 'open' if proof is None else check(source, proof, meter, depth)
    return mode, matching.cells.Answer(verdict, proof)
