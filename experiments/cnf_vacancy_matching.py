"""Contract sampled cell-to-column matches before checking a transported demand matrix."""
from . import cnf_paired_renaming as paired

prior, packed, workspace = paired.prior, paired.packed, paired.workspace


def _align(template, demands, meter):
    height, width = len(template), len(template[0])
    if not 4 < width <= 64 or len(demands) != height:
        return None
    tag_bits = max(1, (height-1).bit_length())
    row_mask = (1 << tag_bits) - 1
    words = (width + 2*tag_bits + 63)//64
    meter.reserve((6+words)*height*width + 4*width + 80*height)
    meter.visit('index_tagged_template', (3+words)*height*width + 5*height + 2*width)
    bits = [1 << col for col in range(width)]
    full = (1 << width) - 1
    address = {}
    for row, demand in enumerate(template):
        # Encode each row bit and its complement. OR-ing distinct row tags
        # sets both bits of at least one pair; the final popcount detects this.
        tag = (row | ((row_mask ^ row) << tag_bits)) << width
        for bit, literal in zip(bits, demand):
            address[literal] = tag | bit
    pending, rows = {}, [None]*height
    for demand in demands:
        if len(demand) != width:
            return None
        occupied, names = 0, []
        # Iteration, integer gate, signed lookup, branch, and word-wise union.
        meter.visit('accumulate_tagged_cells', (4+words)*width)
        for v in demand:
            if type(v) is not int:
                return None
            cell = address.get(v)
            if cell is not None:
                occupied |= cell
            else:
                meter.visit('validate_fresh_cell', 6+2*len(names))
                if (not v or -v in address or v in pending or -v in pending or
                        len(names)==4 or v in names or -v in names):
                    return None
                names.append(v)
        owner_tag = occupied >> width
        owner = owner_tag & row_mask
        free = full & ~occupied
        meter.visit('validate_donor_and_vacancies', 24+5*words)
        if (owner_tag.bit_count()!=tag_bits or owner>=height or rows[owner] is not None
                or len(names)!=4 or free.bit_count()!=4):
            return None
        rows[owner] = [free, {}, tuple(-v for v in names)]
        for v in names:
            pending[-v] = owner
    return address, pending, rows


def _contract(source, address, pending, rows, width, meter, stats):
    # The first eligible witness proposes an assignment. A one-column remainder
    # follows by bijection. Every raw exclusion is checked after this search.
    forced = shared = 0

    def assign(endpoint, owner, bit):
        nonlocal forced
        free, fixed, names = rows[owner]
        meter.visit('contract_supported_cell', 12)
        free ^= bit
        rows[owner][0] = free
        fixed[bit] = -endpoint
        del pending[endpoint]
        address[-endpoint] = bit
        if free.bit_count() == 1:
            meter.visit('force_single_column', 12)
            last = next(name for name in names if name in pending)
            fixed[free] = -last
            del pending[last]
            address[-last] = free
            rows[owner][0] = 0
            forced += 1

    step = max(1, len(source)//(4*len(rows)*width))
    for pos in range(step//2, len(source), step):
        clause = source[pos]
        meter.visit('sample_incident_exclusions', 6)
        if len(clause)!=2:
            continue
        a,b = clause
        if type(a) is not int or type(b) is not int:
            return False
        left,right = pending.get(a),pending.get(b)
        if left is None and right is None:
            continue
        meter.visit('find_column_observation', 7)
        if left is not None and right is not None:
            # Even without a known endpoint, two rows may have just one
            # available column in common. This nominates both assignments.
            bit = rows[left][0] & rows[right][0]
            if left == right or bit.bit_count()!=1:
                continue
            assign(a,left,bit)
            assign(b,right,bit)
            shared += 1
        else:
            endpoint, other, owner = (a,b,left) if left is not None else (b,a,right)
            bit = rows[owner][0] & address.get(-other,0)
            if bit:
                assign(endpoint,owner,bit)
        if not pending:
            break
    if stats is not None:
        stats.update(singleton_rows=forced, remaining_cells=len(pending), shared_witnesses=shared)
    # Complete a partially witnessed row deterministically. This is a proposal.
    for endpoint,owner in pending.items():
        free, fixed, _ = rows[owner]
        bit = free & -free
        meter.visit('complete_remaining_cell', 7)
        fixed[bit] = -endpoint
        rows[owner][0] = free ^ bit
    return True


def _apply_repairs(matrix, edits, placement, moves, meter):
    """Carry checked row permutations into the four edits and the returned model."""
    accepted = []
    width = len(matrix[0])
    for row, cycle in moves:
        start = 8*row
        meter.visit('locate_repaired_edits', 16+2*len(cycle))
        # A move involving a surviving name is outside this certificate format.
        with workspace(meter):
            meter.reserve(24+3*len(cycle))
            slots = {edits[i]%width: i+1 for i in range(start,start+8,2)}
            if not all(col in slots for col in cycle):
                continue
            meter.visit('rotate_checked_edits', 5+9*len(cycle))
            cells = matrix[row]
            values = [cells[col] for col in cycle]
            for i, col in enumerate(cycle):
                cells[col] = edits[slots[col]] = values[i-1]
            if placement is not None and placement[row] in cycle:
                placement[row] = cycle[(cycle.index(placement[row])+1)%len(cycle)]
        meter.reserve(2+len(cycle))
        accepted.append((row,cycle))
    return accepted


def probe(bank, source, limits, *, stats=None):
    meter = packed.Meter(history=bank.words,limits=limits)
    try:
        hit = _probe(bank,source,meter,stats)
    finally:
        if stats is not None:
            stats.update(work=meter.work, peak=meter.peak)
    return hit, meter


def _probe(bank,source,meter,stats):
    if type(source) not in (list,tuple) or not source or not bank.proofs:
        return None
    reverse = type(source[-1]) in (list,tuple) and len(source[-1])>2
    partition = paired._demands(bank,source,reverse,meter)
    if partition is None:
        return None
    offsets, candidates = partition
    meter.reserve(2*len(candidates) + 2*len(offsets))
    meter.visit('retrieve_demand_references', 3*len(offsets))
    demands = [source[-1-pos if reverse else pos] for pos in offsets]
    for index in candidates:
        template = bank.proofs[index]['matrix']
        height,width = len(template),len(template[0])
        if height!=len(demands):
            continue
        with workspace(meter):
            meter.reserve(12+height*(11+width))
            with workspace(meter):
                aligned = _align(template,demands,meter)
                if aligned is None:
                    continue
                address,pending,rows = aligned
                if not _contract(source,address,pending,rows,width,meter,stats):
                    return None
                matrix, edits = [], []
                for r,(_,fixed,_) in enumerate(rows):
                    meter.visit('materialize_four_edits',width+40)
                    cells = template[r].copy()
                    for bit,v in sorted(fixed.items()):
                        col = bit.bit_length()-1
                        cells[col] = v
                        edits.extend((r*width+col,v))
                    matrix.append(cells)
                del aligned, address, pending, rows
            if stats is not None:
                stats['proposal_work'] = meter.work
            try:
                with workspace(meter):
                    details = {}
                    verdict,placement = prior.runs.classify(source,reverse,offsets,matrix,meter,details)
                    applied = _apply_repairs(matrix,edits,placement,details.get('moves',()),meter)
                    if stats is not None:
                        stats['applied_repairs'] = applied
            except ValueError:
                continue
            if placement is not None:
                meter.reserve(height)
            proof = dict(format=prior.rule.FORMAT,matrix=matrix)
            patch = dict(template=index,direction=1,edits=edits)
            return prior.Hit(index,proof,verdict,placement,patch)
    return None
