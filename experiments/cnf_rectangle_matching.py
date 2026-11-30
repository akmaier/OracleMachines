"""Decide signed rectangles with at most one missing exclusion in each resource."""
from collections import Counter, deque
from itertools import combinations

from experiments import cnf_signed_proof_transfer as prior

cells = prior.prior
FORMAT = 'cnf-rectangle-matching-barrier-v1'
DEPTH = 16


def layout(source, meter):
    """Recover the matrix and one supporting column per permitted pair of demands."""
    meter.visit('layout_normalize', prior.canonical_cost(source))
    clauses = prior.capacity.canonical(source, Counter())
    rows = [row for row in clauses if len(row) >= 3]
    if not rows or any(len(row) != len(rows[0]) for row in rows):
        return None
    height, width = len(rows), len(rows[0])
    owner = {lit: i for i, row in enumerate(rows) for lit in row}
    names = {abs(lit) for row in source for lit in row}
    if len(names) != height * width or {abs(lit) for lit in owner} != names:
        return None
    neighbors = {lit: set() for lit in owner}
    for row in clauses:
        meter.visit('layout_clause', 2 + len(row))
        if len(row) >= 3:
            continue
        if len(row) != 2:
            return None
        a, b = -row[0], -row[1]
        if a not in owner or b not in owner or owner[a] == owner[b]:
            return None
        neighbors[a].add(b)
        neighbors[b].add(a)

    matrix = [[] for _ in rows]
    supports = {}
    seen = set()
    for start in owner:
        if start in seen:
            continue
        seen.add(start)
        stack, members = [start], []
        while stack:
            vertex = stack.pop()
            members.append(vertex)
            meter.visit('layout_edges', 4 + 2 * len(neighbors[vertex]))
            for neighbor in neighbors[vertex]:
                if neighbor not in seen:
                    seen.add(neighbor)
                    stack.append(neighbor)
        if len(members) != height or len({owner[v] for v in members}) != height:
            return None
        short = [v for v in members if len(neighbors[v]) != height - 1]
        if short:
            if len(short) != 2:
                return None
            a, b = short
            if b in neighbors[a] or any(len(neighbors[v]) != height - 2 for v in short):
                return None
            pair = tuple(sorted((owner[a], owner[b])))
            supports.setdefault(pair, len(matrix[0]))
        for lit in members:
            matrix[owner[lit]].append(lit)
    return matrix, supports


def demand_graph(height, pairs):
    graph = [[] for _ in range(height)]
    for a, b in pairs:
        graph[a].append(b)
        graph[b].append(a)
    return graph


def matching_bound(graph, barrier, meter):
    """Every odd component needs an exposed vertex or a distinct barrier vertex."""
    meter.visit('barrier_vertices', len(graph) + len(barrier))
    seen = set(barrier)
    odd = 0
    for root in range(len(graph)):
        if root in seen:
            continue
        stack, size = [root], 0
        seen.add(root)
        while stack:
            vertex = stack.pop()
            size += 1
            meter.visit('barrier_edges', 2 + len(graph[vertex]))
            for other in graph[vertex]:
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        odd += size % 2
    return (len(graph) - max(0, odd - len(barrier))) // 2


def augment(graph, mate, root, meter, blocked=-1):
    """Edmonds alternating-tree search. Flip one augmenting path if it exists."""
    n = len(graph)
    meter.visit('forest_init', 5 * n)
    base = list(range(n))
    parent = [-1] * n
    outer = {root}
    queue = deque([root])

    def ancestors(v):
        while True:
            meter.visit('blossom_ancestor', 3)
            v = base[v]
            yield v
            if mate[v] < 0:
                break
            v = parent[mate[v]]

    def contract_side(v, toward, common, blossom):
        while base[v] != common:
            meter.visit('blossom_path', 6)
            partner = mate[v]
            blossom.update((base[v], base[partner]))
            parent[v] = toward
            toward, v = partner, parent[partner]

    while queue:
        v = queue.popleft()
        for w in graph[v]:
            meter.visit('forest_edge', 4)
            if w == blocked or base[v] == base[w] or mate[v] == w:
                continue
            if w in outer:
                # Two outer vertices in this tree close an alternating odd cycle.
                chain = set(ancestors(v))
                common = next(a for a in ancestors(w) if a in chain)
                blossom = set()
                contract_side(v, w, common, blossom)
                contract_side(w, v, common, blossom)
                meter.visit('contract_blossom', 4 * n)
                for i in range(n):
                    if base[i] in blossom:
                        base[i] = common
                        if i not in outer:
                            outer.add(i)
                            queue.append(i)
            elif parent[w] < 0:
                parent[w] = v
                if mate[w] < 0:
                    while w >= 0:
                        meter.visit('flip_path', 4)
                        p = parent[w]
                        nxt = mate[p]
                        mate[w], mate[p] = p, w
                        w = nxt
                    return True
                outer.add(mate[w])
                queue.append(mate[w])
    return False


