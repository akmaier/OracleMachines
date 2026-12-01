"""Split a single chord into two exact pairing choices and share matching state."""
from experiments import cnf_singleton_cycle as previous

matching, pairs, split = previous.matching, previous.pairs, previous.split
components, forced, tree = previous.components, previous.forced, previous.tree
FORMAT = 'cnf-one-singleton-chord-v1'


def edge(a, b):
    return (a, b) if a < b else (b, a)


def chord_partition(partners, meter):
    """The unique chord joins the only two degree-three vertices."""
    height = len(partners)
    words = (height + 63) // 64
    meter.visit('recognize_single_chord', (4 + words)*height)
    branch = [i for i, mask in enumerate(partners) if mask.bit_count() == 3]
    if len(branch) != 2:
        return None
    a, b = branch
    if not partners[a] & (1 << b):
        return None
    meter.reserve((4 + words)*height)
    backbone = partners.copy()
    backbone[a] ^= 1 << b
    backbone[b] ^= 1 << a
    parts = previous.paths_and_cycle(backbone, meter)
    if parts is None:
        return None
    paths, cycle = parts
    if a not in cycle or b not in cycle:
        return None
    return paths, cycle, (a, b)


def path_pairs(path):
    return [edge(a, b) for a, b in zip(path[::2], path[1::2])]


def pairings(cycle, chord, take, meter):
    """Visit neighboring pairings in each branch, changing one pair at a time."""
    size = len(cycle)
    meter.visit('index_chord_arcs', 5*size)
    if not take:
        for i in range(size):
            start = (2*i + 1) % size
            meter.visit('form_chord_pairing', 6*size)
            yield path_pairs(cycle[start:] + cycle[:start])
        return
    i, j = sorted(cycle.index(row) for row in chord)
    odd, even = cycle[i+1:j], cycle[j+1:] + cycle[:i]
    if len(even) % 2:
        odd, even = even, odd
    fixed = [chord] + path_pairs(even)
    for singleton in range(0, len(odd), 2):
        meter.visit('form_chord_pairing', 6*size)
        yield fixed + path_pairs(odd[:singleton]) + path_pairs(odd[singleton+1:])


def pool_has_capacity(common, edges, domains, half, owner, meter):
    """Use already assigned fixed pairs as a lower bound on matching outside the cycle pool."""
    pool = set()
    for pair in edges:
        meter.visit('index_chord_pool', 2+len(domains[pair]))
        pool.update(domains[pair])
    # For any subset of fixed pairs, at most len(common)-outside can lack
    # their own column outside the pool. No subset then proves a shortage.
    meter.visit('count_existing_outside_matches', 4*len(owner))
    outside = sum(0 <= slot < len(common) and j not in pool for j, slot in enumerate(owner))
    return len(pool) + outside >= half + len(common)


