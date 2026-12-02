"""Checked transport when each demand replaces two signed variables by fresh names."""
from . import cnf_renamed_coordinates as prior

packed, workspace = prior.packed, prior.workspace


def _demands(bank, source, reverse, meter):
    offsets, candidates = [], []
    for pos, clause in enumerate(reversed(source) if reverse else source):
        meter.visit('partition_source_arity', 2)
        if type(clause) not in (list, tuple):
            return None
        if len(clause) == 2:
            continue
        meter.reserve(2)
        offsets.append(pos)
        if not candidates:
            with workspace(meter):
                candidates = prior.candidates(bank, clause, meter)
            if not candidates and len(offsets) == 3:
                return None
    return offsets, candidates


def _align(template, demands, meter):
    """Match surviving signed cells and validate each demand on the same visit."""
    height, width = len(template), len(template[0])
    if width < 3 or width > 64 or len(demands) != height:
        return None
    meter.reserve(10*height*width + 4*width + 32*height)
    bits = [1 << col for col in range(width)]
    all_columns = (1 << width) - 1
    address = {}
    meter.visit('index_signed_template', 5*height*width + 2*width)
    for row, demand in enumerate(template):
        for col, literal in enumerate(demand):
            address[literal] = row, col, bits[col]

    pairs = [None] * height
    fresh = {}
    for demand in demands:
        if len(demand) != width:
            return None
        owner = None
        occupied = 0
        new = []
        # Type check, signed lookup, owner check, read and union a one-word mask.
        # All exceptional/fresh-cell checks and bit extraction are charged below.
        meter.visit('validate_surviving_cells', 8*width)
        for literal in demand:
            if type(literal) is not int:
                return None
            cell = address.get(literal)
            if cell is None:
                meter.visit('validate_fresh_cell', 7)
                if not literal or -literal in address or literal in fresh or -literal in fresh or len(new) == 2:
                    return None
                if literal in new or -literal in new:
                    return None
                new.append(literal)
            else:
                row, _, bit = cell
                if owner is None:
                    owner = row
                elif owner != row:
                    return None
                occupied |= bit
        free = all_columns ^ occupied
        meter.visit('extract_two_vacancies', 15)
        if owner is None or pairs[owner] is not None or len(new) != 2 or free.bit_count() != 2:
            return None
        first = free & -free
        columns = first.bit_length()-1, (free ^ first).bit_length()-1
        pairs[owner] = new, columns
        for index, literal in enumerate(new):
            fresh[-literal] = owner, index
    return pairs, fresh, address


def _vote(source, pairs, fresh, address, width, meter, stats):
    # The two alternatives in a row are complementary. A vote from either new
    # cell discriminates between the same two permutations.
    balance = [0] * len(pairs)
    step = max(2, len(source)//(2*len(pairs)*width))
    for pos in range(step//2, len(source), step):
        clause = source[pos]
        # One source read, one arity check, two type gates and two lookups.
        meter.visit('sample_incident_exclusions', 6)
        if len(clause) != 2:
            continue
        a, b = clause
        if type(a) is not int or type(b) is not int:
            return None
        for cell, other in ((fresh.get(a), b), (fresh.get(b), a)):
            if cell is None:
                continue
            meter.visit('compare_paired_columns', 8)
            neighbor = address.get(-other)
            if neighbor is None:
                continue
            row, which = cell
            columns = pairs[row][1]
            if neighbor[1] == columns[which]:
                balance[row] += 1
            elif neighbor[1] == columns[1-which]:
                balance[row] -= 1
            else:
                continue
            meter.visit('test_vote_margin', 2)
            if abs(balance[row]) == 3:
                # A three-vote lead fixes this proposal only. The final verifier
                # still binds every exclusion, including contrary later evidence.
                meter.visit('retire_paired_votes', 6)
                for literal in pairs[row][0]:
                    del fresh[-literal]
                if not fresh:
                    if stats is not None:
                        stats['three_vote_rows'] = len(pairs)
                    return balance
    if stats is not None:
        stats['three_vote_rows'] = len(pairs) - len(fresh)//2
    return balance


def probe(bank, source, limits, *, stats=None):
    """Propose from the frozen bank, then bind and solve the complete target CNF."""
    meter = packed.Meter(history=bank.words, limits=limits)
    if type(source) not in (list, tuple) or not source or not bank.proofs:
        return None, meter
    reverse = type(source[-1]) in (list, tuple) and len(source[-1]) > 2
    partition = _demands(bank, source, reverse, meter)
    if partition is None:
        return None, meter
    offsets, candidates = partition
    meter.reserve(2*len(candidates) + 2*len(offsets))
    meter.visit('retrieve_demand_references', 3*len(offsets))
    demands = [source[-1-pos if reverse else pos] for pos in offsets]
    for index in candidates:
        template = bank.proofs[index]['matrix']
        height, width = len(template), len(template[0])
        if height != len(demands) or width > 64:
            continue
        with workspace(meter):
            meter.reserve(12 + height*(7+width))
            with workspace(meter):
                aligned = _align(template, demands, meter)
                if aligned is None:
                    continue
                pairs, fresh, address = aligned
                balance = _vote(source, pairs, fresh, address, width, meter, stats)
                if balance is None:
                    return None, meter
                matrix, edits = [], []
                for row, (new, (left, right)) in enumerate(pairs):
                    meter.visit('materialize_paired_edits', width + 15)
                    a, b = new if balance[row] >= 0 else (new[1], new[0])
                    cells = template[row].copy()
                    cells[left], cells[right] = a, b
                    matrix.append(cells)
                    edits.extend((row*width+left, a, row*width+right, b))
                if stats is not None:
                    stats.update(tied_rows=balance.count(0), proposal_work=meter.work)
                del aligned, pairs, fresh, address, balance
            try:
                with workspace(meter):
                    verdict, placement = prior.runs.classify(source, reverse, offsets, matrix, meter)
            except ValueError:
                continue
            if placement is not None:
                meter.reserve(height)
            proof = dict(format=prior.rule.FORMAT, matrix=matrix)
            patch = dict(template=index, direction=1, edits=edits)
            return prior.Hit(index, proof, verdict, placement, patch), meter
    return None, meter