def select_pairs(graph, required, meter):
    """Return enough matched pairs for a model, or a verifiable upper-bound barrier."""
    n = len(graph)
    if required <= 0:
        return [], None
    if matching_bound(graph, [], meter) < required:
        return None, []
    mate = [-1] * n
    size = 0
    for v, adjacent in enumerate(graph):
        if size >= required:
            break
        if mate[v] < 0 and adjacent and augment(graph, mate, v, meter):
            size += 1
    if size >= required:
        return [(v, w) for v, w in enumerate(mate) if v < w], None

    # Gallai–Edmonds: D contains demands exposable by a maximum matching.
    # Removing a matched v leaves its partner exposed. One new augmenting
    # path from that partner restores the old size exactly when v is in D.
    exposed = {v for v in range(n) if mate[v] < 0}
    for v, partner in enumerate(mate):
        if partner < 0:
            continue
        meter.visit('exposure_probe', n + 2)
        trial = mate.copy()
        trial[v] = trial[partner] = -1
        if augment(graph, trial, partner, meter, blocked=v):
            exposed.add(v)
    meter.visit('barrier_boundary', n * (1 + n.bit_length()) + sum(len(graph[v]) for v in exposed))
    barrier = sorted({w for v in exposed for w in graph[v]} - exposed)
    if matching_bound(graph, barrier, meter) >= required:
        raise AssertionError('Maximum matching and odd-component bound disagree')
    return None, barrier


def structural_evidence(source, meter):
    with prior.cut.scratch(meter, 12 * prior.source_size(source) + 16):
        found = layout(source, meter)
        if found is None:
            return None, None
        matrix, supports = found
        height, width = len(matrix), len(matrix[0])
        words = prior.source_size(matrix)
        meter.visit('emit_evidence', (8 + words.bit_length()) * words)
        with prior.cut.scratch(meter, 12 * words + 32 * height + 16):
            if not supports:
                return 'rectangle', prior.rectangle_evidence(matrix)
            pairs, barrier = select_pairs(demand_graph(height, supports), height - width, meter)
            if barrier is not None:
                return 'barrier', dict(format=FORMAT, matrix=matrix, barrier=barrier)
            chosen, occupied = {}, set()
            for pair in pairs:
                col = supports[pair]
                occupied.add(col)
                a, b = pair
                chosen[a] = chosen[b] = col
            free = (j for j in range(width) if j not in occupied)
            for i in range(height):
                if i not in chosen:
                    chosen[i] = next(free)
            values = {abs(lit): (lit > 0) == (chosen[i] == j)
                      for i, row in enumerate(matrix) for j, lit in enumerate(row)}
            names = sorted(values)
            return 'shared-model', dict(format=prior.cut.witness.FORMAT, names=names,
                                        values=[values[name] for name in names])


def check_barrier(source, evidence, meter):
    """Check only source-supported rows and exclusions. Extra constraints are harmless."""
    if set(evidence) != {'format', 'matrix', 'barrier'}:
        raise ValueError('Invalid barrier certificate fields')
    matrix, barrier = evidence['matrix'], evidence['barrier']
    if type(matrix) is not list or not matrix or type(matrix[0]) is not list:
        raise ValueError('Invalid demand matrix')
    height, width = len(matrix), len(matrix[0])
    if (width < 3 or height <= width or type(barrier) is not list or len(barrier) > height
            or any(type(v) is not int or not 0 <= v < height for v in barrier)
            or len(set(barrier)) != len(barrier)):
        raise ValueError('Invalid barrier or dimensions')
    size = prior.source_size(source)
    with prior.cut.scratch(meter, 10 * (size + height * (1 + width)) + 16):
        meter.visit('check_barrier_source', prior.canonical_cost(source)
                    + height * width * (4 + width.bit_length()))
        clauses = set(prior.capacity.canonical(source, Counter()))
        names = set()
        for row in matrix:
            if (type(row) is not list or len(row) != width
                    or any(type(lit) is not int or not lit for lit in row)
                    or tuple(sorted(row)) not in clauses):
                raise ValueError('Missing or malformed demand')
            names.update(abs(lit) for lit in row)
        if len(names) != height * width:
            raise ValueError('Overlapping demand variables')
        pairs = set()
        for column in zip(*matrix):
            exception = None
            for (i, a), (j, b) in combinations(enumerate(column), 2):
                meter.visit('check_exclusion', 4)
                if (min(-a, -b), max(-a, -b)) not in clauses:
                    if exception is not None:
                        raise ValueError('Resource permits multiple pairs')
                    exception = (i, j)
            if exception is not None:
                pairs.add(exception)
        if width + matching_bound(demand_graph(height, pairs), barrier, meter) >= height:
            raise ValueError('Barrier does not certify a deficit')


def check(source, evidence, meter, depth=DEPTH):
    if isinstance(evidence, dict) and evidence.get('format') == FORMAT:
        check_barrier(source, evidence, meter)
        return 'unsat'
    if isinstance(evidence, list):
        prior.cut.RefutationChecker(source, meter).tree(evidence, [], depth)
        return 'unsat'
    return prior.check_evidence(source, evidence, meter)


def evidence_words(evidence):
    if isinstance(evidence, list):
        return 2 + len(evidence)
    if evidence['format'] == FORMAT:
        return 8 + prior.source_size(evidence['matrix']) + len(evidence['barrier'])
    if evidence['format'] == prior.capacity.FORMAT:
        return 8 + prior.source_size(evidence['demands']) + prior.source_size(evidence['groups'])
    return 8 + 2 * len(evidence['names'])


def propose(source, meter, depth=DEPTH):
    mode, evidence = structural_evidence(source, meter)
    if evidence is None:
        engine = cells.CellSolver(source, meter)
        answer = prior.solve_cell(engine, [], depth, meter)
        mode, evidence = 'search', answer.evidence
    if evidence is not None:
        words = evidence_words(evidence)
        meter.reserve(words)
        meter.visit('retain_evidence', words)
    return mode, evidence


def decide(source, meter, depth=DEPTH):
    """One budget across recognition, discovery and source verification."""
    mode, evidence = propose(source, meter, depth)
    verdict = 'open' if evidence is None else check(source, evidence, meter, depth)
    return mode, cells.Answer(verdict, evidence)
