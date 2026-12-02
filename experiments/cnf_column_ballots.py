"""Propose densely linked signed columns using two disjoint samples of raw clauses."""
from itertools import chain

from experiments import cnf_resource_backdoors as prior

packed, matching, workspace = prior.packed, prior.matching, prior.workspace
check, evidence_words = prior.check, prior.evidence_words


def dimensions(size, meter):
    if size < 65_536:
        return
    stop = 1 << ((size.bit_length() + 4) // 3)
    for h in range(7, stop + 1):
        meter.visit('screen_ballot_dimensions', 9)
        w, extra = divmod(size - h, h * (h - 1) // 2)
        if 21 <= w < h and w >= 3 * (h - w + 1) and h <= extra <= 2 * h:
            yield h, w


def demand_literals(source, h, w, meter):
    """The verifier later checks duplicates, omitted demands and the signed address map."""
    meter.reserve(8 * h * w + 3 * h)
    literals, seen = [], set()
    order = reversed(source) if isinstance(source[-1], (tuple, list)) and len(source[-1]) == w else source
    for clause in order:
        meter.visit('collect_ballot_rows')
        if type(clause) not in (tuple, list):
            raise ValueError('Invalid source clause')
        if len(clause) == 2:
            continue
        if len(clause) != w:
            return None
        meter.visit('index_ballot_row', 8 * w)
        if any(type(x) is not int or not x for x in clause):
            raise ValueError('Invalid signed demand')
        variables = {abs(x) for x in clause}
        if len(variables) != w or not variables.isdisjoint(seen):
            continue
        seen.update(variables)
        literals.extend(clause)
        if len(literals) == h * w:
            return literals
    return None


def sample_edges(source, addr, start, step, meter, *, defer=0):
    positions = range(start, len(source), step)
    for pos in chain(positions[defer:], positions[:defer]):
        clause = source[pos]
        meter.visit('sample_ballot_clause', 2)
        if type(clause) not in (list, tuple):
            raise ValueError('Invalid clause')
        if len(clause) != 2:
            continue
        x, y = clause
        if type(x) is not int or type(y) is not int or not x or not y:
            raise ValueError('Invalid binary literal')
        if x == -y:
            continue
        meter.visit('lookup_ballot_endpoints', 4)
        yield addr.get(x), addr.get(y)


def provisional_columns(edges, h, w, meter):
    """Grow row-disjoint components. A cross-column edge can still cause a false join."""
    cells, words = h * w, (h + 63) // 64
    meter.reserve((9 + words) * cells)
    meter.visit('initialize_ballot_forest', 4 * cells)
    owner = list(range(cells))
    members = [[i] for i in owner]
    rows = [1 << (i // w) for i in owner]
    for a, b in edges:
        if a is None or b is None:
            return None
        u, v = owner[a], owner[b]
        meter.visit('compare_ballot_roots', 2 + words)
        if u == v:
            continue
        if rows[u] & rows[v]:
            meter.visit('reject_overlapping_rows')
            continue
        if len(members[u]) < len(members[v]):
            u, v = v, u
        moved = members[v]
        meter.visit('join_ballot_roots', 7 + 2 * words + 3 * len(moved))
        for cell in moved:
            owner[cell] = u
        members[u].extend(moved)
        members[v] = []
        rows[u] |= rows[v]
    meter.visit('label_ballot_components', 4 * cells)
    roots = [i for i, group in enumerate(members) if 2 * len(group) > h]
    if len(roots) != w:
        return None
    ids = {root: j for j, root in enumerate(roots)}
    return [ids.get(root, -1) for root in owner]


def complete_rows(literals, labels, agreements, alternatives, w, meter):
    """Place disputed cells by descending support, then fill a single forced vacancy."""
    cells = len(literals)
    meter.reserve(3 * cells + 20 * w)
    meter.visit('emit_ballot_rows', 5 * cells)
    matrix = []
    for start in range(0, cells, w):
        row, pending, scores = [0] * w, set(), []
        with workspace(meter):
            for i in range(start, start + w):
                j = labels[i]
                if j >= 0 and i not in alternatives:
                    row[j] = literals[i]
                    continue
                meter.reserve(4)
                pending.add(i)
                if j >= 0 and agreements[i]:
                    meter.reserve(6)
                    scores.append((agreements[i], True, i, j))
                meter.reserve(6 * len(alternatives.get(i, {})))
                scores.extend((count, False, i, col) for col, count in alternatives.get(i, {}).items())
            if pending:
                meter.visit('order_ballot_choices', (5 + len(scores).bit_length()) * len(scores) + 3 * len(pending))
                meter.reserve(2 * len(scores))
                for _, _, i, j in sorted(scores, reverse=True):
                    if i in pending and not row[j]:
                        row[j] = literals[i]
                        pending.remove(i)
                        if labels[i] >= 0 and labels[i] != j:
                            meter.visit('revise_provisional_column')
                if len(pending) > 1:
                    return None
                if pending:
                    meter.visit('fill_ballot_vacancy', w + 2)
                    i = pending.pop()
                    j = row.index(0)
                    row[j] = literals[i]
                    if labels[i] >= 0 and labels[i] != j:
                        meter.visit('revise_provisional_column')
        matrix.append(row)
    return dict(format=prior.FORMAT, matrix=matrix)


def grouped_proposal(source, literals, addr, h, w, meter):
    """Follow contiguous exclusion blocks using their observed signed endpoints."""
    if type(source[-1]) not in (tuple, list) or len(source[-1]) != w:
        return None
    meter.reserve(2 * h * w + 10 * h)
    matrix = [[0] * w for _ in range(h)]
    meter.visit('allocate_grouped_columns', h * w)
    block, start = h * (h - 1) // 2, 0
    for j in range(w):
        members = set()
        for pos in range(start, min(start + 3 * h, len(source))):
            clause = source[pos]
            meter.visit('read_grouped_pair', 3)
            if type(clause) not in (list, tuple) or len(clause) != 2:
                return None
            for x in clause:
                meter.visit('locate_grouped_cell', 6)
                if type(x) is not int or x not in addr:
                    return None
                i = addr[x]
                row = matrix[i // w]
                if row[j] and row[j] != literals[i]:
                    return None
                row[j] = literals[i]
                members.add(x)
            if len(members) == h:
                break
        if len(members) != h:
            return None
        # A dense block may omit exclusions. Walk back from its nominal end
        # until both endpoints belong to the observed column.
        if j + 1 < w:
            end = min(start + block, len(source))
            for pos in range(end - 1, max(start, end - h - 1) - 1, -1):
                clause = source[pos]
                meter.visit('find_grouped_boundary', 6)
                if (type(clause) in (tuple, list) and len(clause) == 2
                        and all(type(x) is int and x in members for x in clause)):
                    start = pos + 1
                    break
            else:
                return None
    return dict(format=prior.FORMAT, matrix=matrix)


def concentrated_prefix(source, addr, h, w, meter):
    """Defer early forest unions if the first h pairs touch fewer than half the rows."""
    if len(source) < h:
        return False
    meter.reserve(6 * h)
    rows = set()
    for pos in range(h):
        clause = source[pos]
        meter.visit('screen_prefix_rows', 8)
        if type(clause) not in (tuple, list) or len(clause) != 2:
            return False
        for x in clause:
            i = addr.get(x) if type(x) is int else None
            if i is None:
                return False
            rows.add(i // w)
    return 2 * len(rows) < h


def recover(source, h, w, meter):
    literals = demand_literals(source, h, w, meter)
    if literals is None:
        return None
    cells = h * w
    meter.reserve(6 * cells)
    meter.visit('address_ballot_literals', 3 * cells)
    addr = {-v: i for i, v in enumerate(literals)}
    with workspace(meter):
        grouped = grouped_proposal(source, literals, addr, h, w, meter)
    if grouped is not None:
        return grouped
    step = max(2, len(source) // (2 * cells))
    with workspace(meter):
        defer = 2 * h if concentrated_prefix(source, addr, h, w, meter) else 0
        edges = sample_edges(source, addr, 0, step, meter, defer=defer)
        labels = provisional_columns(edges, h, w, meter)
    if labels is None:
        return None
    meter.reserve(3 * cells)
    agreements, alternatives = [0] * cells, {}
    for a, b in sample_edges(source, addr, step // 2, step, meter):
        if a is None or b is None:
            return None
        j, k = labels[a], labels[b]
        meter.visit('compare_ballot_labels', 5)
        if j == k:
            if j >= 0:
                agreements[a] += 1
                agreements[b] += 1
        else:
            for i, col in ((a, k), (b, j)):
                if col < 0:
                    continue
                meter.visit('record_alternative_column', 6)
                if i not in alternatives:
                    meter.reserve(6)
                    alternatives[i] = {}
                counts = alternatives[i]
                if col not in counts:
                    meter.reserve(4)
                counts[col] = counts.get(col, 0) + 1
    return complete_rows(literals, labels, agreements, alternatives, w, meter)


def decide(source, meter, depth=matching.DEPTH, *, trace=None):
    for h, w in dimensions(len(source), meter):
        # On smaller shuffled inputs a single anchor normally fits the budget.
        if len(source) < 100_000 and (type(source[-1]) not in (tuple, list) or len(source[-1]) != w):
            continue
        with workspace(meter):
            proof = recover(source, h, w, meter)
        if proof is None:
            continue
        words = evidence_words(proof)
        meter.reserve(words)
        meter.visit('retain_ballot_matrix', words)
        if trace is not None:
            trace.update(mode='column-ballots', discovery_work=meter.work)
        try:
            verdict = check(source, proof, meter, depth)
        except ValueError:
            meter.release(words)
            if trace is not None:
                trace.clear()
        else:
            return 'column-ballots', matching.cells.Answer(verdict, proof)
    return prior.decide(source, meter, depth, trace=trace)
