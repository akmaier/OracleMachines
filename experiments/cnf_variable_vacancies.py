"""Recover a variable number of signed replacements per demand of a known rectangle."""
from bisect import bisect_right
from itertools import islice

from . import cnf_vacancy_matching as four

prior, packed, workspace = four.prior, four.packed, four.workspace


def _partition(bank, source, reverse, meter):
    offsets = []
    order = reversed(source) if reverse else iter(source)
    for position, clause in enumerate(order):
        meter.visit('partition_source_arity', 2)
        if type(clause) not in (list, tuple):
            return None
        if len(clause) != 2:
            meter.reserve(2)
            offsets.append(position)
    if not offsets:
        return None
    # Fresh names can precede both retained markers in signed order. Probe
    # adjacent pairs of up to four sorted demands before the general lookup.
    for offset in offsets[:4]:
        demand = source[-1-offset if reverse else offset]
        width = len(demand)
        if not 3 <= width <= 64:
            return None
        with workspace(meter):
            meter.reserve(3 * width + 8)
            meter.visit('order_lookup_demand', (3 + width.bit_length()) * width)
            if any(type(v) is not int or not v for v in demand):
                return None
            ordered = sorted(demand)
            for left, right in zip(ordered, ordered[1:]):
                meter.visit('probe_neighboring_markers', 4)
                candidates = bank.rows.get((width, left, right))
                if candidates:
                    return offsets, candidates
    first = source[-1-offsets[0] if reverse else offsets[0]]
    with workspace(meter):
        candidates = prior.candidates(bank, first, meter)
    return offsets, candidates


def _align(template, demands, meter):
    height, width = len(template), len(template[0])
    if not 3 <= width <= 64 or len(demands) != height:
        return None
    row_bits = max(1, (height - 1).bit_length())
    row_mask = (1 << row_bits) - 1
    full = (1 << width) - 1
    words = (width + 2 * row_bits + 63) // 64
    meter.reserve((6 + words) * height * width + 10 * height + 4 * width)
    meter.visit('index_tagged_template', (3 + words) * height * width + 5 * height + 2 * width)
    bits = [1 << col for col in range(width)]
    address = {}
    for owner, row in enumerate(template):
        tag = (owner | ((row_mask ^ owner) << row_bits)) << width
        for bit, literal in zip(bits, row):
            address[-literal] = tag | bit

    pending = {}
    vacancies = [None] * height
    # In a row the XOR of all pending signed endpoints identifies the last
    # endpoint in constant time, including when some of the names are negative.
    last = [0] * height
    for demand in demands:
        if len(demand) != width:
            return None
        occupied = 0
        new = []
        meter.visit('accumulate_tagged_cells', (4 + words) * width)
        for literal in demand:
            if type(literal) is not int:
                return None
            endpoint = -literal
            cell = address.get(endpoint)
            if cell is not None:
                occupied |= cell
            else:
                meter.visit('validate_new_endpoint', 10)
                if (not endpoint or endpoint.bit_length() > 63 or literal in address
                        or endpoint in pending or literal in pending):
                    return None
                # Insert immediately so either polarity of a duplicate is rejected.
                meter.reserve(16)
                pending[endpoint] = None
                new.append(endpoint)
        tag = occupied >> width
        owner = tag & row_mask
        free = full & ~occupied
        meter.visit('validate_donor_and_vacancies', 24 + 5 * words + 3 * len(new))
        if (tag.bit_count() != row_bits or owner >= height or vacancies[owner] is not None
                or free.bit_count() != len(new)):
            return None
        vacancies[owner] = free
        for endpoint in new:
            pending[endpoint] = owner
            last[owner] ^= endpoint
    return address, pending, vacancies, last


