"""Pack triangle-free sharing options with row, column, and signed-link conflicts."""
from . import cnf_row_repair as prior

slots = prior.slots
packed, matching, workspace = prior.packed, prior.matching, prior.workspace
FORMAT = 'cnf-pair-options-v1'
MAX_OPTIONS = 128


def option_graph(lower, links, meter, stats=None):
    """Return all permitted pairs and compatibility masks, or decline a triangle."""
    height = len(lower[0])
    options, cells = [], {}
    rows = [0] * height
    columns = [0] * len(lower)
    meter.reserve(3 * (height + len(lower)))
    meter.visit('scan_pair_option_masks', 2 * height * len(lower))
    for j, column in enumerate(lower):
        for b, mask in enumerate(column):
            while mask:
                bit = mask & -mask
                a = bit.bit_length() - 1
                mask ^= bit
                meter.visit('screen_pair_triangle', 7 + 3 * ((height + 63) // 64))
                # Any triangle has a highest row b and an edge between its two lower neighbors.
                if column[a] & column[b] or len(options) >= MAX_OPTIONS:
                    return None
                choice = 1 << len(options)
                words = 1 + len(options) // 64
                meter.reserve(16 + 6 * words)
                meter.visit('index_pair_option', 12 + 5 * words)
                options.append((j, (a, b)))
                columns[j] |= choice
                for r in (a, b):
                    rows[r] |= choice
                    cells[j, r] = cells.get((j, r), 0) | choice

    n = len(options)
    words = (n + 63) // 64
    all_options = (1 << n) - 1
    meter.visit('bind_option_resources', (6 + 4 * words) * n)
    neighbors = [all_options & ~(columns[j] | rows[a] | rows[b]) for j, (a,b) in options]
    largest_product = 0
    for x, y in links:
        left, right = cells.get(x, 0), cells.get(y, 0)
        meter.visit('look_up_option_link', 3)
        if not left or not right:
            continue
        if stats is not None:
            largest_product = max(largest_product, left.bit_count() * right.bit_count())
        # A cell can belong to several pairs. Exclude the whole Cartesian product.
        for side, other in ((left, right), (right, left)):
            while side:
                bit = side & -side
                side ^= bit
                neighbors[bit.bit_length() - 1] &= ~other
                meter.visit('project_option_link', 6 + 3 * words)
    if stats is not None:
        stats['largest_link_product'] = largest_product
    return options, neighbors


def maximum_sharing(neighbors, meter):
    """Maximum clique in the compatibility graph, bounded by greedy color classes."""
    n = len(neighbors)
    words = (n + 63) // 64
    best, size = 0, 0

    def search(candidates, chosen, count):
        nonlocal best, size
        meter.visit('enter_sharing_clique', 4 + words)
        if count > size:
            best, size = chosen, count
        if count + candidates.bit_count() <= size:
            return
        with workspace(meter):
            order = []
            remaining = candidates
            color = 0
            while remaining:
                color += 1
                available = remaining
                while available:
                    bit = available & -available
                    neighbors_of_v = neighbors[bit.bit_length() - 1]
                    available &= ~(bit | neighbors_of_v)
                    remaining ^= bit
                    meter.reserve(4 + words)
                    meter.visit('color_compatible_options', 8 + 5 * words)
                    order.append((bit, color))
            for bit, bound in reversed(order):
                meter.visit('bound_sharing_clique', 4 + words)
                if count + bound <= size:
                    break
                meter.visit('extend_sharing_clique', 8 + 4 * words)
                search(candidates & neighbors[bit.bit_length() - 1], chosen | bit, count + 1)
                candidates ^= bit

    meter.reserve((6 + 3 * words) * (n + 1))
    search((1 << n) - 1, 0, 0)
    return best


def classify(source, proof, meter, *, stats=None):
    if type(proof) is not dict or set(proof) != {'format','matrix'} or proof['format'] != FORMAT:
        raise ValueError('Invalid pair-option certificate')
    matrix = proof['matrix']
    lower, links = slots.relations(source, matrix, meter)
    links, moves = prior.repair(lower, links, meter)
    h, w = len(matrix), len(matrix[0])
    result = None
    with workspace(meter):
        start = meter.work
        graph = option_graph(lower, links, meter, stats)
        if graph is not None:
            options, neighbors = graph
            bound = meter.work
            chosen = maximum_sharing(neighbors, meter)
            gain = chosen.bit_count()
            if stats is not None:
                stats.update(options=len(options), maximum=gain, required=h-w, moves=moves,
                             graph_work=bound-start, search_work=meter.work-bound)
            if gain < h - w:
                return 'unsat', None
            meter.visit('extract_sharing_options', (3 + (len(options)+63)//64) * len(options))
            groups = [option for i,option in enumerate(options) if chosen & (1 << i)]
            result = slots.linked.lift_groups(h, w, groups, links, meter)
        else:
            result = prior.sharing_optimum(lower, links, meter, None)
    if result is None:
        # A failed singleton extension leaves this proof undecided. The general
        # packing checker can try other groups or condition on an endpoint.
        result = slots.linked.linked_packing(lower, links, meter)
    verdict, placement = result
    if placement is not None:
        for r, cycle in reversed(moves):
            meter.visit('restore_placement_coordinates', 3 + len(cycle))
            if placement[r] in cycle:
                placement[r] = cycle[cycle.index(placement[r]) - 1]
    return verdict, placement


def evidence_words(proof):
    if isinstance(proof, dict) and proof.get('format') == FORMAT:
        return 6 + sum(3 + len(row) for row in proof['matrix'])
    return prior.evidence_words(proof)


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof, dict) and proof.get('format') == FORMAT:
        with workspace(meter):
            return classify(source, proof, meter)[0]
    return prior.check(source, proof, meter, depth)


def ballot_matrix(source, literals, h, w, meter):
    """Use weak fallback choices only if the two samples leave a row ambiguous."""
    ballots = slots.ballots
    cells = h * w
    meter.reserve(12 * cells)
    meter.visit('index_option_literals', 3 * cells)
    address = {-v:i for i,v in enumerate(literals)}
    with workspace(meter):
        grouped = ballots.grouped_proposal(source, literals, address, h, w, meter)
    if grouped is not None:
        return grouped
    step = max(2, len(source) // (2*cells))
    with workspace(meter):
        defer = 2*h if ballots.concentrated_prefix(source, address, h, w, meter) else 0
        edges = ballots.sample_edges(source, address, 0, step, meter, defer=defer)
        labels = slots.forest_labels(edges, h, w, meter)
    if labels is None:
        return None
    agreement, votes = [0]*cells, {}
    for a,b in ballots.sample_edges(source, address, step//2, step, meter):
        if a is None or b is None:
            return None
        j,k = labels[a], labels[b]
        meter.visit('compare_option_labels', 5)
        if j == k:
            if j >= 0:
                agreement[a] += 1
                agreement[b] += 1
        else:
            for i, col in ((a,k),(b,j)):
                if col >= 0:
                    meter.visit('record_option_vote', 6)
                    if i not in votes:
                        votes[i] = {}
                        meter.reserve(6)
                    if col not in votes[i]:
                        meter.reserve(4)
                    votes[i][col] = votes[i].get(col, 0) + 1
    with workspace(meter):
        proof = ballots.complete_rows(literals, labels, agreement, votes, w, meter)
    if proof is not None:
        return proof
    meter.reserve(8*w)
    for start in range(0,cells,w):
        row = range(start,start+w)
        meter.visit('locate_ambiguous_cells', 5*w)
        free = set(range(w)) - {labels[i] for i in row if labels[i]>=0 and i not in votes}
        disputed = [i for i in row if labels[i]<0 or i in votes]
        for i in disputed:
            if i not in votes:
                votes[i] = {}
                meter.reserve(6)
            for col in free:
                meter.visit('complete_partial_ballot', 3)
                if col not in votes[i]:
                    meter.reserve(4)
                    votes[i][col] = 0
    return ballots.complete_rows(literals, labels, agreement, votes, w, meter)


def propose(source, meter):
    size = len(source)
    for h in range(7, (1 << ((size.bit_length()+4)//3)) + 1):
        meter.visit('screen_option_dimensions', 9)
        w, extra = divmod(size-h, h*(h-1)//2)
        if 21 <= w < h and w >= 3*(h-w+1) and 0 < extra <= 3*h:
            with workspace(meter):
                literals = slots.ballots.demand_literals(source, h, w, meter)
                if literals is None:
                    continue
                proof = ballot_matrix(source, literals, h, w, meter)
            if proof is not None:
                return proof
            with workspace(meter):
                proof = slots.linked.anchor_coordinates(source, w, meter)
            if proof is not None:
                return proof
    hint = slots.sampled.suitable(source, meter)
    return slots.sampled.recover(source, meter, *hint) if hint else None


def decide(source, meter, depth=matching.DEPTH, *, trace=None):
    if len(source) >= 100_000:
        with workspace(meter):
            proof = propose(source, meter)
        if proof is not None:
            matrix = proof['matrix']
            h,w = len(matrix), len(matrix[0])
            extra = len(source)-h-w*(h*(h-1)//2)
            meter.visit('screen_bound_option_shape', 8)
            eligible = 21 <= w < h and w >= 3*(h-w+1) and 0 < extra <= 3*h
            proof['format'] = FORMAT if eligible else slots.FORMAT
            mode = 'pair-options' if eligible else 'exclusion-slots'
            words = evidence_words(proof)
            meter.reserve(words)
            meter.visit('retain_option_matrix', words)
            if trace is not None:
                trace.update(mode=mode, discovery_work=meter.work)
                if meter.counts['complete_partial_ballot']:
                    trace['weak_ballot_work'] = meter.counts['complete_partial_ballot']
            try:
                verdict = check(source, proof, meter, depth)
            except ValueError:
                meter.release(words)
                if trace is not None:
                    trace.clear()
            else:
                return mode, matching.cells.Answer(verdict, proof)
    return slots.ballots.decide(source, meter, depth, trace=trace)
