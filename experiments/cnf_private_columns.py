"""Pack independent private columns using their forbidden pairs."""
from experiments import cnf_triple_occupancy as previous

matching, pairs, split = previous.matching, previous.pairs, previous.split
components = previous.components
evidence_words, check = previous.evidence_words, previous.check


def private_optimum(rows, allowed, meter, *, fast_pairs=True):
    """Return a largest occupancy and a partition proving its size, or decline."""
    n = len(rows)
    words = (n + 63) // 64
    meter.reserve((12 + words) * n + 4)
    meter.visit('index_private_rows', 4 * n)
    index = {row: i for i, row in enumerate(rows)}
    all_rows = (1 << n) - 1
    forbidden = [all_rows ^ (1 << i) for i in range(n)]
    for a, b in allowed:
        u, v = index[a], index[b]
        forbidden[u] &= ~(1 << v)
        forbidden[v] &= ~(1 << u)
        meter.visit('private_exclusion_complement', 5 + 2 * words)

    meter.visit('private_exclusion_degrees', (2 + words) * n)
    if fast_pairs and all(mask.bit_count() <= 1 for mask in forbidden):
        meter.visit('private_disjoint_pairs')
        mate = [mask.bit_length() - 1 for mask in forbidden]
        cover = {i for i, other in enumerate(mate) if other > i}
    else:
        sides = previous.forced_saturated.bipartition(forbidden, range(n), words, meter)
        if not sides:
            meter.visit('private_odd_cycle')
            return None
        graph = [list(previous.tree.indices(mask)) for mask in forbidden]
        meter.reserve(sum(map(len, graph)) + 6*n)
        mate = [-1] * n
        for row in sides[0]:
            if graph[row]:
                meter.visit('private_augmentation')
                matching.augment(graph, mate, row, meter)
        # Both color classes use the original local indices, so the offset is zero.
        minimum = split.cover(graph, mate, sides[0], 0, meter)
        cover = set(minimum['pairs']) | set(minimum['columns'])

    packing = [row for i, row in enumerate(rows) if i not in cover]
    classes = [[rows[i], rows[other]] for i, other in enumerate(mate) if i < other]
    classes.extend([row] for i, row in enumerate(rows) if mate[i] < 0)
    meter.visit('private_optimum_witness', 8 * n)
    if len(classes) != len(packing):
        raise AssertionError('Occupancy and exclusion bound disagree')
    return packing, classes


def private_evidence(matrix, columns, parts, source, meter, fast_pairs=True):
    """Disjoint private supports allow their largest occupancies to coexist."""
    height, width = len(matrix), len(columns)
    optima = {}
    savings = 0
    meter.reserve(12 * height + 5 * width)
    for rows, (col,) in parts:
        with matching.cells.workspace(meter):
            result = private_optimum(rows, columns[col], meter, fast_pairs=fast_pairs)
        if result is None:
            return None
        packing, classes = result
        optima[col] = packing, classes
        savings += len(packing) - 1
        meter.visit('combine_private_column')
    if width + savings >= height:
        chosen = {}
        for col, (packing, _) in optima.items():
            for row in packing[1:]:
                chosen[packing[0], row] = col
        return 'private-column-model', pairs.source_model(matrix, chosen, source, meter)

    # Every row outside this column's sharing support conflicts with every
    # other row here, so all of them fit in the first exclusion class.
    size = height * width
    meter.reserve(5 * size + 8 * (height + width))
    meter.visit('emit_private_capacity', (10 + size.bit_length()) * size)
    groups = []
    for j in range(width):
        if j in optima:
            _, classes = optima[j]
            members = {row for group in classes for row in group}
            first = classes[0] + [row for row in range(height) if row not in members]
            classes = [first, *classes[1:]]
        else:
            classes = [range(height)]
        groups.extend(sorted(matrix[row][j] for row in group) for group in classes)
    return 'private-column-deficit', dict(format=pairs.prior.capacity.FORMAT,
                                          demands=[sorted(row) for row in matrix], groups=groups)


def propose(source, meter, depth=matching.DEPTH, *, fast_pairs=True):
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
                    chosen, cover = pairs.match_resources(domains, width, height - width, meter)
                    if cover is None:
                        mode, proof = 'pair-resource-model', pairs.source_model(matrix, chosen, source, meter)
                    else:
                        mode, proof = 'pair-resource-deficit', pairs.capacity_core(matrix, domains, cover, meter)
            if proof is None:
                with matching.cells.workspace(meter):
                    found_split = split.find_split(columns, height, meter)
                    if found_split is not None:
                        mode, proof = split.solve_split(matrix, found_split[1], found_split[0], source, meter, True)
            if proof is None:
                with matching.cells.workspace(meter):
                    if height == 2*width-1:
                        result = previous.previous.singleton_evidence(matrix, columns, source, meter)
                    else:
                        result = previous.forced_saturated.saturated_evidence(matrix, columns, source, meter)
                if result is not None:
                    mode, proof = result
            if proof is None:
                parts = components.components(columns, True, meter)
                private = parts and all(len(cols) == 1 for _, cols in parts)
                with matching.cells.workspace(meter):
                    result = None
                    if private:
                        result = private_evidence(matrix, columns, parts, source, meter, fast_pairs)
                    elif parts and height in (2*width-1, 2*width):
                        result = previous.occupancy_evidence(matrix, columns, source, meter)
                if result is not None:
                    mode, proof = result
                elif len(parts) > 1:
                    mode, proof = previous.forced.previous.local_evidence(matrix, columns, parts, source, meter, True)
                else:
                    mode, proof = previous.forced.previous.frontier.evidence(matrix, columns, source, meter, 'ordered', None)
    if proof is None:
        return pairs.stars.propose(source, meter, depth)
    words = evidence_words(proof)
    meter.reserve(words)
    meter.visit('retain_evidence', words)
    return mode, proof


def decide(source, meter, depth=matching.DEPTH, **options):
    mode, proof = propose(source, meter, depth, **options)
    return mode, matching.cells.Answer('open' if proof is None else check(source, proof, meter, depth), proof)
