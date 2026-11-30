"""Condition one arbitrary resource and reuse matching on the remaining demands."""
from collections import Counter
from itertools import combinations

from experiments import cnf_rectangle_matching as matching

prior = matching.prior
FORMAT = 'cnf-exceptional-resource-cover-v1'


def layout(source, meter):
    """Peel spanning regular resources. The one choice left in each row forms the last column."""
    meter.visit('exception_normalize', prior.canonical_cost(source))
    clauses = prior.capacity.canonical(source, Counter())
    rows = [c for c in clauses if len(c) >= 3]
    height = len(rows)
    if height < 3 or any(len(r) != len(rows[0]) for r in rows):
        return None
    width = len(rows[0])
    owner = {lit: i for i, row in enumerate(rows) for lit in row}
    names = {abs(lit) for row in source for lit in row}
    if len(names) != height * width or {abs(lit) for lit in owner} != names:
        return None
    neighbors = {lit: set() for lit in owner}
    for c in clauses:
        meter.visit('exception_clause', 2 + len(c))
        if len(c) >= 3:
            continue
        if len(c) != 2:
            return None
        a, b = -c[0], -c[1]
        if a not in owner or b not in owner or owner[a] == owner[b]:
            return None
        neighbors[a].add(b)
        neighbors[b].add(a)

    seen, leftover = set(), []
    matrix, supports = [[] for _ in rows], {}
    for start in owner:
        if start in seen:
            continue
        seen.add(start)
        members, stack = [], [start]
        while stack:
            lit = stack.pop()
            members.append(lit)
            meter.visit('exception_component', 4 + 2 * len(neighbors[lit]))
            for other in neighbors[lit]:
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        if len({owner[v] for v in members}) < len(members):
            return None
        degrees = sum(len(neighbors[v]) for v in members)
        if len(members) != height or degrees < height * (height - 1) - 2:
            leftover.extend(members)
            if len(leftover) > height:
                return None
            continue
        ends = sorted(owner[v] for v in members if len(neighbors[v]) != height - 1)
        if ends:
            supports.setdefault(tuple(ends), len(matrix[0]))
        for lit in members:
            matrix[owner[lit]].append(lit)
    if len(leftover) != height or len({owner[v] for v in leftover}) != height:
        return None
    words = (height + 63) // 64
    meter.reserve(words * height)
    conflicts = [0] * height
    for lit in leftover:
        i = owner[lit]
        meter.visit('exception_masks', 1 + words * len(neighbors[lit]))
        matrix[i].append(lit)
        conflicts[i] = sum(1 << owner[v] for v in neighbors[lit])
    return matrix, supports, conflicts


def active_pairs(supports, allowed, height, meter):
    words = (height + 63) // 64
    meter.visit('restrict_pairs', 1 + (2 + 2 * words) * len(supports))
    return tuple((a,b) for a,b in supports if not allowed & ((1 << a) | (1 << b)))


def residual_matching(edges, required, meter):
    vertices = sorted({v for edge in edges for v in edge})
    index = {v:i for i,v in enumerate(vertices)}
    meter.visit('compact_graph', (4 + len(vertices).bit_length()) * (len(vertices) + len(edges)) + 1)
    graph = matching.demand_graph(len(vertices), ((index[a], index[b]) for a,b in edges))
    pairs, barrier = matching.select_pairs(graph, required, meter)
    if barrier is not None:
        return None, tuple(vertices[i] for i in barrier)
    return [(vertices[a],vertices[b]) for a,b in pairs], None


def assignment(matrix, supports, allowed, pairs):
    height, exceptional = len(matrix), len(matrix[0])-1
    chosen = {i:exceptional for i in range(height) if allowed & (1 << i)}
    occupied = set()
    for pair in pairs:
        a, b = pair
        chosen[a] = chosen[b] = supports[pair]
        occupied.add(supports[pair])
    free = (j for j in range(exceptional) if j not in occupied)
    for i in range(height):
        if i not in chosen:
            chosen[i] = next(free)
    values = {abs(lit): (lit > 0) == (chosen[i] == j)
              for i,row in enumerate(matrix) for j,lit in enumerate(row)}
    names = sorted(values)
    return dict(format=prior.cut.witness.FORMAT, names=names, values=[values[n] for n in names])


