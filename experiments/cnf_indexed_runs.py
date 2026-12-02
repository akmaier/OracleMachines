"""Bind previously arity-checked binary runs with the shared symmetric row-pair slots."""
from itertools import islice

from . import cnf_pair_options as rule

slots, workspace, WORD = rule.slots, rule.workspace, rule.slots.WORD


def binaries(source, reverse, wide_offsets, meter):
    """Traverse the original records using only the nonbinary positions retained by the scan."""
    stream = reversed(source) if reverse else iter(source)
    start = 0
    for end in wide_offsets:
        meter.visit('advance_binary_run', 4)
        yield from islice(stream, end-start)
        next(stream)
        start = end+1
    yield from stream


def relations(source, reverse, wide_offsets, matrix, meter):
    """Internal binding step. The caller has validated each demand and its signed row."""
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
        address = {}
        for r, row in enumerate(matrix):
            if type(row) is not list or len(row) != w:
                raise ValueError('Invalid signed demand')
            for j, v in enumerate(row):
                if type(v) is not int or not v or v in address or -v in address:
                    raise ValueError('Invalid or repeated matrix variable')
                address[-v] = columns[j], slots[r], r, j
        links = set()
        for raw in binaries(source, reverse, wide_offsets, meter):
            # Revisit the source record once plus the eight binding operations.
            # The first scan already paid for clause dispatch and arity.
            meter.visit('bind_indexed_exclusion', 9)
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



def classify(source, reverse, wide_offsets, matrix, meter, stats=None):
    lower, links = relations(source, reverse, wide_offsets, matrix, meter)
    links, moves = rule.prior.repair(lower, links, meter)
    h, w = len(matrix), len(matrix[0])
    result = None
    with workspace(meter):
        start = meter.work
        graph = rule.option_graph(lower, links, meter, stats)
        if graph is not None:
            options, neighbors = graph
            bound = meter.work
            chosen = rule.maximum_sharing(neighbors, meter)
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
            result = rule.prior.sharing_optimum(lower, links, meter, None)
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
