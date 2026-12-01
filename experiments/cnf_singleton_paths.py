"""Match paths of demand partners when exactly one demand must occupy a column alone."""
from experiments import cnf_demand_resource_hall as previous

matching, pairs, split = previous.matching, previous.pairs, previous.split
components, forced, tree = previous.components, previous.forced, previous.previous
FORMAT = 'cnf-one-singleton-paths-v1'


def paths_from_graph(partners, meter):
    """Include isolated demands. A cycle or branching component declines this route."""
    height = len(partners)
    words = (height + 63) // 64
    meter.reserve(6*height + 5*words)
    meter.visit('classify_singleton_graph', (4 + words)*height)
    if any(mask.bit_count() > 2 for mask in partners):
        return None
    remaining = (1 << height) - 1
    paths = []
    for row, neighbors in enumerate(partners):
        if neighbors.bit_count() > 1 or not remaining & (1 << row):
            continue
        path = []
        while True:
            path.append(row)
            remaining ^= 1 << row
            options = remaining & partners[row]
            meter.visit('walk_demand_path', 6 + 4*words)
            if not options:
                break
            row = options.bit_length() - 1
        paths.append(path)
    return None if remaining else paths


def pair_slots(paths, odd, meter):
    """The odd path has two pair types per slot. Moving the singleton exchanges one."""
    meter.reserve(8*sum(map(len, paths)) + 8)
    meter.visit('index_singleton_slots', 6*sum(map(len, paths)))
    common = [tuple(sorted((a, b))) for path in paths if path is not odd
              for a, b in zip(path[::2], path[1::2])]
    left = [tuple(sorted(pair)) for pair in zip(odd[::2], odd[1::2])]
    right = [tuple(sorted(pair)) for pair in zip(odd[1::2], odd[2::2])]
    return common, left, right


def next_singleton(hall, fixed, position, last):
    # At transition k -> k+1 only slot fixed+k changes. Earlier slots and
    # pairs on even paths keep their resource domains for all later candidates.
    return 1 + min((i-fixed for i in hall if i >= fixed+position), default=last)


def solve_paths(matrix, paths, domains, source, meter, reuse=True, skip=True):
    odd = [path for path in paths if len(path) % 2]
    proof = dict(format=FORMAT, matrix=matrix, paths=paths, halls=[])
    if len(odd) > 1:
        return 'excess-odd-paths', proof
    common, left, right = pair_slots(paths, odd[0], meter)
    fixed, last, width = len(common), len(left), len(matrix[0])
    owner = [-1]*width
    meter.reserve(8*width + 8)
    position = prior_position = covered_until = 0
    while position <= last:
        active = common + left[:position] + right[position:]
        meter.visit('singleton_candidate')
        meter.visit('select_singleton_slots', 5*width)
        if not reuse:
            owner = [-1]*width
        # A jump may change several slots. Keep every other existing assignment.
        for j, slot in enumerate(owner):
            if fixed+prior_position <= slot < fixed+position:
                owner[j] = -1
        matched = set(owner)
        assigned_count = sum(i >= 0 for i in matched)
        meter.visit('retained_singleton_matches', assigned_count)
        for i in range(len(active)):
            if i in matched:
                continue
            changes = []
            # The inherited search budgets for i earlier owners. Reuse can leave
            # later slots matched too, all of which its alternating tree can reach.
            with tree.scratch(meter, 10*max(0, assigned_count-i)):
                hall = tree.augment(active, i, domains, owner, changes, meter)
            meter.release(3*len(changes))
            if hall is not None:
                break
            assigned_count += 1
        else:
            chosen = {active[slot]: j for j, slot in enumerate(owner) if slot >= 0}
            return 'singleton-path-model', pairs.source_model(matrix, chosen, source, meter)
        # Evidence always stores only the halls needed to cover the candidates.
        if position >= covered_until:
            proof['halls'].append(hall)
            meter.reserve(4 + len(hall))
            meter.visit('retain_singleton_hall', 4 + len(hall))
            covered_until = next_singleton(hall, fixed, position, last)
        prior_position = position
        position = covered_until if skip else position+1
    return 'singleton-path-shortage', proof


def singleton_evidence(matrix, columns, source, meter, reuse=True, skip=True):
    if len(matrix) != 2*len(columns)-1:
        return None
    graph = forced.sharing_graph(columns, len(matrix), meter)
    if graph is None:
        return None
    partners, domains = graph
    paths = paths_from_graph(partners, meter)
    if paths is None:
        return None
    return solve_paths(matrix, paths, domains, source, meter, reuse, skip)


def propose(source, meter, depth=matching.DEPTH, *, reuse=True, skip=True):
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
                        result = singleton_evidence(matrix, columns, source, meter, reuse, skip)
                    else:
                        result = previous.saturated_evidence(matrix, columns, source, meter)
                if result is not None:
                    mode, proof = result
            if proof is None:
                parts = components.components(columns, True, meter)
                if len(parts) > 1:
                    mode, proof = forced.previous.local_evidence(matrix, columns, parts, source, meter, True)
                else:
                    mode, proof = forced.previous.frontier.evidence(matrix, columns, source, meter, 'ordered', None)
    if proof is None:
        return pairs.stars.propose(source, meter, depth)
    words = evidence_words(proof)
    meter.reserve(words)
    meter.visit('retain_evidence', words)
    return mode, proof


