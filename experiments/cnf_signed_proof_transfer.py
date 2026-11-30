"""Source-checked reuse of signed capacity rectangles and conditional source proofs."""
from collections import Counter

from experiments import cnf_capacity_core as capacity
from experiments import cnf_cell_continuation as prior

cut = prior.cut


def source_size(source):
    return sum(1 + len(row) for row in source)


def canonical_cost(source):
    size = source_size(source)
    return (4 + len(source).bit_length()) * size + sum(len(c) * len(c).bit_length() for c in source)


def rectangle(source, meter):
    """Return signed literals indexed by demand and resource, or no rectangle.

    The longer clauses must partition the variables. The negations of the binary
    clauses must be the edges of disjoint cliques, each meeting every demand once.
    """
    with prior.workspace(meter):
        meter.visit('rectangle_normalize', canonical_cost(source))
        meter.reserve(12 * source_size(source) + 16)
        clauses = capacity.canonical(source, Counter())
        demands = [row for row in clauses if len(row) >= 3]
        if not demands or any(len(row) != len(demands[0]) for row in demands):
            return None
        choices = {lit for row in demands for lit in row}
        names = {abs(lit) for row in source for lit in row}
        if len(names) != len(demands) * len(demands[0]) or {abs(l) for l in choices} != names:
            return None
        neighbors = {l: set() for l in choices}
        for row in clauses:
            meter.visit('rectangle_row', 2 + len(row))
            if len(row) >= 3:
                continue
            if len(row) != 2 or -row[0] not in choices or -row[1] not in choices:
                return None
            a, b = -row[0], -row[1]
            neighbors[a].add(b)
            neighbors[b].add(a)
        size = len(demands)
        columns = {}
        for lit in sorted(choices):
            if lit in columns:
                continue
            clique = neighbors[lit] | {lit}
            if len(clique) != size:
                return None
            column = len(columns) // size
            for member in clique:
                meter.visit('verify_clique', 3 + 2 * len(neighbors[member]))
                if member in columns or neighbors[member] | {member} != clique:
                    return None
                columns[member] = column
        width = len(demands[0])
        matrix = []
        for row in demands:
            meter.visit('matrix_row', (3 + width.bit_length()) * width)
            if {columns[l] for l in row} != set(range(width)):
                return None
            matrix.append(sorted(row, key=columns.__getitem__))
        return matrix


def moved_literal(lit, mapping):
    return mapping[abs(lit)] if lit > 0 else -mapping[abs(lit)]


def rectangle_map(left, right):
    if len(left) != len(right) or not left or not right:
        raise ValueError('Mismatched rectangles')
    morphism = {}
    for old_row, new_row in zip(left, right, strict=True):
        for a, b in zip(old_row, new_row, strict=True):
            morphism[abs(a)] = b if a > 0 else -b
    return morphism


def transport_core(core, morphism):
    def move(rows):
        return [sorted(moved_literal(l, morphism) for l in row) for row in rows]
    return dict(format=capacity.FORMAT, demands=move(core['demands']), groups=move(core['groups']))


def rectangle_evidence(matrix):
    """Distinct diagonal resources suffice, or one excess demand certifies deficiency."""
    width = len(matrix[0])
    if len(matrix) > width:
        excess = matrix[:width + 1]
        return dict(format=capacity.FORMAT, demands=[sorted(row) for row in excess],
                    groups=[sorted(column) for column in zip(*excess, strict=True)])
    values = {abs(lit): ((lit > 0) == (i == j))
              for i, row in enumerate(matrix) for j, lit in enumerate(row)}
    names = sorted(values)
    return dict(format=cut.witness.FORMAT, names=names, values=[values[n] for n in names])


