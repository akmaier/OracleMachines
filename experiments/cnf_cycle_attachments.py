"""Detach private odd exclusion cycles whose external edges share one vertex."""
from experiments import cnf_private_cycles as previous

matching = previous.matching
check, evidence_words = previous.check, previous.evidence_words


def attached_ring(exclusions, live, words, meter):
    """Walk degree-two chains from branch vertices. A return to the same hub closes a ring."""
    degree_two = 0
    hubs = []
    for row in previous.indices(live):
        degree = (exclusions[row] & live).bit_count()
        meter.visit('classify_attachment_vertex', 4 + 3*words)
        if degree == 2:
            degree_two |= 1 << row
        elif degree > 2:
            hubs.append(row)
    for hub in hubs:
        for first in previous.indices(exclusions[hub] & degree_two):
            ring = [hub]
            last, row = hub, first
            while degree_two & (1 << row):
                ring.append(row)
                onward = (exclusions[row] & live) ^ (1 << last)
                last, row = row, onward.bit_length()-1
                meter.visit('walk_attachment_chain', 6 + 4*words)
            if row == hub and len(ring) % 2:
                return ring
    return None


def detach(graphs, supports, meter):
    """Return relaxed masks and the ordered rings whose hubs must be avoided."""
    used = set()
    for rows in supports:
        meter.visit('screen_private_attachments', 1+len(rows))
        if not used.isdisjoint(rows):
            return graphs, []
        meter.reserve(3*len(rows))
        used.update(rows)
    relaxed = list(graphs)
    rings = []
    meter.reserve(2*len(graphs) + 10*len(used))
    for j, rows in enumerate(supports):
        if len(rows) < 4:
            continue
        column = graphs[j]
        words = (len(column)+63)//64
        meter.visit('index_attachment_support', (3+words)*len(rows))
        live = sum(1 << r for r in rows)
        while live.bit_count() >= 4:
            ring = attached_ring(column, live, words, meter)
            if ring is None:
                break
            hub = ring[0]
            members = sum(1 << r for r in ring)
            contacts = column[hub] & live & ~members
            if column is graphs[j]:
                meter.reserve((1+words)*len(column))
                column = relaxed[j] = list(column)
            column[hub] &= ~contacts
            for other in previous.indices(contacts):
                column[other] &= ~(1 << hub)
                meter.visit('relaxed_exclusion')
            meter.visit('cut_cycle_attachment', (5+3*words)*(len(ring)+contacts.bit_count()))
            meter.visit('detached_cycle')
            rings.append((j, ring))
            live &= ~members
    return relaxed, rings


def restore_model(matrix, rings, proof, meter):
    """Move the preceding row's choices onto each occupied hub of a detached cycle."""
    names, values = proof['names'], proof['values']
    meter.reserve(3*len(names))
    meter.visit('index_attachment_model', 3*len(names))
    index = {name: i for i, name in enumerate(names)}
    for j, ring in rings:
        hub = matrix[ring[0]][j]
        meter.visit('check_attachment_hub', 3)
        if values[index[abs(hub)]] != (hub > 0):
            continue
        # The predecessor is unoccupied on this column. Move complete signed
        # row assignments so all other singly occupied columns stay feasible.
        width = len(matrix[0])
        meter.visit('rotate_attachment_rows', 10*width*len(ring))
        with matching.cells.workspace(meter):
            meter.reserve(2*width)
            carry = [values[index[abs(v)]] == (v > 0) for v in matrix[ring[-1]]]
            for r in ring:
                for k, literal in enumerate(matrix[r]):
                    pos = index[abs(literal)]
                    prior_value = values[pos] == (literal > 0)
                    values[pos] = carry[k] == (literal > 0)
                    carry[k] = prior_value
        meter.visit('rotated_cycle')


def propose(source, meter, depth=matching.DEPTH):
    mode, proof = None, None
    with matching.cells.workspace(meter):
        found = previous.layout(source, meter)
        if found is not None:
            matrix, graphs, supports, legacy = found
            with matching.cells.workspace(meter):
                relaxed, rings = detach(graphs, supports, meter)
                result = previous.factored_evidence(matrix, relaxed, supports, source, meter)
                if result is not None:
                    mode, proof = result
                    if rings and mode == 'factored-private-model':
                        restore_model(matrix, rings, proof, meter)
                        mode = 'attached-cycle-model'
                    elif rings:
                        mode = 'attached-cycle-deficit'
            if proof is None and legacy:
                columns = previous.permission_lists(graphs, meter)
                mode, proof = previous.inherited_evidence(matrix, columns, source, meter)
    if proof is None:
        return previous.pairs.stars.propose(source, meter, depth)
    words = evidence_words(proof)
    meter.reserve(words)
    meter.visit('retain_evidence', words)
    return mode, proof


def decide(source, meter, depth=matching.DEPTH):
    mode, proof = propose(source, meter, depth)
    verdict = 'open' if proof is None else check(source, proof, meter, depth)
    return mode, matching.cells.Answer(verdict, proof)
