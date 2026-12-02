"""Bind dense signed exclusions to symmetric byte slots shared across columns."""
from struct import Struct

from experiments import cnf_column_ballots as ballots
from experiments import cnf_partial_palettes as partial

cover = ballots.prior
sampled, linked = cover.parent, cover.linked
packed, matching, workspace = ballots.packed, ballots.matching, ballots.workspace
FORMAT = 'cnf-exclusion-slots-v1'
WORD = Struct('<Q')


def relations(source, matrix, meter):
    """Return all permitted row pairs per column and all relevant cross-column exclusions."""
    if type(source) not in (tuple, list) or type(matrix) is not list or not matrix or type(matrix[0]) is not list:
        raise ValueError('Missing signed matrix')
    h, w = len(matrix), len(matrix[0])
    if w < 3 or h <= w:
        raise ValueError('Invalid matrix dimensions')
    pairs = h * (h - 1) // 2
    # The extra byte records whether an exclusion repeated a single literal.
    chunks = (pairs + 8) // 8
    meter.reserve((4 + (h + 63)//64) * h * w + 6*w)
    with workspace(meter):
        meter.reserve(2*h*h + 5*pairs + (w+1)*chunks + 12*h*w + 12*h + 8*w)
        meter.visit('build_pair_addresses', 5*pairs + h*h)
        slots = [[pairs] * h for _ in range(h)]
        ends = []
        for r in range(h):
            for s in range(r):
                slots[r][s] = slots[s][r] = len(ends)
                ends.append((r, s))
        template = bytearray(b'\x01') * (pairs + 1)
        template.extend(bytes(8*chunks-len(template)))
        meter.visit('initialize_slot_columns', (w+1)*chunks)
        columns = [template.copy() for _ in range(w)]
        meter.visit('address_signed_matrix', 7*h*w)
        address, demands, seen = {}, set(), set()
        for r, row in enumerate(matrix):
            if type(row) is not list or len(row) != w:
                raise ValueError('Invalid signed demand')
            for j, v in enumerate(row):
                if type(v) is not int or not v or v in address or -v in address:
                    raise ValueError('Invalid or repeated matrix variable')
                address[-v] = columns[j], slots[r], r, j
            demands.add(frozenset(row))
        links = set()
        for raw in source:
            if type(raw) not in (list, tuple):
                raise ValueError('Invalid source clause')
            if len(raw) != 2:
                with workspace(meter):
                    meter.reserve(5*len(raw) + 4)
                    meter.visit('bind_slot_demand', 6*len(raw) + 2)
                    if any(type(x) is not int or not x for x in raw):
                        raise ValueError('Invalid source literal')
                    row = frozenset(raw)
                    if any(-x in row for x in row):
                        continue
                    if row not in demands:
                        raise ValueError('Clause outside the proposed matrix')
                    seen.add(row)
                continue
            # Charge two for clause dispatch, two type gates, two record lookups,
            # column comparison, two row-address accesses, and the byte store.
            meter.visit('bind_slot_exclusion', 10)
            x, y = raw
            if type(x) is not int or type(y) is not int:
                raise ValueError('Invalid exclusion literal')
            a, b = address.get(x), address.get(y)
            if a is None or b is None:
                if x and x == -y:
                    continue
                raise ValueError('Exclusion outside the signed matrix')
            col = a[0]
            if col is b[0]:
                col[a[1][b[2]]] = 0
            elif a[2] != b[2]:
                meter.visit('collect_slot_link', 7)
                r, j = a[2], a[3]
                s, k = b[2], b[3]
                pair = ((j, r), (k, s)) if j < k else ((k, s), (j, r))
                if pair not in links:
                    meter.reserve(8)
                    links.add(pair)
        if demands != seen:
            raise ValueError('Missing signed source demand')
        lower = [[0] * h for _ in range(w)]
        bits = [1 << r for r in range(h)]
        meter.visit('initialize_slot_masks', (1+(h+63)//64)*h*w)
        for j, col in enumerate(columns):
            if not col[pairs]:
                raise ValueError('Exclusion repeats a matrix cell')
            col[pairs] = 0
            meter.visit('scan_permission_words', 3*chunks)
            for block, (word,) in enumerate(WORD.iter_unpack(col)):
                while word:
                    bit = word & -word
                    index = 8*block + (bit.bit_length()-1)//8
                    r, s = ends[index]
                    lower[j][r] |= bits[s]
                    meter.visit('decode_permitted_pair', 8+(h+63)//64)
                    word ^= bit
        meter.visit('order_slot_links', (2+len(links).bit_length())*len(links))
        ordered = sorted(links)
    meter.reserve(8*len(ordered))
    return lower, ordered


def classify(source, proof, meter, *, partial_groups=True, stats=None):
    if type(proof) is not dict or set(proof) != {'format', 'matrix'} or proof['format'] != FORMAT:
        raise ValueError('Invalid slot certificate')
    matrix = proof['matrix']
    lower, links = relations(source, matrix, meter)
    h, w = len(matrix), len(matrix[0])
    if links:
        blocks = linked.prior.components(lower, meter)
        with workspace(meter):
            bound = cover.deficits.private_choices(lower, links, blocks, meter)
            if bound is not None:
                domains, groups, graph, bad = bound
                with workspace(meter):
                    optimum = partial.optimum(domains, bad, meter) if partial_groups else None
                if optimum is None:
                    result = cover.component_costs(domains, graph, bad, meter, None, 3, True, True)
                else:
                    cost, digits = optimum
                    result = [cost], digits
                if result is not None:
                    costs, digits = result
                    meter.visit('sum_slot_deficits', 2*len(costs))
                    minimum = sum(costs)
                    if stats is not None:
                        stats.update(minimum=minimum, slack=w+len(groups)-h)
                    if minimum > w + len(groups) - h:
                        return 'unsat', None
                    chosen = [(cols[digits[i]], rows) for i, (cols, rows) in enumerate(groups) if digits[i] < len(cols)]
                    placed = linked.lift_groups(h, w, chosen, links, meter)
                    if placed is not None:
                        return placed
        return linked.linked_packing(lower, links, meter)

    if h-w > 4:
        cols = (((a,b) for b,mask in enumerate(col) for a in sampled.dense.base.indices(mask)) for col in lower)
        meter.visit('screen_slot_permission_pairs', (3+(h+63)//64)*h*w)
        with workspace(meter):
            domains = sampled.dense.pairs.pair_domains(cols, h, meter)
            if domains is not None:
                chosen, shortage = sampled.dense.pairs.match_resources(domains, w, h-w, meter)
                if shortage is not None:
                    return 'unsat', None
                return 'sat', linked.completion(h, w, [(j,pair) for pair,j in chosen.items()], (), meter)
        with workspace(meter):
            groups = sampled.private_groups(lower, meter)
        if groups is not None:
            meter.reserve(5*len(groups) + sum(len(rows) for _,rows in groups))
            if w + sum(len(rows)-1 for _,rows in groups) < h:
                return 'unsat', None
            return 'sat', linked.completion(h, w, groups, (), meter)
    gain, groups = sampled.shared.packing(lower, meter)
    if w+gain < h:
        return 'unsat', None
    return 'sat', linked.completion(h, w, groups, (), meter)


def evidence_words(proof):
    if isinstance(proof, dict) and proof.get('format') == FORMAT:
        return 6 + sum(3 + len(row) for row in proof['matrix'])
    return ballots.evidence_words(proof)


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof, dict) and proof.get('format') == FORMAT:
        with workspace(meter):
            return classify(source, proof, meter)[0]
    return ballots.check(source, proof, meter, depth)


def forest_labels(edges, h, w, meter):
    """Choose the w largest row-disjoint components, including cores just below a majority."""
    cells = h*w
    words = (h+63)//64
    meter.reserve((8+words)*cells)
    meter.visit('initialize_slot_forest', 4*cells)
    parent = list(range(cells))
    size = [1]*cells
    rows = [1 << (i//w) for i in parent]

    def root(i):
        while parent[i] != i:
            meter.visit('follow_slot_parent', 3)
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for a,b in edges:
        if a is None or b is None:
            return None
        u,v = root(a), root(b)
        meter.visit('test_slot_union', 3+words)
        if u == v or rows[u] & rows[v]:
            continue
        if size[u] < size[v]:
            u,v = v,u
        meter.visit('join_slot_trees', 6+words)
        parent[v] = u
        size[u] += size[v]
        rows[u] |= rows[v]
    roots = [i for i in range(cells) if parent[i] == i and 3*size[i] >= h]
    meter.visit('rank_slot_roots', 2*cells + (3+len(roots).bit_length())*len(roots))
    if len(roots) < w:
        return None
    roots.sort(key=lambda i: -size[i])
    labels = {r:j for j,r in enumerate(roots[:w])}
    meter.visit('translate_slot_roots', 2*cells)
    return [labels.get(root(i), -1) for i in range(cells)]


def propose_from_demands(source, literals, h, w, meter):
    cells = h*w
    meter.reserve(9*cells)
    meter.visit('index_slot_literals', 3*cells)
    addr = {-v:i for i,v in enumerate(literals)}
    with workspace(meter):
        grouped = ballots.grouped_proposal(source, literals, addr, h, w, meter)
    if grouped is not None:
        return grouped
    step = max(2, len(source)//(2*cells))
    with workspace(meter):
        defer = 2*h if ballots.concentrated_prefix(source, addr, h, w, meter) else 0
        labels = forest_labels(ballots.sample_edges(source, addr, 0, step, meter, defer=defer), h, w, meter)
    if labels is None:
        return None
    agree, other = [0]*cells, {}
    for a,b in ballots.sample_edges(source, addr, step//2, step, meter):
        if a is None or b is None:
            return None
        j,k = labels[a], labels[b]
        meter.visit('compare_slot_labels', 5)
        if j == k:
            if j >= 0:
                agree[a] += 1
                agree[b] += 1
            continue
        for i,col in ((a,k), (b,j)):
            if col >= 0:
                meter.visit('record_slot_vote', 6)
                if i not in other:
                    meter.reserve(6)
                    other[i] = {}
                if col not in other[i]:
                    meter.reserve(4)
                other[i][col] = other[i].get(col, 0) + 1
    return ballots.complete_rows(literals, labels, agree, other, w, meter)


def propose(source, meter):
    size = len(source)
    stop = 1 << ((size.bit_length()+4)//3)
    for h in range(7, stop+1):
        meter.visit('screen_slot_dimensions', 9)
        w, extra = divmod(size-h, h*(h-1)//2)
        if 21 <= w < h and w >= 3*(h-w+1) and 0 < extra <= 3*h:
            with workspace(meter):
                literals = ballots.demand_literals(source, h, w, meter)
                if literals is None:
                    continue
                proof = propose_from_demands(source, literals, h, w, meter)
            if proof is not None:
                return proof
            # Keep the byte-slot verifier and partial-palette search available
            # when the sampled components leave an ambiguous row.
            with workspace(meter):
                proof = linked.anchor_coordinates(source, w, meter)
            if proof is not None:
                return proof
    hint = sampled.suitable(source, meter)
    return sampled.recover(source, meter, *hint) if hint else None


def decide(source, meter, depth=matching.DEPTH, *, trace=None):
    if len(source) >= 100_000:
        with workspace(meter):
            proof = propose(source, meter)
        if proof is not None:
            proof['format'] = FORMAT
            words = evidence_words(proof)
            meter.reserve(words)
            meter.visit('retain_slot_matrix', words)
            if trace is not None:
                trace.update(mode='exclusion-slots', discovery_work=meter.work)
            try:
                verdict = check(source, proof, meter, depth)
            except ValueError:
                meter.release(words)
                if trace is not None:
                    trace.clear()
            else:
                return 'exclusion-slots', matching.cells.Answer(verdict, proof)
    return ballots.decide(source, meter, depth, trace=trace)