def check_evidence(source, evidence, meter):
    """Verify the submitted payload on the current raw CNF without a catalog."""
    if evidence.get('format') == cut.witness.FORMAT:
        cut.checked_model(source, evidence, meter)
        return 'sat'
    if evidence.get('format') != capacity.FORMAT:
        raise ValueError('Unknown proof type')
    demands, groups = evidence['demands'], evidence['groups']
    pairs = sum(len(g) * (len(g)-1) // 2 for g in groups)
    words = source_size(demands) + source_size(groups)
    with cut.scratch(meter, 10 * (source_size(source) + words) + 16):
        meter.visit('check_core', canonical_cost(source) + 4 * pairs
                    + sum((4 + len(row).bit_length()) * len(row) for row in demands + groups))
        capacity.check(source, evidence)
    return 'unsat'


def choose(rows, meter):
    """Prefer a shortest positive clause, using opposite occurrences to break ties."""
    size = source_size(rows)
    with cut.scratch(meter, 5 * size + 4):
        meter.visit('rank_split', 10 * size)
        freq = Counter(l for row in rows for l in row)
        positive = [r for r in rows if all(l > 0 for l in r)]
        row = min(positive or rows, key=lambda c: (len(c), -sum(freq[-l] for l in c), c))
        return max(row, key=lambda l: (freq[-l], -abs(l)))


def solve_cell(engine, assumptions, depth, meter):
    """Bounded binary decisions on the literal-set residual. No word-width gate."""
    if type(depth) is not int or not 0 <= depth <= 16:
        raise ValueError('Expected source depth in 0..16')
    if any(type(l) is not int or abs(l) not in engine.names for l in assumptions):
        raise ValueError('Unknown cell literal')

    def visit(rows, given, left):
        with prior.workspace(meter):
            meter.visit('split_node')
            tail, fixed = prior.simplify(rows, given, meter)
            if tail is None:
                return prior.Answer('unsat', [0])
            if not tail:
                return prior.Answer('sat', fixed)
            if not left:
                return prior.Answer('open')
            split = choose(tail, meter)
            trees = []
            for lit in (split, -split):
                child = visit(tail, [lit], left - 1)
                if child.verdict == 'sat':
                    meter.reserve(4 * (len(fixed) + len(child.evidence)))
                    meter.visit('lift_child', len(fixed) + len(child.evidence))
                    return prior.Answer('sat', fixed | child.evidence)
                if child.verdict == 'unsat':
                    meter.reserve(len(child.evidence) + 2)
                    trees.append(child.evidence)
            if len(trees) != 2:
                return prior.Answer('open')
            nodes = 1 + sum(map(len, trees))
            meter.reserve(nodes)
            meter.visit('join_tree', nodes)
            return prior.Answer('unsat', [split, *trees[0], *trees[1]])

    answer = visit(engine.rows, assumptions, depth)
    if answer.verdict == 'sat':
        with cut.scratch(meter, 8 * len(engine.names) + 4):
            meter.visit('emit_assignment', (3 + len(engine.names).bit_length()) * len(engine.names))
            names = sorted(engine.names)
            answer.evidence = dict(format=cut.witness.FORMAT, names=names,
                                   values=[n in answer.evidence for n in names])
    return answer


def cell_facts(axes, lane):
    return [n if lane & (1 << j) else -n for j, n in enumerate(axes)]


def column_maps(source, axes, pending, meter):
    """Recheck the six candidates and recover their actual source-variable maps."""
    # The existing audit scans/sorts each full multiset at most seven times.
    size = source_size(source)
    meter.visit('certify_column_actions', 7 * canonical_cost(source)
                + 6 * len(pending) * (6 + 3 * len(axes)) + 12 * size)
    meter.reserve(20 * size + 8 * len(pending) + 8)
    audit = prior.column_orbits(source, axes, pending)
    if audit is None:
        raise ValueError('Source has no verified triple partition')
    blocks = [sorted(row) for row in source if row and all(l > 0 for l in row)]
    actions = []
    for perm in audit['permutations']:
        mapping = {n: row[perm[i]] for row in blocks for i, n in enumerate(row)}
        targets = [axes.index(mapping[n]) for n in axes]
        images = {lane: sum(1 << t for j, t in enumerate(targets) if lane & (1 << j)) for lane in pending}
        actions.append((images, mapping))
    return audit['orbits'], actions


def move_answer(answer, mapping):
    if answer.verdict == 'sat':
        values = {abs(mapping[n]): (v == (mapping[n] > 0))
                  for n, v in zip(answer.evidence['names'], answer.evidence['values'], strict=True)}
        names = sorted(values)
        return dict(format=cut.witness.FORMAT, names=names, values=[values[n] for n in names])
    if answer.verdict == 'unsat':
        return [moved_literal(l, mapping) if l else 0 for l in answer.evidence]
    raise ValueError('No evidence for open cell')