def capacity_cover(matrix, conflicts, meter):
    """With intact ordinary columns, partition exceptional choices into exclusion cliques."""
    height, regular = len(matrix), len(matrix[0]) - 1
    if height <= regular + 1:
        return None
    groups = []
    words = (height + 63) // 64
    for i, forbidden in enumerate(conflicts):
        for j, group in enumerate(groups):
            meter.visit('group_conflicts', 2 + 2 * words)
            if group & forbidden == group:
                groups[j] |= 1 << i
                break
        else:
            groups.append(1 << i)
            if regular + len(groups) >= height:
                return None
    meter.visit('emit_capacity', prior.source_size(matrix) * (5 + height.bit_length())
                + len(groups) * height * (1 + words))
    cliques = [sorted(col) for col in zip(*(row[:-1] for row in matrix))]
    cliques.extend(sorted(row[-1] for i,row in enumerate(matrix) if group & (1 << i))
                   for group in groups)
    return dict(format=prior.capacity.FORMAT, demands=[sorted(row) for row in matrix], groups=cliques)


def conditioned(matrix, supports, conflicts, meter, reuse):
    """At each node, first relax all permitted occupants onto the exceptional resource."""
    height, regular = len(matrix), len(matrix[0]) - 1
    words = (height + 63) // 64
    pending = [(1 << height) - 1]
    cache, bounds, ids, nodes = {}, [], {}, []
    meter.reserve(words + 1)
    while pending:
        allowed = pending.pop()
        meter.release(words + 1)
        meter.visit('cover_nodes')
        required = height - allowed.bit_count() - regular
        edges = active_pairs(supports, allowed, height, meter)
        key = required, edges
        if reuse and key in cache:
            meter.visit('residual_hit', 1 + len(edges))
            pairs, barrier = cache[key]
        else:
            meter.visit('residual_miss', 1 + len(edges))
            pairs, barrier = residual_matching(edges, required, meter)
            if reuse:
                meter.reserve(8 + 4 * len(edges) + (len(barrier) if pairs is None else 2 * len(pairs)))
                cache[key] = pairs, barrier
        if barrier is not None:
            if barrier not in ids:
                ids[barrier] = len(bounds)
                bounds.append(list(barrier))
                meter.reserve(4 + 2 * len(barrier))
            nodes.append(-1 - ids[barrier])
            meter.reserve(1)
            continue

        # Keep the pivot with the most forbidden neighbors in this allowed set.
        pivot, largest = -1, 0
        meter.visit('rank_cover_pivot', height * (3 + 3 * words))
        for i, forbidden in enumerate(conflicts):
            if allowed & (1 << i):
                degree = (allowed & forbidden).bit_count()
                if degree > largest:
                    pivot, largest = i, degree
        if pivot < 0:
            meter.visit('lift_model', prior.source_size(matrix) * (6 + (height * (regular + 1)).bit_length()))
            return 'conditioned-model', assignment(matrix, supports, allowed, pairs)
        nodes.append(pivot)
        meter.reserve(1 + 2 * (words + 1))
        pending.extend((allowed & ~(1 << pivot), allowed & ~conflicts[pivot]))
    return 'conditioned-cover', dict(format=FORMAT, matrix=matrix, barriers=bounds, nodes=nodes)


def propose(source, meter, depth=matching.DEPTH, *, reuse=True, try_capacity=True):
    mode, proof = matching.structural_evidence(source, meter)
    if proof is None:
        with matching.cells.workspace(meter):
            meter.reserve(12 * prior.source_size(source) + 16)
            description = layout(source, meter)
            if description is not None:
                matrix, supports, conflicts = description
                meter.reserve(12 * prior.source_size(matrix) + 32 * len(matrix) + 16)
                if try_capacity and not supports:
                    mode, proof = 'exception-capacity', capacity_cover(matrix, conflicts, meter)
                if proof is None:
                    mode, proof = conditioned(matrix, supports, conflicts, meter, reuse)
            del description
    if proof is None:
        engine = matching.cells.CellSolver(source, meter)
        proof = prior.solve_cell(engine, [], depth, meter).evidence
        mode = 'search'
    if proof is not None:
        words = evidence_words(proof)
        meter.reserve(words)
        meter.visit('retain_evidence', words)
    return mode, proof


