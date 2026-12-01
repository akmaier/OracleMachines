"""Rotate a singleton around an odd demand cycle while retaining resource matches."""
from experiments import cnf_singleton_paths as previous

matching, pairs, split = previous.matching, previous.pairs, previous.split
components, forced, tree = previous.components, previous.forced, previous.tree
FORMAT = 'cnf-one-singleton-cycle-v1'


def paths_and_cycle(partners, meter):
    """Peel paths from their endpoints, then walk a single remaining odd cycle."""
    height = len(partners)
    words = (height+63)//64
    meter.reserve(6*height + 5*words)
    meter.visit('classify_singleton_graph', (4 + words)*height)
    if any(mask.bit_count() > 2 for mask in partners):
        return None
    remaining = (1 << height)-1

    def walk(row):
        nonlocal remaining
        order = []
        while True:
            order.append(row)
            remaining ^= 1 << row
            options = remaining & partners[row]
            meter.visit('walk_demand_path', 6 + 4*words)
            if not options:
                return order
            row = (options & -options).bit_length()-1

    paths = []
    for row, neighbors in enumerate(partners):
        if neighbors.bit_count() < 2 and remaining & (1 << row):
            paths.append(walk(row))
    if not remaining:
        return paths, []
    if any(len(path) % 2 for path in paths):
        return None
    cycle = walk((remaining & -remaining).bit_length()-1)
    if remaining or len(cycle) % 2 == 0:
        return None
    return paths, cycle


def covered_rotations(hall, fixed, step, half, meter):
    """A cycle pair stays active for half successive rotations, including this one."""
    period = 2*half+1
    low, high = step-half+1, step+half-1
    meter.visit('index_cycle_witness', 6*len(hall))
    changing = [i-fixed for i in hall if i >= fixed]
    if not changing:
        return (1 << period)-1
    for slot in changing:
        end = step + (slot-step) % half
        low, high = max(low, end-half+1), min(high, end)
    words = (period+63)//64
    meter.visit('mark_cycle_rotations', (4+words)*(high-low+1))
    return sum(1 << (pos % period) for pos in range(low, high+1))


def pool_shortage(common, edges, domains, half, width, meter):
    """Bound how many fixed pairs can avoid the pool needed by the cycle's pairs."""
    pool = set()
    meter.reserve(6*width + 4*len(common))
    for edge in edges:
        pool.update(domains[edge])
        meter.visit('index_cycle_pool', 2+len(domains[edge]))
    if len(pool) < half:
        return []
    needed = len(common) + half - len(pool)
    if needed <= 0:
        return None
    outside = {}
    for pair in common:
        outside[pair] = [j for j in domains[pair] if j not in pool]
        meter.reserve(4 + len(outside[pair]))
        meter.visit('index_outside_resources', 3+2*len(domains[pair]))
    _, cover = pairs.match_resources(outside,width,needed,meter)
    if cover is None:
        return None
    covered_pairs, _ = cover
    return [list(pair) for pair in common if pair not in covered_pairs]


def solve_cycle(matrix, paths, cycle, domains, source, meter, reuse=True, skip=True, pool_bound=True):
    size, width = len(cycle), len(matrix[0])
    half = size//2
    edges = [tuple(sorted((row,cycle[(i+1)%size]))) for i,row in enumerate(cycle)]
    common = [tuple(sorted(pair)) for path in paths for pair in zip(path[::2],path[1::2])]
    fixed = len(common)
    active = common + edges[1::2]
    owner = [-1]*width
    pending = (1 << size)-1
    meter.reserve(12*(width+size) + 10)
    meter.visit('index_singleton_cycle', 8*(width+size))
    halls = []
    step = prior = 0
    while step < size:
        changed = set()
        for turn in range(prior, step):
            slot = fixed + turn % half
            active[slot] = edges[2*turn % size]
            changed.add(slot)
        meter.visit('rotate_singleton_pairs', 6*(step-prior))
        meter.visit('cycle_candidate')
        meter.visit('select_cycle_slots', 5*width)
        for j, slot in enumerate(owner):
            if not reuse or slot in changed:
                owner[j] = -1
        matched = set(owner)
        count = sum(i >= 0 for i in matched)
        meter.visit('retained_cycle_matches', count)
        for i in range(len(active)):
            if i in matched:
                continue
            changes = []
            with tree.scratch(meter, 10*max(0,count-i)):
                hall = tree.augment(active,i,domains,owner,changes,meter)
            meter.release(3*len(changes))
            if hall is not None:
                break
            count += 1
        else:
            chosen = {active[slot]: j for j,slot in enumerate(owner) if slot >= 0}
            return 'singleton-cycle-model', pairs.source_model(matrix,chosen,source,meter)
        if step == 0 and pool_bound:
            with matching.cells.workspace(meter):
                subset = pool_shortage(common,edges,domains,half,width,meter)
            if subset is not None:
                meter.reserve(4+4*len(subset))
                meter.visit('retain_cycle_pool', 4+4*len(subset))
                return 'singleton-cycle-pool-shortage', dict(format=FORMAT,matrix=matrix,paths=paths,
                                                             cycle=cycle,pool_pairs=subset)
        if pending & (1 << step):
            halls.append([list(active[i]) for i in hall])
            meter.reserve(4 + 4*len(hall))
            meter.visit('retain_cycle_hall', 4 + 4*len(hall))
            pending &= ~covered_rotations(hall,fixed,step,half,meter)
        prior = step
        if skip:
            if not pending:
                break
            step = (pending & -pending).bit_length()-1
        else:
            step += 1
    return 'singleton-cycle-shortage', dict(format=FORMAT,matrix=matrix,paths=paths,cycle=cycle,halls=halls)


