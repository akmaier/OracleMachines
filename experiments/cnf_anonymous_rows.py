"""Transport signed columns when complete demands lose every donor name."""
from . import cnf_variable_vacancies as quarter

prior, packed, workspace = quarter.prior, quarter.packed, quarter.workspace


def _align(template, demands, meter):
    height, width = len(template), len(template[0])
    if not 3 <= width <= 64 or len(demands) != height:
        return None
    words = (width + height.bit_length() + 63) // 64
    meter.reserve((6 + words) * height * width + 10 * height + 4 * width)
    meter.visit('index_signed_owners', (3 + words) * height * width + 4 * height + 2 * width)
    bits = [1 << col for col in range(width)]
    address = {}
    for owner, row in enumerate(template):
        tag = (owner + 1) << width
        for bit, literal in zip(bits, row):
            address[-literal] = tag | bit

    anchored = set()
    fresh_rows = []
    pending = {}
    for demand in demands:
        if len(demand) != width:
            return None
        meter.visit('read_demand_literals', 3 * width + 3)
        if any(type(v) is not int or not v for v in demand):
            return None
        first = address.get(-demand[0])
        if first is not None:
            owner = (first >> width) - 1
            if owner in anchored:
                return None
            # The widths agree and the donor names are distinct. Containment
            # of the entire donor row also excludes duplicates and mixed owners.
            with workspace(meter):
                meter.reserve(5 * width + 8)
                meter.visit('bind_complete_demand', 3 * width + 4)
                names = set(demand)
                if not all(v in names for v in template[owner]):
                    return None
            anchored.add(owner)
        else:
            meter.reserve(16 * width + 6)
            meter.visit('check_anonymous_names', 9 * width + 3)
            for literal in demand:
                if (literal.bit_length() > 63 or literal in address or -literal in address
                        or literal in pending or -literal in pending):
                    return None
                pending[-literal] = None
            fresh_rows.append((min(demand), demand))
    if not anchored or not fresh_rows:
        return None
    meter.visit('match_unclaimed_rows', 3 * height + len(fresh_rows) * (2 + len(fresh_rows).bit_length()))
    unused = [r for r in range(height) if r not in anchored]
    if len(unused) != len(fresh_rows):
        return None
    # With one blank row the owner is forced. For multiple rows use a stable
    # representative; clause order cannot supply a historical row identity.
    vacancies, last = [0] * height, [0] * height
    for owner, (_, demand) in zip(unused, sorted(fresh_rows)):
        vacancies[owner] = (1 << width) - 1
        meter.visit('attach_anonymous_row', 5 * width + 2)
        for literal in demand:
            pending[-literal] = owner
            last[owner] ^= -literal
    return (address, pending, vacancies, last), unused


def probe(bank, source, limits, *, stats=None):
    meter = packed.Meter(history=bank.words, limits=limits)
    try:
        hit = _probe(bank, source, meter, stats)
    finally:
        if stats is not None:
            stats.update(work=meter.work, peak=meter.peak)
    return hit, meter


def _probe(bank, source, meter, stats):
    if type(source) not in (list, tuple) or not source or not bank.proofs:
        return None
    reverse = type(source[-1]) in (list, tuple) and len(source[-1]) > 2
    partition = quarter._partition(bank, source, reverse, meter)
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
                match = _align(template, demands, meter)
                if match is None:
                    continue
                aligned, unused = match
                meter.visit('copy_template_rows', height * (width + 2))
                matrix = [row.copy() for row in template]
                if not quarter._fill(source, aligned, matrix, meter, stats, False, True):
                    return None
                del match, aligned
            if stats is not None:
                stats.update(proposal_work=meter.work, anonymous_rows=len(unused))
            details = {}
            try:
                with workspace(meter):
                    verdict, placement = quarter._classify(source, reverse, offsets, matrix, meter, details)
            except ValueError:
                continue
            if placement is not None:
                meter.reserve(height)
            applied = []
            for owner, cycle in details['moves']:
                meter.visit('locate_anonymous_repair', len(unused) + 3)
                if owner in unused:
                    meter.reserve(4 + 2 * len(cycle))
                    meter.visit('rotate_checked_row', 5 + 9 * len(cycle))
                    cells = matrix[owner]
                    values = [cells[j] for j in cycle]
                    for i, col in enumerate(cycle):
                        cells[col] = values[i-1]
                    if placement is not None and placement[owner] in cycle:
                        placement[owner] = cycle[(cycle.index(placement[owner]) + 1) % len(cycle)]
                    applied.append((owner, cycle))
            edits = []
            meter.reserve(6 + 2 * width * len(unused))
            for owner in unused:
                meter.visit('encode_full_row', 3 + 5 * width)
                for col, literal in enumerate(matrix[owner]):
                    edits.extend((owner * width + col, literal))
            if stats is not None:
                stats['applied_repairs'] = applied
            proof = dict(format=prior.rule.FORMAT, matrix=matrix)
            return prior.Hit(index, proof, verdict, placement, dict(template=index, direction=1, edits=edits))
    return None