def evidence_words(proof):
    if isinstance(proof, dict) and proof.get('format') == FORMAT:
        return 10 + prior.source_size(proof['matrix']) + prior.source_size(proof['barriers']) + len(proof['nodes'])
    return matching.evidence_words(proof)


def check_cover(source, proof, meter):
    """Verify a prefix-ordered cover and odd-component bounds using the raw source."""
    if set(proof) != {'format','matrix','barriers','nodes'}:
        raise ValueError('Invalid cover fields')
    matrix, barriers, nodes = proof['matrix'], proof['barriers'], proof['nodes']
    if (type(matrix) is not list or not matrix or type(matrix[0]) is not list
            or type(barriers) is not list or type(nodes) is not list):
        raise ValueError('Malformed cover')
    height, width = len(matrix), len(matrix[0])
    if width < 3 or height <= width or not nodes:
        raise ValueError('Invalid cover dimensions')
    words = (height + 63) // 64
    meter.reserve(10 * (prior.source_size(source) + height * (width + 1)) + height * words + 16)
    meter.visit('check_matrix', prior.canonical_cost(source) + height * width * (4 + width.bit_length()))
    clauses = set(prior.capacity.canonical(source, Counter()))
    variables = set()
    for row in matrix:
        if (type(row) is not list or len(row) != width
                or any(type(v) is not int or not v for v in row) or tuple(sorted(row)) not in clauses):
            raise ValueError('Unsubstantiated demand')
        variables.update(abs(v) for v in row)
    if len(variables) != height * width:
        raise ValueError('Repeated demand variable')
    for barrier in barriers:
        if (type(barrier) is not list or len(barrier) > height
                or any(type(v) is not int or not 0 <= v < height for v in barrier)
                or len(set(barrier)) != len(barrier)):
            raise ValueError('Invalid barrier')
    pairs, conflicts = set(), [0] * height
    for col, literals in enumerate(zip(*matrix)):
        exception = None
        for (i,a),(j,b) in combinations(enumerate(literals),2):
            meter.visit('source_pair', 4 + (2 * words if col == width - 1 else 0))
            excluded = (min(-a,-b), max(-a,-b)) in clauses
            if col == width - 1:
                if excluded:
                    conflicts[i] |= 1 << j
                    conflicts[j] |= 1 << i
            elif not excluded:
                if exception is not None:
                    raise ValueError('Multiple pairs on a regular resource')
                exception = (i,j)
        if exception is not None:
            pairs.add(exception)

    pending = [(1 << height) - 1]
    meter.reserve(words + 1)
    for entry in nodes:
        if type(entry) is not int or not pending:
            raise ValueError('Invalid or trailing cover node')
        allowed = pending.pop()
        meter.release(words + 1)
        meter.visit('check_cover_node', 4 + 4 * words)
        if entry >= 0:
            if entry >= height or not (allowed & (1 << entry)) or not (allowed & conflicts[entry]):
                raise ValueError('Unsubstantiated pivot split')
            pending.extend((allowed & ~(1 << entry), allowed & ~conflicts[entry]))
            meter.reserve(2 * (words + 1))
        else:
            b = -entry - 1
            if b >= len(barriers):
                raise ValueError('Unknown barrier')
            residual = [i for i in range(height) if not allowed & (1 << i)]
            local = {v:i for i,v in enumerate(residual)}
            if any(v not in local for v in barriers[b]):
                raise ValueError('Barrier outside residual')
            meter.visit('check_residual', (3 + words) * height + 4 * len(pairs))
            graph = matching.demand_graph(len(residual), ((local[a], local[z]) for a,z in pairs
                                                         if a in local and z in local))
            upper = matching.matching_bound(graph, [local[v] for v in barriers[b]], meter)
            if len(residual) <= width - 1 + upper:
                raise ValueError('Unproved residual deficit')
    if pending:
        raise ValueError('Incomplete cover')


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof, dict) and proof.get('format') == FORMAT:
        with matching.cells.workspace(meter):
            check_cover(source, proof, meter)
        return 'unsat'
    return matching.check(source, proof, meter, depth)


def decide(source, meter, depth=matching.DEPTH):
    mode, proof = propose(source, meter, depth)
    verdict = 'open' if proof is None else check(source, proof, meter, depth)
    return mode, matching.cells.Answer(verdict, proof)
