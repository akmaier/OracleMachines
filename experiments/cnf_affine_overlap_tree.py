"""Recognize and count clause-violation sets connected in one tree on an affine space."""
from collections import Counter

from experiments.cnf_affine_overlap import pin, point
from experiments.cnf_affine_patterns import check_affine, extract_affine
from experiments.cnf_residual_dag import holds, normalize


def volume(n, rows):
    return 0 if rows is None else 1 << (n - len(rows))


def maximum_tree(n, clauses, singles, counts):
    """Dense Prim on the complete graph, including disjoint events of weight zero."""
    m = len(clauses)
    if not m:
        return [], 0
    best = [-1] * m
    previous = [None] * m
    pending = set(range(m))
    edges = []
    weight = 0
    while pending:
        counts['prim_key_scans'] += len(pending)
        i = max(pending, key=lambda v: (best[v], -v))
        pending.remove(i)
        if previous[i] is not None:
            edges.append((previous[i], i))
            weight += best[i]
        for j in pending:
            counts['pair_weights'] += 1
            joint = None if singles[i] is None or singles[j] is None else pin(singles[i], clauses[j], counts)
            size = volume(n, joint)
            if size > best[j]:
                best[j], previous[j] = size, i
    return edges, weight


def path_failure(n, clauses, singles, edges, counts):
    neighbors = [[] for _ in clauses]
    for i, j in edges:
        neighbors[i].append(j)
        neighbors[j].append(i)
    # For every destination, the first step towards it must be false whenever
    # the current clause and the destination are both false. Iterate along the path.
    for target, root in enumerate(singles):
        if root is None:
            continue
        todo = [(target, -1)]
        while todo:
            i, parent = todo.pop()
            counts['rooted_tree_visits'] += 1
            todo.extend((j, i) for j in neighbors[i] if j != parent)
            if parent == -1 or parent == target or singles[i] is None:
                continue
            counts['path_inclusions'] += 1
            pair = pin(root, clauses[i], counts)
            if pair is None:
                continue
            through = pin(pair, clauses[parent], counts)
            if through is not None and len(through) == len(pair):
                continue
            for lit in clauses[parent]:
                witness = pin(pair, (-lit,), counts)
                if witness is not None:
                    return (target, parent, i), point(witness, counts), volume(n, pair) - volume(n, through)
            raise ValueError('Failed inclusion has no violating literal')
    return None


def tree_bound(n, basis, clauses, edges, gap, counts):
    singles = [pin(basis, c, counts) for c in clauses]
    result = volume(n, basis) - sum(volume(n, b) for b in singles)
    for i, j in edges:
        if singles[i] is not None and singles[j] is not None:
            result += volume(n, pin(singles[i], clauses[j], counts))
    if gap is not None:
        i, mid, j = gap
        if singles[i] is not None:
            pair = pin(singles[i], clauses[j], counts)
            if pair is not None:
                result += volume(n, pair) - volume(n, pin(pair, clauses[mid], counts))
    return result


def follow_bound(raw, names, physical, basis, clauses, edges, gap, score, counts):
    """Choose one prefix by additivity; accept only a checked original model."""
    for v in range(1, len(names)+1):
        zero = pin(basis, (v,), counts)
        if zero is None or len(zero) == len(basis):
            continue
        counts['witness_slice_counts'] += 1
        left = tree_bound(len(names), zero, clauses, edges, gap, counts)
        right = score - left
        if left >= right:
            basis, score = zero, left
        else:
            basis, score = pin(basis, (-v,), counts), right
    mask = point(basis, counts)
    model = dict.fromkeys(physical, False)
    model.update((v, bool(mask & (1 << i))) for i, v in enumerate(names))
    counts['raw_model_check_literals'] += sum(map(len, raw))
    return model if holds(raw, model) else None