def _fill(source, align, matrix, meter, stats, revisit, last_pair):
    address, pending, vacancies, last = align
    width = len(matrix[0])
    totals = dict(surviving=0, propagated=0, intersection=0, bijection=0, unsupported=0)
    # Indexing retains the donor row tag above the column mask. New endpoints
    # receive just the column bit, so the two kinds of witnesses stay distinguishable.
    def place(endpoint, bit, reason):
        owner = pending.pop(endpoint)
        meter.visit('place_supported_cell', 13)
        matrix[owner][bit.bit_length() - 1] = -endpoint
        address[endpoint] = bit
        vacancies[owner] ^= bit
        last[owner] ^= endpoint
        totals[reason] += 1
        rest = vacancies[owner]
        if rest.bit_count() == 1:
            forced = last[owner]
            meter.visit('force_last_endpoint', 11)
            matrix[owner][rest.bit_length() - 1] = -forced
            address[forced] = rest
            del pending[forced]
            vacancies[owner] = last[owner] = 0
            totals['bijection'] += 1

    for owner, free in enumerate(vacancies):
        meter.visit('check_initial_singleton', 2)
        if free.bit_count() == 1:
            place(last[owner], free, 'bijection')
    deferred = []
    initial = len(pending)
    revisited_gain = 0

    def observe(a, b, keep):
        left, right = pending.get(a), pending.get(b)
        if left is None and right is None:
            return
        meter.visit('locate_column_witness', 7)
        if left is not None and right is not None:
            bit = vacancies[left] & vacancies[right]
            if left == right or not bit:
                return
            if bit.bit_count() == 1:
                place(a, bit, 'intersection')
                place(b, bit, 'intersection')
            elif keep:
                meter.reserve(4)
                meter.visit('defer_ambiguous_observation', 3)
                deferred.append((a, b))
        else:
            endpoint, other, owner = (a, b, left) if left is not None else (b, a, right)
            witness = address.get(other, 0)
            bit = vacancies[owner] & witness
            if bit:
                place(endpoint, bit, 'surviving' if witness >> width else 'propagated')

    step = max(1, len(source) // (4 * len(matrix) * width))
    positions = iter(range(step // 2, len(source), step))

    cutoff = 2 if last_pair else 0

    def sample(indices, keep):
        for pos in indices:
            if len(pending) <= cutoff:
                break
            clause = source[pos]
            meter.visit('sample_incident_exclusions', 6)
            if len(clause) != 2:
                continue
            a, b = clause
            if type(a) is not int or type(b) is not int:
                return False
            observe(a, b, keep)
        return True

    if revisit:
        if not sample(islice(positions, 4 * initial), True):
            return False
        before = len(pending)
        for x, y in deferred:
            meter.visit('revisit_deferred_observation', 4)
            observe(x, y, False)
        revisited_gain = before - len(pending)
    if not sample(positions, False):
        return False
    if stats is not None:
        stats.update(deferred_edges=len(deferred), revisit_gain=revisited_gain)
    # Deterministic completion is only a hypothesis. The raw verifier can
    # decline it or return a row repair; replay measures the hidden identities.
    if stats is not None:
        stats['unwitnessed_at_cutoff'] = len(pending)
    meter.reserve(len(pending))
    meter.visit('list_unwitnessed_endpoints', len(pending))
    for endpoint in list(pending):
        owner = pending.get(endpoint)
        if owner is not None:
            bits = vacancies[owner]
            place(endpoint, bits & -bits, 'unsupported')
    if stats is not None:
        stats['assigned_by'] = totals
    return True


def _relations(source, reverse, offsets, matrix, meter):
    """Bind every validated binary run into row-local, unordered exclusions."""
    height, width = len(matrix), len(matrix[0])
    if height <= width:
        raise ValueError('Not a sharing rectangle')
    pairs = height * (height - 1) // 2
    chunks = (pairs + 7) // 8
    meter.reserve((4 + (height + 63) // 64) * height * width + 6 * width)
    with workspace(meter):
        meter.reserve(width * (chunks + 8) + 15 * height * width + 12 * height + 80)
        meter.visit('layout_triangular_bytes', 4 * (height + 1) + width * (chunks + 2))
        starts = [row * (row - 1) // 2 for row in range(height + 1)]
        meter.reserve(chunks + 4)
        meter.visit('make_triangular_template', chunks + 4)
        blank = bytearray(b'\x01') * pairs
        blank.extend(bytes(8 * chunks - pairs))
        columns = [memoryview(blank.copy()) for _ in range(width)]
        # All columns use the same prefix for each row. Compute its slice
        # once per row, then retain a view for each signed cell.
        address = {}
        meter.visit('prepare_row_slices', 4 * height)
        meter.visit('address_validated_cells', 5 * height * width)
        for row, demand in enumerate(matrix):
            prefix = slice(starts[row], starts[row+1])
            for col, literal in enumerate(demand):
                address[-literal] = col, row, columns[col][prefix]
        links = set()
        try:
            for x, y in prior.runs.binaries(source, reverse, offsets, meter):
                # Record revisit, two type gates, two signed lookups, column and
                # row comparisons, row-local byte addressing and the byte write.
                meter.visit('bind_triangular_exclusion', 9)
                if type(x) is not int or type(y) is not int:
                    raise ValueError('Invalid binary literal')
                a, b = address.get(x), address.get(y)
                if a is None or b is None:
                    if x and x == -y:
                        continue
                    raise ValueError('Exclusion outside the signed matrix')
                j, r, row_a = a
                k, t, row_b = b
                if j == k:
                    if r > t:
                        row_a[t] = 0
                    else:
                        # The diagonal is outside this strict row prefix.
                        row_b[r] = 0
                elif r != t:
                    meter.visit('collect_slot_link', 7)
                    pair = ((j, r), (k, t)) if j < k else ((k, t), (j, r))
                    if pair not in links:
                        meter.reserve(8)
                        links.add(pair)
        except IndexError as error:
            raise ValueError('Repeated matrix literal') from error
        # Decode sparse permissions in bounded blocks. Incoming orientations
        # share a byte, so a duplicate or reversed exclusion is idempotent.
        lower = [[0] * height for _ in range(width)]
        meter.visit('initialize_permission_masks', width * (height + 2))
        for col, data in enumerate(columns):
            words = data.cast('Q')
            for start in range(0, chunks, 32):
                block = words[start:start+32]
                # any() reads and tests at most 32 native words. Its zero test
                # is endian-independent; decode each positive block as little endian.
                meter.visit('test_permission_block', 5 + 2 * len(block))
                if not any(block):
                    continue
                meter.visit('read_permission_words', 4 + 3 * len(block))
                raw = data[8*start:8*(start+len(block))]
                for index, (present,) in enumerate(prior.runs.WORD.iter_unpack(raw), start):
                    while present:
                        meter.visit('decode_triangular_permission',
                                    12 + height.bit_length() + (height + 63) // 64)
                        bit = present & -present
                        offset = 8 * index + (bit.bit_length() - 1) // 8
                        row = bisect_right(starts, offset) - 1
                        lower[col][row] |= 1 << (offset - starts[row])
                        present ^= bit
        meter.visit('order_slot_links', (2 + len(links).bit_length()) * len(links))
        ordered = sorted(links)
    meter.reserve(8 * len(ordered))
    return lower, ordered


def _classify(source, reverse, offsets, matrix, meter, details):
    lower, links = _relations(source, reverse, offsets, matrix, meter)
    options = prior.runs.rule
    links, moves = options.prior.repair(lower, links, meter)
    details['moves'] = moves
    height, width = len(matrix), len(matrix[0])
    graph = options.option_graph(lower, links, meter)
    if graph is None:
        raise ValueError('Outside the pair-option family')
    pairs, neighbors = graph
    selected = options.maximum_sharing(neighbors, meter)
    if selected.bit_count() < height - width:
        return 'unsat', None
    meter.visit('extract_sharing_options', (3 + (len(pairs) + 63) // 64) * len(pairs))
    groups = [pair for i, pair in enumerate(pairs) if selected & (1 << i)]
    result = options.slots.linked.lift_groups(height, width, groups, links, meter)
    if result is None:
        raise ValueError('Singleton extension failed')
    verdict, placement = result
    if placement is not None:
        for owner, cycle in reversed(moves):
            meter.visit('restore_placement_coordinates', 3 + len(cycle))
            if placement[owner] in cycle:
                placement[owner] = cycle[cycle.index(placement[owner]) - 1]
    return verdict, placement


def probe(bank, source, limits, *, stats=None, revisit=True, last_pair=True):
    meter = packed.Meter(history=bank.words, limits=limits)
    try:
        hit = _probe(bank, source, meter, stats, revisit, last_pair)
    finally:
        if stats is not None:
            stats.update(work=meter.work, peak=meter.peak)
    return hit, meter


def _probe(bank, source, meter, stats, revisit, last_pair):
    if type(source) not in (list, tuple) or not source or not bank.proofs:
        return None
    reverse = type(source[-1]) in (list, tuple) and len(source[-1]) > 2
    partition = _partition(bank, source, reverse, meter)
    if partition is None:
        return None
    offsets, candidates = partition
    meter.reserve(2 * len(candidates) + 2 * len(offsets))
    meter.visit('retrieve_demand_references', 3 * len(offsets))
    demands = [source[-1-pos if reverse else pos] for pos in offsets]
    for index in candidates:
        template = bank.proofs[index]['matrix']
        height, width = len(template), len(template[0])
        if height != len(demands):
            continue
        with workspace(meter):
            meter.reserve(12 + height * (width + 8))
            with workspace(meter):
                aligned = _align(template, demands, meter)
                if aligned is None:
                    continue
                meter.visit('copy_template_rows', height * (width + 2))
                matrix = [row.copy() for row in template]
                masks = aligned[2].copy()
                if not _fill(source, aligned, matrix, meter, stats, revisit, last_pair):
                    return None
                del aligned
            if stats is not None:
                stats['proposal_work'] = meter.work
            details = {}
            try:
                with workspace(meter):
                    verdict, placement = _classify(source, reverse, offsets, matrix, meter, details)
            except ValueError:
                continue
            if placement is not None:
                meter.reserve(height)
            applied = []
            for owner, cycle in details.get('moves', ()):
                meter.visit('check_repair_mask', 4 + 3 * len(cycle))
                if all(masks[owner] & (1 << col) for col in cycle):
                    meter.reserve(4 + 2 * len(cycle))
                    meter.visit('apply_checked_cycle', 5 + 9 * len(cycle))
                    cells = matrix[owner]
                    values = [cells[col] for col in cycle]
                    for i, col in enumerate(cycle):
                        cells[col] = values[i-1]
                    if placement is not None and placement[owner] in cycle:
                        placement[owner] = cycle[(cycle.index(placement[owner]) + 1) % len(cycle)]
                    applied.append((owner, cycle))
            edits = []
            for owner, free in enumerate(masks):
                meter.visit('encode_replacements', 2 + 8 * free.bit_count())
                meter.reserve(2 * free.bit_count())
                while free:
                    bit = free & -free
                    col = bit.bit_length() - 1
                    edits.extend((owner * width + col, matrix[owner][col]))
                    free ^= bit
            if stats is not None:
                stats['applied_repairs'] = applied
            proof = dict(format=prior.rule.FORMAT, matrix=matrix)
            return prior.Hit(index, proof, verdict, placement, dict(template=index, direction=1, edits=edits))
    return None