def solve_chord(matrix, paths, cycle, chord, domains, source, meter, reuse=True, skip=True, pool_bound=True, reuse_pool=True):
    width, size = len(matrix[0]), len(cycle)
    common = [pair for path in paths for pair in path_pairs(path)]
    edges = [edge(a, cycle[(i+1) % size]) for i, a in enumerate(cycle)] + [chord]
    proof = dict(format=FORMAT, matrix=matrix, paths=paths, cycle=cycle, chord=list(chord))
    meter.reserve(36*(width+size) + 32)
    meter.visit('index_chord_slots', 8*(width+size))
    witnesses = []
    owners = [None]*width
    last_branch = None
    for take in (False, True):
        for varying in pairings(cycle, chord, take, meter):
            active = common + varying
            slots = {pair: i for i, pair in enumerate(active)}
            meter.visit('index_chord_candidate', 5*width)
            covered = False
            for witness, origin in witnesses:
                meter.visit('test_chord_witness', 2+len(witness))
                if all(pair in slots for pair in witness):
                    covered = True
                    if skip:
                        meter.visit('cross_chord_skip' if origin != take else 'within_chord_skip')
                    break
            if covered and skip:
                continue
            meter.visit('chord_matching_candidate')
            owner = [slots.get(pair, -1) for pair in owners] if reuse else [-1]*width
            matched = set(owner) - {-1}
            count = len(matched)
            meter.visit('remap_chord_matching', 6*width)
            meter.visit('retained_chord_matches', count)
            if last_branch is not None and last_branch != take:
                meter.visit('across_branch_matches', count)
            for i in range(len(active)):
                if i in matched:
                    continue
                changes = []
                with tree.scratch(meter, 10*max(0, count-i)):
                    hall = tree.augment(active, i, domains, owner, changes, meter)
                meter.release(3*len(changes))
                if hall is not None:
                    break
                count += 1
            else:
                chosen = {active[i]: j for j, i in enumerate(owner) if i >= 0}
                meter.visit('used_chord_model' if take else 'omitted_chord_model')
                return 'chord-model', pairs.source_model(matrix, chosen, source, meter)
            owners = [active[i] if i >= 0 else None for i in owner]
            if (last_branch is None and pool_bound
                    and (not reuse_pool or not pool_has_capacity(common, edges, domains, size//2, owner, meter))):
                with matching.cells.workspace(meter):
                    subset = previous.pool_shortage(common, edges, domains, size//2, width, meter)
                if subset is not None:
                    return 'chord-pool-shortage', dict(proof, pool_pairs=subset)
            last_branch = take
            if covered:
                continue
            witness = tuple(active[i] for i in hall)
            meter.reserve(8 + 8*len(hall))
            meter.visit('retain_chord_hall', 6 + 6*len(hall))
            witnesses.append((witness, take))
    halls = [[list(pair) for pair in witness] for witness, _ in witnesses]
    return 'chord-shortage', dict(proof, halls=halls)


def singleton_evidence(matrix, columns, source, meter, reuse=True, skip=True, pool_bound=True, reuse_pool=True):
    if len(matrix) != 2*len(columns)-1:
        return None
    graph = forced.sharing_graph(columns, len(matrix), meter)
    if graph is None:
        return None
    partners, domains = graph
    parts = previous.paths_and_cycle(partners, meter)
    if parts is not None:
        paths, cycle = parts
        if not cycle:
            return previous.previous.solve_paths(matrix, paths, domains, source, meter, reuse, skip)
        return previous.solve_cycle(matrix, paths, cycle, domains, source, meter, reuse, skip, pool_bound)
    partition = chord_partition(partners, meter)
    if partition is not None:
        return solve_chord(matrix, *partition, domains, source, meter, reuse, skip, pool_bound, reuse_pool)
    return None


def propose(source, meter, depth=matching.DEPTH, *, reuse=True, skip=True, pool_bound=True, reuse_pool=True):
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
                        result = singleton_evidence(matrix, columns, source, meter, reuse, skip, pool_bound, reuse_pool)
                    else:
                        result = previous.previous.previous.saturated_evidence(matrix, columns, source, meter)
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
    return (20 + forced.previous.prior.source_size(proof['matrix']) + len(proof['cycle'])
            + sum(4 + len(path) for path in proof['paths'])
            + 4*len(proof.get('pool_pairs',())) + sum(4 + 4*len(hall) for hall in proof.get('halls',())))


def chord_permissions(source, matrix, paths, cycle, chord, meter):
    """Bind the chord, cycle and even paths to the original signed demand and binary clauses."""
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
    if type(cycle) is not list or len(cycle) < 3 or len(cycle) % 2 == 0:
        raise ValueError('Expected an odd cycle')
    if len(cycle) > height or len(paths) > (height-len(cycle))//2:
        raise ValueError('Too many paths or cycle vertices')
    for path in [*paths, cycle]:
        if type(path) is not list or not path or len(path) > height or (path is not cycle and len(path) % 2):
            raise ValueError('Empty or malformed path')
        for i, row in enumerate(path):
            if type(row) is not int or not 0 <= row < height or row in seen:
                raise ValueError('Invalid or overlapping path')
            seen.add(row)
            if i:
                a, b = sorted((row, path[i-1]))
                allowed[b] |= 1 << a
    a, b = sorted((cycle[0],cycle[-1]))
    allowed[b] |= 1 << a
    if (type(chord) is not list or len(chord) != 2 or any(type(i) is not int or i not in cycle for i in chord)
            or chord[0] >= chord[1] or allowed[chord[1]] & (1 << chord[0])):
        raise ValueError('Invalid chord endpoints')
    allowed[chord[1]] |= 1 << chord[0]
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
        raise ValueError('Missing demand or extra sharing edge outside the cycle partition')
    # Every triangle in a simple cycle with one chord contains that chord.
    a, b = chord
    i = cycle.index(a)
    for c in (cycle[i-1], cycle[(i+1) % len(cycle)]):
        u, v = edge(a, c)
        x, y = edge(b, c)
        meter.visit('verify_chord_triangle', (7 + 4*words)*width)
        if any(col[b] & (1 << a) and col[v] & (1 << u) and col[y] & (1 << x) for col in columns):
            raise ValueError('Three demands can occupy the same column')
    return columns


def check_chord(source, proof, meter):
    field = 'pool_pairs' if 'pool_pairs' in proof else 'halls'
    if set(proof) != {'format','matrix','paths','cycle','chord',field} or type(proof[field]) is not list:
        raise ValueError('Malformed chord certificate')
    matrix, paths, cycle, chord = (proof[k] for k in ('matrix','paths','cycle','chord'))
    columns = chord_permissions(source, matrix, paths, cycle, chord, meter)
    size, width, chord = len(cycle), len(columns), tuple(chord)
    words = (len(matrix)+63)//64
    meter.reserve((24+4*words)*len(matrix))
    fixed = {pair for path in paths for pair in path_pairs(path)}
    internal = {edge(a, cycle[i-1]) for i, a in enumerate(cycle)} | {chord}
    eligible = fixed | internal
    support = {}

    def column_mask(pair):
        if pair not in support:
            a, b = pair
            meter.visit('bind_chord_domains', (5+words)*width)
            support[pair] = sum(1 << j for j, col in enumerate(columns) if col[b] & (1 << a))
        return support[pair]

    def read_pairs(raw, allowed):
        if type(raw) is not list or len(raw) > len(allowed):
            raise ValueError('Invalid pair set')
        selected = set()
        for pair in raw:
            meter.visit('read_chord_proof_pair', 5)
            if type(pair) is not list or len(pair) != 2 or any(type(i) is not int for i in pair):
                raise ValueError('Malformed pair')
            key = tuple(pair)
            if key not in allowed or key in selected:
                raise ValueError('Repeated or ineligible pair')
            selected.add(key)
        return selected

    def resource_count(selected):
        mask = 0
        for pair in selected:
            meter.visit('union_chord_domains', 2+words)
            mask |= column_mask(pair)
        return mask.bit_count()

    if field == 'pool_pairs':
        subset = read_pairs(proof[field], fixed)
        if resource_count(internal | subset) >= size//2 + len(subset):
            raise ValueError('Enough columns in the chord pool')
        return
    witnesses = []
    for hall in proof[field]:
        meter.reserve(5 + 6*len(hall) if isinstance(hall, list) else 5)
        witness = read_pairs(hall, eligible)
        if resource_count(witness) >= len(witness):
            raise ValueError('Hall witness lacks a strict shortage')
        witnesses.append(witness)
    # Independent coverage check: remove each singleton, and optionally the
    # chord endpoints. Every remaining cycle run must pair in traversal order.
    for i, singleton in enumerate(cycle):
        for take in (False, True):
            if take and singleton in chord:
                continue
            selected = fixed.copy()
            if take:
                selected.add(chord)
            unmatched = None
            for n in range(1, size+1):
                row = cycle[(i+n) % size]
                meter.visit('check_chord_run', 5)
                if row == singleton or take and row in chord:
                    if unmatched is not None:
                        break
                elif unmatched is None:
                    unmatched = row
                else:
                    selected.add(edge(unmatched, row))
                    unmatched = None
            else:
                for witness in witnesses:
                    meter.visit('check_chord_coverage', 2+len(witness))
                    if witness <= selected:
                        break
                else:
                    raise ValueError('Uncovered pairing in chord partition')


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof, dict) and proof.get('format') == FORMAT:
        with matching.cells.workspace(meter):
            check_chord(source, proof, meter)
        return 'unsat'
    return previous.check(source, proof, meter, depth)


def decide(source, meter, depth=matching.DEPTH, *, reuse=True, skip=True, pool_bound=True, reuse_pool=True):
    mode, proof = propose(source, meter, depth, reuse=reuse, skip=skip, pool_bound=pool_bound, reuse_pool=reuse_pool)
    verdict = 'open' if proof is None else check(source, proof, meter, depth)
    return mode, matching.cells.Answer(verdict, proof)