def clause_weight_model(raw, counts):
    """Unconditioned singleton routing with two visits per literal after indexing."""
    raw = tuple(tuple(c) for c in raw)
    cnf, names = normalize(raw, counts)
    by_variable = [[] for _ in names]
    widths = [len(c) for c in cnf]
    largest = max(widths, default=0)
    for i, c in enumerate(cnf):
        for lit in c:
            by_variable[abs(lit)-1].append((i, lit > 0))
            counts['indexed_literals'] += 1
    active = [True] * len(cnf)
    model = {abs(lit): False for c in raw for lit in c}
    counts['raw_label_literal_visits'] += sum(map(len, raw))
    for v, occurrences in zip(names, by_variable, strict=True):
        score = 0
        counts['polarity_choices'] += 1
        counts['occurrence_visits'] += 2 * len(occurrences)
        for i, positive in occurrences:
            if active[i]:
                weight = 1 << (largest - widths[i])
                score += weight if positive else -weight
                counts['integer_weight_updates'] += 1
        value = score > 0
        model[v] = value
        for i, positive in occurrences:
            if active[i]:
                active[i] = value != positive
                widths[i] -= 1
    counts['raw_model_check_literals'] += sum(map(len, raw))
    return model if holds(raw, model) else None


def analyze(raw, counts=None, *, use_affine=True, witness=True, compare_routes=False):
    """Report exactness, signed model-count lower bound and any certified verdict.

    All counts include the labels of raw tautologies. Tree and obstruction IDs
    index the normalized CNF. A failed tree with a positive bound still proves SAT.
    """
    counts = Counter() if counts is None else counts
    raw = tuple(tuple(c) for c in raw)
    cnf, names = normalize(raw, counts)
    physical = {abs(l) for c in raw for l in c}
    counts['raw_label_literal_visits'] += sum(map(len, raw))
    n = len(names)
    ids, basis, equations = list(range(len(cnf))), {}, []
    if use_affine:
        affine = extract_affine(cnf, counts)
        checked = check_affine(cnf, affine, counts)
        if checked['inconsistent']:
            return dict(exact=True, lower=0, tree_lower=0, sat=False, tree=[], affine_conflict=True)
        equations = affine['equations']
        ids = affine['leftovers']
        basis = {row['mask'] & -row['mask']: (row['mask'], row['rhs'])
                 for row in affine['reductions'] if row['mask']}
    clauses = [cnf[i] for i in ids]
    singles = [pin(basis, c, counts) for c in clauses]
    edges, weight = maximum_tree(n, clauses, singles, counts)
    singleton_lower = volume(n, basis) - sum(volume(n, b) for b in singles)
    tree_lower = singleton_lower + weight
    failure = path_failure(n, clauses, singles, edges, counts)
    exact = failure is None
    gap = None if exact else failure[0]
    lower = tree_lower if exact else tree_lower + failure[2]
    result = dict(exact=exact, lower=lower << (len(physical) - n), tree_lower=tree_lower << (len(physical) - n),
                  sat=True if lower > 0 else False if exact else None,
                  tree=[(ids[i], ids[j]) for i, j in edges])
    if failure is not None:
        (i, mid, j), mask, _ = failure
        model = {v: bool(mask & (1 << (v-1))) for v in range(1, n+1)}
        counts['obstruction_check_literals'] += sum(len(eq['variables']) for eq in equations)
        counts['obstruction_check_literals'] += sum(len(clauses[v]) for v in (i, mid, j))
        if (any(sum(model[v] for v in eq['variables']) % 2 != eq['rhs'] for eq in equations)
                or holds([clauses[i]], model) or holds([clauses[j]], model) or not holds([clauses[mid]], model)):
            raise ValueError('Path obstruction fails the original affine or clause checks')
        result['obstruction'] = dict(path=[ids[i], ids[mid], ids[j]],
                                     true_labels=[names[v-1] for v in model if model[v]])
    if (witness and lower > 0) or compare_routes:
        work = Counter()
        model = follow_bound(raw, names, physical, basis, clauses, edges, gap, lower, work)
        if lower > 0 and model is None:
            raise ValueError('Positive lower bound failed to produce a model')
        result['model'] = model
        result['tree_route_work'] = dict(work)
    if compare_routes:
        work = Counter()
        result['singleton_model'] = follow_bound(raw, names, physical, basis, clauses, [], None, singleton_lower, work)
        result['singleton_route_work'] = dict(work)
    return result
