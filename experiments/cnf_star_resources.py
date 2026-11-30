"""Match demands when every permitted pair in a resource shares one endpoint."""
from collections import Counter, defaultdict
from itertools import combinations

from experiments import cnf_joint_occupancy as previous

matching = previous.matching
prior = matching.prior
FORMAT = 'cnf-star-resource-barrier-v1'


def possible_degrees(source, meter):
    """In a star column only its center can lack two or more exclusions."""
    rows, degree = set(), Counter()
    width = None
    for clause in source:
        meter.visit('screen_star_clause', 1 + 2 * len(clause))
        if len(clause) < 2:
            return False
        if len(clause) == 2:
            for lit in clause:
                name = abs(lit)
                if name not in degree:
                    meter.reserve(3)
                degree[name] += 1
            continue
        if len({abs(v) for v in clause}) != len(clause):
            # Normalization can turn this into a binary clause or remove it.
            return True
        if width is None:
            width = len(clause)
        elif width != len(clause):
            # A later noncanonical clause cannot remove these two clean demands.
            return False
        key = frozenset(clause)
        if key not in rows:
            meter.reserve(3 + len(key))
            rows.add(key)
    height = len(rows)
    if height < 3:
        return False
    meter.visit('screen_star_degrees', 3 * height * width)
    # Duplicate binaries and opposite signs can only raise this occurrence bound.
    return sum(degree[abs(v)] < height - 2 for row in rows for v in row) <= width


def layout(source, meter):
    meter.visit('star_normalize', prior.canonical_cost(source))
    clauses = prior.capacity.canonical(source, Counter())
    rows = [clause for clause in clauses if len(clause) >= 3]
    height = len(rows)
    if height < 3 or any(len(row) != len(rows[0]) for row in rows):
        return None
    width = len(rows[0])
    owner = {lit: i for i, row in enumerate(rows) for lit in row}
    names = {abs(lit) for row in source for lit in row}
    if len(names) != height * width or {abs(lit) for lit in owner} != names:
        return None
    neighbors = {lit: set() for lit in owner}
    for clause in clauses:
        meter.visit('star_clause', 2 + len(clause))
        if len(clause) >= 3:
            continue
        if len(clause) != 2:
            return None
        a, b = -clause[0], -clause[1]
        if a not in owner or b not in owner or owner[a] == owner[b]:
            return None
        neighbors[a].add(b)
        neighbors[b].add(a)

    columns, partial = [], []
    isolated = defaultdict(list)
    seen = set()
    for start in owner:
        if not neighbors[start]:
            isolated[owner[start]].append(start)
            continue
        if start in seen:
            continue
        pending, component = [start], []
        seen.add(start)
        while pending:
            v = pending.pop()
            component.append(v)
            meter.visit('star_component', 4 + 2 * len(neighbors[v]))
            for w in neighbors[v]:
                if w not in seen:
                    seen.add(w)
                    pending.append(w)
        members = {owner[v] for v in component}
        if len(members) != len(component):
            return None
        if len(component) == height:
            columns.append(component)
        elif len(component) == height - 1:
            # In a disconnected star column only its center can be isolated.
            missing = height * (height - 1) // 2 - sum(members)
            partial.append((component, missing))
        else:
            return None
    for component, missing in partial:
        if not isolated[missing]:
            return None
        component.append(isolated[missing].pop())
        columns.append(component)
    if len(columns) != width or any(isolated.values()):
        return None

    matrix = [[] for _ in rows]
    supports = {}
    largest = 0
    for j, column in enumerate(columns):
        meter.visit('star_degree', 7 * height)
        center = min(column, key=lambda v: (len(neighbors[v]), owner[v]))
        deficit = height - 1 - len(neighbors[center])
        # Equality means this vertex accounts for every missing exclusion.
        if 2 * deficit != height * (height - 1) - sum(len(neighbors[v]) for v in column):
            return None
        largest = max(largest, deficit)
        for v in column:
            i = owner[v]
            matrix[i].append(v)
            if v != center and v not in neighbors[center]:
                a, b = sorted((owner[center], i))
                supports.setdefault((a, b), j)
    return matrix, supports, largest