def singleton_evidence(matrix, columns, source, meter, reuse=True, skip=True, pool_bound=True):
    if len(matrix) != 2*len(columns)-1:
        return None
    graph = forced.sharing_graph(columns,len(matrix),meter)
    if graph is None:
        return None
    partners, domains = graph
    parts = paths_and_cycle(partners,meter)
    if parts is None:
        return None
    paths, cycle = parts
    if not cycle:
        return previous.solve_paths(matrix,paths,domains,source,meter,reuse,skip)
    return solve_cycle(matrix,paths,cycle,domains,source,meter,reuse,skip,pool_bound)


def propose(source, meter, depth=matching.DEPTH, *, reuse=True, skip=True, pool_bound=True):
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
                        result = singleton_evidence(matrix, columns, source, meter, reuse, skip, pool_bound)
                    else:
                        result = previous.previous.saturated_evidence(matrix, columns, source, meter)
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
    return (16 + forced.previous.prior.source_size(proof['matrix']) + len(proof['cycle'])
            + sum(4 + len(path) for path in proof['paths'])
            + 4*len(proof.get('pool_pairs',())) + sum(4 + 4*len(hall) for hall in proof.get('halls',())))


def cycle_permissions(source, matrix, paths, cycle, meter):
    """Bind the submitted cycle and even paths to the original signed demand and binary clauses."""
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
        if type(path) is not list or not path or (path is not cycle and len(path) % 2):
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
    if len(cycle) == 3:
        a,b,c = sorted(cycle)
        meter.visit('check_triangle_cycle', (5+3*words)*width)
        if any(col[b] & (1 << a) and col[c] & (1 << a) and col[c] & (1 << b) for col in columns):
            raise ValueError('Three demands can occupy the same column')
    return columns


def check_cycle(source, proof, meter):
    """Check resource shortages and their coverage in vertex order, independently of discovery."""
    base = {'format','matrix','paths','cycle'}
    field = 'pool_pairs' if 'pool_pairs' in proof else 'halls'
    if set(proof) != base | {field} or type(proof[field]) is not list:
        raise ValueError('Malformed singleton-cycle certificate')
    matrix, paths, cycle = proof['matrix'], proof['paths'], proof['cycle']
    columns = cycle_permissions(source,matrix,paths,cycle,meter)
    size = len(cycle)
    words = (len(matrix)+63)//64
    meter.reserve((6+words)*(len(matrix)+size))
    if field == 'pool_pairs':
        fixed = {tuple(sorted(pair)) for path in paths for pair in zip(path[::2],path[1::2])}
        binding = [tuple(sorted((a,cycle[(i+1)%size]))) for i,a in enumerate(cycle)]
        for pair in proof[field]:
            if type(pair) is not list or len(pair) != 2 or any(type(i) is not int for i in pair):
                raise ValueError('Invalid fixed pair in cycle pool')
            key = tuple(pair)
            if key not in fixed:
                raise ValueError('Repeated or unforced pool pair')
            fixed.remove(key)
            binding.append(key)
        touched = set()
        for a,b in binding:
            touched.update(j for j,col in enumerate(columns) if col[b] & (1 << a))
            meter.visit('bind_cycle_pool', (4+words)*len(columns))
        if len(touched) >= size//2 + len(proof[field]):
            raise ValueError('Cycle pool admits enough distinct resources')
        return
    all_rows = (1 << size)-1
    required = {tuple(sorted(pair)): all_rows for path in paths for pair in zip(path[::2],path[1::2])}
    # Edge (0,1) is forced after removing vertices 2,4,...,size-1.
    # Advancing both endpoints by one rotates that set in vertex order.
    edge_mask = sum(1 << i for i in range(2,size,2))
    meter.visit('bind_cycle_pairings', (8+4*words)*size)
    for i, a in enumerate(cycle):
        b = cycle[(i+1)%size]
        required[tuple(sorted((a,b)))] = edge_mask
        edge_mask = ((edge_mask << 1) & all_rows) | (edge_mask >> (size-1))
    covered = 0
    for hall in proof['halls']:
        if type(hall) is not list or not hall or len(hall) >= len(columns):
            raise ValueError('Invalid cycle Hall set')
        branch_mask = all_rows
        touched, seen = set(), set()
        for pair in hall:
            if type(pair) is not list or len(pair) != 2 or any(type(i) is not int for i in pair):
                raise ValueError('Invalid Hall pair')
            key = tuple(pair)
            if key not in required or key in seen:
                raise ValueError('Repeated or ineligible Hall pair')
            seen.add(key)
            branch_mask &= required[key]
            a,b = key
            touched.update(j for j,col in enumerate(columns) if col[b] & (1 << a))
            meter.visit('bind_cycle_hall_domains', (5+words)*len(columns))
        if not (branch_mask & ~covered) or len(touched) >= len(hall):
            raise ValueError('Witness covers no new singleton or has no shortage')
        covered |= branch_mask
    if covered != all_rows:
        raise ValueError('Missing singleton on cycle')


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof, dict) and proof.get('format') == FORMAT:
        with matching.cells.workspace(meter):
            check_cycle(source,proof,meter)
        return 'unsat'
    return previous.check(source,proof,meter,depth)


def decide(source, meter, depth=matching.DEPTH, *, reuse=True, skip=True, pool_bound=True):
    mode, proof = propose(source,meter,depth,reuse=reuse,skip=skip,pool_bound=pool_bound)
    verdict = 'open' if proof is None else check(source,proof,meter,depth)
    return mode, matching.cells.Answer(verdict,proof)
