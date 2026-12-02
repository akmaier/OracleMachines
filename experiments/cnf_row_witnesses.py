"""Orient two anonymous rows from checked binary-exclusion presence in a donor."""
from array import array

from . import cnf_anonymous_rows as parent

quarter, packed, workspace = parent.quarter, parent.packed, parent.workspace
options = parent.prior.runs.rule


def edge(r, j, s, k):
    return (r, j, s, k) if r < s else (s, k, r, j)


class WitnessBank:
    """Keep only exceptions to the complete within-column exclusion pattern."""
    def __init__(self, bank):
        self.base = bank
        self.tables = {}
        self.table_words = 4

    @property
    def words(self):
        return self.base.words + self.table_words

    def acquire(self, index, source, limits):
        if index in self.tables:
            raise ValueError('Template already indexed')
        matrix = self.base.proofs[index]['matrix']
        meter = packed.Meter(history=self.words, limits=limits)
        width = len(matrix[0])
        cells = len(matrix)*width
        if cells > 1 << 32:
            raise ValueError('Packed coordinates need more than one word')
        exceptions = []
        with workspace(meter):
            # Also validate the raw demands against the supplied donor matrix.
            lower, links = options.slots.relations(source, matrix, meter)
            for col, ranks in enumerate(lower):
                meter.visit('scan_donor_permissions', 3 * len(ranks))
                for high, mask in enumerate(ranks):
                    while mask:
                        meter.visit('retain_missing_exclusion', 13 + 2*((len(ranks)+63)//64))
                        bit = mask & -mask
                        mask ^= bit
                        meter.reserve(2)
                        low = bit.bit_length()-1
                        exceptions.append((low*width+col)*cells + high*width+col)
            meter.reserve(2 * len(links) + 8)
            meter.visit('retain_extra_exclusion', 8 * len(links) + 4)
            for (j, r), (k, s) in links:
                a, c, b, d = edge(r, j, s, k)
                exceptions.append((a*width+c)*cells + b*width+d)
            meter.visit('pack_donor_exceptions', 3*len(exceptions)+4)
            meter.reserve(len(exceptions)+8)
            table = array('Q', exceptions)
        added = len(table) + 8
        meter.reserve(added)
        self.tables[index] = table
        self.table_words += added
        return meter


def witnesses(exceptions, template, owners, cap, meter):
    """The other member of each distinguishing orbit is a default edge."""
    first, second = owners
    swap = {first: second, second: first}
    width = len(template[0])
    cells = len(template)*width
    meter.visit('unpack_training_exceptions', 10*len(exceptions)+4)
    meter.reserve(10*len(exceptions)+8)
    distinct = set()
    for entry in exceptions:
        left, right = divmod(entry, cells)
        r, j = divmod(left, width)
        s, k = divmod(right, width)
        distinct.add((r, j, s, k))
    ranked = []
    for exceptional in distinct:
        r, j, s, k = exceptional
        meter.visit('find_training_witness', 12)
        if r not in swap and s not in swap:
            continue
        mate = edge(swap.get(r,r), j, swap.get(s,s), k)
        if mate in distinct:
            continue
        present, absent = (mate, exceptional) if j == k else (exceptional, mate)
        a, c, b, d = present
        x, y = -template[a][c], -template[b][d]
        meter.reserve(12)
        meter.visit('rank_training_witness', 12)
        ranked.append((min(x,y), max(x,y), present, absent))
    meter.visit('sort_training_witnesses', (4 + 4*len(ranked).bit_length())*len(ranked) + cap)
    meter.reserve(2*min(cap,len(ranked)) + 4)
    ranked.sort()
    return ranked[:cap]


def score(exceptions, template, owners, lower, links, moves, cap, meter):
    samples = witnesses(exceptions, template, owners, cap, meter)
    meter.reserve(8*len(links) + 8)
    meter.visit('index_verified_links', 5*len(links) + 3)
    linked = set(links)
    # The patch keeps surviving donor names in place. The verifier may have
    # shifted some of their column coordinates internally, even across cycles.
    locations = {}
    for owner, cycle in moves:
        if owner not in owners:
            meter.reserve(2*len(template[owner]) + 6*len(cycle) + 5)
            meter.visit('track_surviving_coordinates', 6*len(template[owner]) + 5*len(cycle))
            prior = locations.get(owner, range(len(template[owner])))
            shift = dict(zip(cycle, cycle[1:] + cycle[:1]))
            locations[owner] = [shift.get(j,j) for j in prior]

    def present(cell_pair):
        r, j, s, k = cell_pair
        meter.visit('read_verified_witness', 15 + (len(template)+63)//64)
        if r in locations:
            j = locations[r][j]
        if s in locations:
            k = locations[s][k]
        if j == k:
            return not (lower[j][s] & (1 << r))
        pair = ((j,r),(k,s)) if j < k else ((k,s),(j,r))
        return pair in linked

    votes = []
    meter.reserve(2*len(samples) + 4)
    for _, _, left, right in samples:
        meter.visit('compare_row_orders', 5)
        votes.append(int(present(left)) - int(present(right)))
    return votes


def assess(matrix, lower, links, meter):
    graph = options.option_graph(lower, links, meter)
    if graph is None:
        raise ValueError('Outside the pair-option family')
    pairs, neighbors = graph
    chosen = options.maximum_sharing(neighbors, meter)
    h, w = len(matrix), len(matrix[0])
    if chosen.bit_count() < h-w:
        return 'unsat', None
    meter.visit('extract_sharing_options', (3 + (len(pairs)+63)//64)*len(pairs))
    groups = [pair for i, pair in enumerate(pairs) if chosen & (1 << i)]
    result = options.slots.linked.lift_groups(h, w, groups, links, meter)
    if result is None:
        raise ValueError('Singleton extension failed')
    return result


def probe(bank, source, limits, *, cap=8, stats=None):
    if cap not in (1, 2, 4, 8):
        raise ValueError('Expected a witness cap of 1, 2, 4 or 8')
    meter = packed.Meter(history=bank.words, limits=limits)
    try:
        hit = _probe(bank, source, cap, meter, stats)
    finally:
        if stats is not None:
            stats.update(work=meter.work, peak=meter.peak)
    return hit, meter


def _probe(bank, source, cap, meter, stats):
    if type(source) not in (list, tuple) or not source or not bank.tables:
        return None
    reverse = type(source[-1]) in (list, tuple) and len(source[-1]) > 2
    partition = quarter._partition(bank.base, source, reverse, meter)
    if partition is None:
        return None
    offsets, candidates = partition
    meter.reserve(2*len(candidates) + 2*len(offsets))
    meter.visit('retrieve_demand_references', 3*len(offsets))
    demands = [source[-1-pos if reverse else pos] for pos in offsets]
    for index in candidates:
        meter.visit('lookup_witness_table', 3)
        if index not in bank.tables:
            continue
        template = bank.base.proofs[index]['matrix']
        h, w = len(template), len(template[0])
        if h != len(demands):
            continue
        with workspace(meter):
            meter.reserve(12 + h*(w+8))
            with workspace(meter):
                match = parent._align(template, demands, meter)
                if match is None or len(match[1]) != 2:
                    continue
                aligned, owners = match
                meter.visit('copy_template_rows', h*(w+2))
                matrix = [row.copy() for row in template]
                if not quarter._fill(source, aligned, matrix, meter, stats, False, True):
                    continue
                del match, aligned
            try:
                with workspace(meter):
                    lower, links = quarter._relations(source, reverse, offsets, matrix, meter)
                    links, moves = options.prior.repair(lower, links, meter)
                    verdict, placement = assess(matrix, lower, links, meter)
                    votes = score(bank.tables[index], template, owners, lower, links, moves, cap, meter)
                    meter.visit('select_row_order', len(votes) + 3)
                    exchange = sum(votes) < 0
            except ValueError:
                continue
            meter.reserve(12 + len(votes) + h + sum(4+len(c) for _,c in moves) + 4*w)
            # Placement is currently in repaired coordinates. Keep repairs to
            # anonymous rows in the patch; undo any others in the placement.
            for owner, cycle in moves:
                if owner in owners:
                    meter.visit('rotate_patch_cells', 8 + 8*len(cycle))
                    cells = matrix[owner]
                    values = [cells[j] for j in cycle]
                    for i, col in enumerate(cycle):
                        cells[col] = values[i-1]
            if placement is not None:
                for owner, cycle in reversed(moves):
                    meter.visit('restore_retained_coordinates', 5 + 2*len(cycle))
                    if owner not in owners and placement[owner] in cycle:
                        placement[owner] = cycle[cycle.index(placement[owner])-1]
            r, s = owners
            if exchange:
                matrix[r], matrix[s] = matrix[s], matrix[r]
                if placement is not None:
                    placement[r], placement[s] = placement[s], placement[r]
            edits = []
            for owner in owners:
                meter.visit('encode_full_row', 5*w + 4)
                for col, literal in enumerate(matrix[owner]):
                    edits.extend((owner*w+col, literal))
            if stats is not None:
                stats.update(votes=votes, exchanged=exchange, moves=moves, owners=owners)
            proof = dict(format=options.FORMAT, matrix=matrix)
            return parent.prior.Hit(index, proof, verdict, placement, dict(template=index, direction=1, edits=edits))
    return None