def shared_model(matrix, pairs, supports):
    chosen, used = {}, set()
    for a, b in pairs:
        column = supports[a, b]
        chosen[a] = chosen[b] = column
        used.add(column)
    free = (j for j in range(len(matrix[0])) if j not in used)
    for i in range(len(matrix)):
        if i not in chosen:
            chosen[i] = next(free)
    values = {abs(lit): (lit > 0) == (chosen[i] == j)
              for i, row in enumerate(matrix) for j, lit in enumerate(row)}
    names = sorted(values)
    return dict(format=prior.cut.witness.FORMAT, names=names, values=[values[n] for n in names])


def propose(source, meter, depth=matching.DEPTH):
    with matching.cells.workspace(meter):
        possible = possible_degrees(source, meter)
    if not possible:
        return previous.propose(source, meter, depth)
    proof = None
    with matching.cells.workspace(meter):
        meter.reserve(12 * prior.source_size(source) + 16)
        found = layout(source, meter)
        if found is not None:
            matrix, supports, largest = found
            height, width = len(matrix), len(matrix[0])
            size = prior.source_size(matrix)
            meter.reserve(12 * size + 32 * height + 16)
            meter.visit('star_emit', (8 + size.bit_length()) * size)
            if not supports:
                mode, proof = 'rectangle', prior.rectangle_evidence(matrix)
            else:
                meter.visit('star_matching')
                meter.visit('star_pair', len(supports))
                graph = matching.demand_graph(height, supports)
                pairs, barrier = matching.select_pairs(graph, height - width, meter)
                if barrier is None:
                    mode, proof = 'star-model', shared_model(matrix, pairs, supports)
                else:
                    fmt = FORMAT if largest > 1 else matching.FORMAT
                    mode, proof = 'star-deficit', dict(format=fmt, matrix=matrix, barrier=barrier)
    if proof is None:
        return previous.propose(source, meter, depth)
    words = evidence_words(proof)
    meter.reserve(words)
    meter.visit('retain_evidence', words)
    return mode, proof


def evidence_words(proof):
    if isinstance(proof, dict) and proof.get('format') == FORMAT:
        return 8 + prior.source_size(proof['matrix']) + len(proof['barrier'])
    return previous.evidence_words(proof)


def check_barrier(source, proof, meter):
    if set(proof) != {'format', 'matrix', 'barrier'}:
        raise ValueError('Invalid star certificate fields')
    matrix, barrier = proof['matrix'], proof['barrier']
    if type(matrix) is not list or not matrix or type(matrix[0]) is not list:
        raise ValueError('Missing demand matrix')
    height, width = len(matrix), len(matrix[0])
    if (width < 3 or height <= width or type(barrier) is not list or len(barrier) > height
            or any(type(i) is not int or not 0 <= i < height for i in barrier)
            or len(set(barrier)) != len(barrier)):
        raise ValueError('Invalid dimensions or matching barrier')
    with prior.cut.scratch(meter, 10 * (prior.source_size(source) + height * (1 + width)) + 16):
        meter.visit('star_source_check', prior.canonical_cost(source) + height * width * (4 + width.bit_length()))
        clauses = set(prior.capacity.canonical(source, Counter()))
        variables = set()
        for row in matrix:
            if (type(row) is not list or len(row) != width or any(type(v) is not int or not v for v in row)
                    or tuple(sorted(row)) not in clauses):
                raise ValueError('Missing demand clause')
            variables.update(abs(v) for v in row)
        if len(variables) != height * width:
            raise ValueError('Demand variables overlap')

        pairs = set()
        for column in zip(*matrix):
            centers = None
            for (a, x), (b, y) in combinations(enumerate(column), 2):
                meter.visit('check_star_pair', 6)
                if (min(-x, -y), max(-x, -y)) in clauses:
                    continue
                pairs.add((a, b))
                centers = {a, b} if centers is None else centers.intersection((a, b))
                if not centers:
                    raise ValueError('Permitted pairs have no common demand')
        graph = matching.demand_graph(height, sorted(pairs))
        if width + matching.matching_bound(graph, barrier, meter) >= height:
            raise ValueError('Matching upper bound permits the requested capacity')


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof, dict) and proof.get('format') == FORMAT:
        check_barrier(source, proof, meter)
        return 'unsat'
    return previous.check(source, proof, meter, depth)


def decide(source, meter, depth=matching.DEPTH):
    mode, proof = propose(source, meter, depth)
    verdict = 'open' if proof is None else check(source, proof, meter, depth)
    return mode, matching.cells.Answer(verdict, proof)
