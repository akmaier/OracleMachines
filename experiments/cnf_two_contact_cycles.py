"""Detach odd exclusion cycles with one or two contact vertices in a private column."""
from experiments import cnf_cycle_attachments as one

base = one.previous
matching, check, evidence_words = one.matching, one.check, one.evidence_words


def attachment(column, live, words, meter):
    """Two degree-two chains between the same branch vertices can form an odd cycle."""
    degree_two = branches = 0
    for row in base.indices(live):
        degree = (column[row] & live).bit_count()
        meter.visit('classify_cycle_contact', 4 + 3*words)
        if degree == 2:
            degree_two |= 1 << row
        elif degree > 2:
            branches |= 1 << row

    for start in base.indices(branches):
        meter.visit('index_contact_hub', 2 + words)
        paths = {}
        for first in base.indices(column[start] & degree_two):
            path = [start]
            last, end = start, first
            while degree_two & (1 << end):
                path.append(end)
                onward = (column[end] & live) ^ (1 << last)
                last, end = end, onward.bit_length()-1
                meter.visit('trace_contact_path', 6 + 4*words)
            # path contains the start and all internal vertices, excluding end.
            length = len(path)
            meter.visit('index_chain_endpoint', 8 + 3*words)
            if start == end and length % 2:
                return path, None
            if end <= start or not branches & (1 << end):
                continue
            if column[start] & (1 << end):
                # Include this direct edge so the recovered cycle has no chord.
                if length % 2 == 0:
                    return [*path, end], length
                continue
            other = paths.get((end, 1-length%2))
            if other is not None:
                return [*path, end, *other[:0:-1]], length
            paths.setdefault((end, length%2), path)
    return None


def detach(graphs, supports, meter):
    used = set()
    for rows in supports:
        meter.visit('screen_private_attachments', 1+len(rows))
        if not used.isdisjoint(rows):
            return graphs, []
        meter.reserve(3*len(rows))
        used.update(rows)
    relaxed, rings = list(graphs), []
    meter.reserve(2*len(graphs) + 15*len(used))
    for j, rows in enumerate(supports):
        if len(rows) < 4:
            continue
        column = graphs[j]
        words = (len(column)+63)//64
        meter.visit('index_attachment_support', (3+words)*len(rows))
        live = sum(1 << r for r in rows)
        while live.bit_count() >= 4:
            found = attachment(column, live, words, meter)
            if found is None:
                break
            ring, second = found
            members = sum(1 << r for r in ring)
            remaining = live ^ members
            hubs = [ring[0]] if second is None else [ring[0],ring[second]]
            if column is graphs[j]:
                meter.reserve((1+words)*len(column))
                meter.visit('copy_relaxed_column', len(column))
                column = relaxed[j] = list(column)
            for hub in hubs:
                contacts = column[hub] & remaining
                column[hub] &= ~contacts
                for other in base.indices(contacts):
                    column[other] &= ~(1 << hub)
                    meter.visit('relaxed_exclusion')
                meter.visit('remove_contact_edges', (5+3*words)*(1+contacts.bit_count()))
            meter.visit('retain_contact_cycle', (5+3*words)*len(ring))
            meter.visit('single_contact_cycle' if second is None else 'two_contact_cycle')
            rings.append((j, ring, second))
            live = remaining
    return relaxed, rings


def restore_model(matrix, rings, proof, meter):
    """Swap whole signed row assignments to place the cycle's occupants away from its contacts."""
    names, values = proof['names'], proof['values']
    meter.reserve(3*len(names))
    meter.visit('index_attachment_model', 3*len(names))
    index = {name:i for i,name in enumerate(names)}

    def occupied(literal):
        return values[index[abs(literal)]] == (literal > 0)

    width = len(matrix[0])
    for j, ring, second in rings:
        meter.visit('check_contact_occupancy', 6)
        if not occupied(matrix[ring[0]][j]) and (second is None or not occupied(matrix[ring[second]][j])):
            continue
        # The two open arcs are paths. Taking alternating rows in each
        # supplies exactly floor(len(ring)/2) places outside the contacts.
        with matching.cells.workspace(meter):
            meter.reserve(6*len(ring))
            meter.visit('repack_contact_cycle', 12*len(ring))
            target = ring[1::2] if second is None else ring[1:second:2] + ring[second+1::2]
            destinations = [row for row in target if not occupied(matrix[row][j])]
            allowed = set(target)
            movers = [row for row in ring if row not in allowed and occupied(matrix[row][j])]
            if len(movers) > len(destinations):
                raise AssertionError('Odd-cycle model exceeds certified capacity')
            for src,dst in zip(movers,destinations):
                meter.visit('swap_contact_rows', 12*width)
                for a,b in zip(matrix[src],matrix[dst]):
                    ia, ib = index[abs(a)], index[abs(b)]
                    same_sign = (a > 0) == (b > 0)
                    values[ia], values[ib] = values[ib] == same_sign, values[ia] == same_sign
            meter.visit('repacked_cycle')


def propose(source, meter, depth=matching.DEPTH):
    mode, proof = None, None
    with matching.cells.workspace(meter):
        found = base.layout(source, meter)
        if found is not None:
            matrix, graphs, supports, legacy = found
            with matching.cells.workspace(meter):
                relaxed, rings = detach(graphs, supports, meter)
                result = base.factored_evidence(matrix, relaxed, supports, source, meter)
                if result is not None:
                    mode, proof = result
                    if rings and mode == 'factored-private-model':
                        restore_model(matrix, rings, proof, meter)
                        mode = 'contact-cycle-model'
                    elif rings:
                        mode = 'contact-cycle-deficit'
            if proof is None and legacy:
                columns = base.permission_lists(graphs, meter)
                mode, proof = base.inherited_evidence(matrix, columns, source, meter)
    if proof is None:
        return base.pairs.stars.propose(source, meter, depth)
    words = evidence_words(proof)
    meter.reserve(words)
    meter.visit('retain_evidence', words)
    return mode, proof


def decide(source, meter, depth=matching.DEPTH):
    mode, proof = propose(source, meter, depth)
    verdict = 'open' if proof is None else check(source, proof, meter, depth)
    return mode, matching.cells.Answer(verdict, proof)