def evidence_words(proof):
    if not isinstance(proof, dict) or proof.get('format') != FORMAT:
        return previous.evidence_words(proof)
    return (12 + forced.previous.prior.source_size(proof['matrix'])
            + sum(4 + len(path) for path in proof['paths'])
            + sum(4 + len(hall) for hall in proof['halls']))


def path_permissions(source, matrix, paths, meter):
    """Bind the submitted path supergraph to the original signed demand and binary clauses."""
    if (type(source) not in (tuple, list) or type(matrix) is not list or not matrix
            or type(matrix[0]) is not list or type(paths) is not list):
        raise ValueError('Missing source or path matrix')
    height, width = len(matrix), len(matrix[0])
    if width < 3 or height != 2*width-1:
        raise ValueError('Exactly one singleton is required')
    words = (height+63)//64
    meter.reserve((16+words)*height*width + (10+words)*height)
    meter.visit('index_singleton_matrix', height*width*(5 + width.bit_length() + words))
    allowed, seen = [0]*height, set()
    for path in paths:
        if type(path) is not list or not path:
            raise ValueError('Empty or malformed path')
        for i, row in enumerate(path):
            if type(row) is not int or not 0 <= row < height or row in seen:
                raise ValueError('Invalid or overlapping path')
            seen.add(row)
            if i:
                a, b = sorted((row, path[i-1]))
                allowed[b] |= 1 << a
    if len(seen) != height:
        raise ValueError('Missing demand in path partition')
    pending, positions = set(), {}
    for i, row in enumerate(matrix):
        if type(row) is not list or len(row) != width or any(type(v) is not int or not v for v in row):
            raise ValueError('Invalid signed demand')
        pending.add(tuple(sorted(row)))
        for j, literal in enumerate(row):
            positions[-literal] = j, i
    if len({abs(v) for v in positions}) != height*width:
        raise ValueError('Repeated demand variable')
    columns = [[(1 << i)-1 for i in range(height)] for _ in range(width)]
    for clause in source:
        if type(clause) not in (tuple, list) or any(type(v) is not int or not v for v in clause):
            raise ValueError('Invalid source clause')
        meter.visit('scan_singleton_source', 2 + len(clause))
        if len(clause) != 2:
            with tree.scratch(meter, 4*len(clause)+2):
                meter.visit('normalize_singleton_clause', (4+len(clause).bit_length())*len(clause))
                items = set(clause)
                if len(items) != 2:
                    pending.discard(tuple(sorted(items)))
                    continue
                x, y = items
        else:
            x, y = clause
        a, b = positions.get(x), positions.get(y)
        if a is not None and b is not None and a[0] == b[0]:
            low, high = sorted((a[1], b[1]))
            columns[a[0]][high] &= ~(1 << low)
            meter.visit('bind_singleton_exclusion', 4+words)
    meter.visit('check_path_supergraph', (3+words)*height*width)
    if pending or any(mask & ~allowed[i] for col in columns for i, mask in enumerate(col)):
        raise ValueError('Missing source demand or off-path exclusion')
    return columns


def check_paths(source, proof, meter):
    if set(proof) != {'format','matrix','paths','halls'} or type(proof['halls']) is not list:
        raise ValueError('Malformed singleton certificate')
    matrix, paths, halls = proof['matrix'], proof['paths'], proof['halls']
    columns = path_permissions(source, matrix, paths, meter)
    odd = [path for path in paths if len(path) % 2]
    if len(odd) > 1:
        if halls:
            raise ValueError('Extraneous singleton branches')
        return
    common, left, right = pair_slots(paths, odd[0], meter)
    position, last = 0, len(left)
    words = (len(matrix)+63)//64
    for hall in halls:
        if position > last:
            raise ValueError('Extra singleton branch')
        active = common + left[:position] + right[position:]
        if (type(hall) is not list or not hall or len(hall) > len(active)
                or any(type(i) is not int or not 0 <= i < len(active) for i in hall)
                or len(set(hall)) != len(hall)):
            raise ValueError('Invalid singleton Hall subset')
        touched = set()
        meter.visit('bind_singleton_hall', len(active) + (4+words)*len(columns)*len(hall))
        for i in hall:
            a, b = active[i]
            touched.update(j for j, col in enumerate(columns) if col[b] & (1 << a))
        if len(touched) >= len(hall):
            raise ValueError('Singleton branch has no resource shortage')
        position = next_singleton(hall, len(common), position, last)
    if position <= last:
        raise ValueError('Missing singleton branch')


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof, dict) and proof.get('format') == FORMAT:
        with matching.cells.workspace(meter):
            check_paths(source, proof, meter)
        return 'unsat'
    return previous.check(source, proof, meter, depth)


def decide(source, meter, depth=matching.DEPTH, *, reuse=True, skip=True):
    mode, proof = propose(source, meter, depth, reuse=reuse, skip=skip)
    verdict = 'open' if proof is None else check(source, proof, meter, depth)
    return mode, matching.cells.Answer(verdict, proof)
