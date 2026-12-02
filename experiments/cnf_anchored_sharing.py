"""Represent each saved column by a permitted pair pointing to the group's least row."""
from . import cnf_exclusion_stars as stars

options, packed, workspace = stars.options, stars.packed, stars.workspace
FORMAT = 'cnf-anchored-sharing-v1'


def sharing_graph(lower, links, meter, stats):
    """Join pairs across disjoint resources, or within a column around one anchor."""
    h, w = len(lower[0]), len(lower)
    row_words = (h + 63) // 64
    owners, columns = [0] * h, [0] * w
    cells, vertices, neighbors = {}, [], []
    triangles = 0
    meter.reserve(3 * (h + w) + 16)
    meter.visit('scan_anchor_masks', 2 * h * w)
    for j, column in enumerate(lower):
        ids = {}
        for b, mask in enumerate(column):
            while mask:
                bit = mask & -mask
                mask ^= bit
                a = bit.bit_length() - 1
                idx = len(vertices)
                if idx >= options.MAX_OPTIONS:
                    stats.update(boundary='vertex-limit', minimum_vertices=idx + 1)
                    return None
                words = 1 + idx // 64
                meter.reserve(28 + 9 * words)
                meter.visit('index_anchor_edge', 23 + 6 * words + 3 * row_words)
                choice = 1 << idx
                ids[a, b] = idx
                vertices.append((j, a, b))
                neighbors.append(0)
                columns[j] |= choice
                for r in (a, b):
                    owners[r] |= choice
                    cells[j, r] = cells.get((j, r), 0) | choice
                # For c < a < b, the pair (a,b) licenses joining (c,a)
                # and (c,b). Both vertex IDs already exist in this ordering.
                common = column[a] & column[b]
                while common:
                    third = common & -common
                    common ^= third
                    c = third.bit_length() - 1
                    left, right = ids[c, a], ids[c, b]
                    neighbors[left] |= 1 << right
                    neighbors[right] |= 1 << left
                    triangles += 1
                    meter.visit('join_anchor_guests', 12 + 4 * words + 2 * row_words)
        # Only the pair-to-ID lookup is temporary. Keep the compatibility masks.
        meter.release(6 * len(ids))
        del ids

    n = len(vertices)
    words = (n + 63) // 64
    universe = (1 << n) - 1
    meter.visit('bind_anchor_resources', (7 + 5 * words) * n)
    for i, (j, a, b) in enumerate(vertices):
        neighbors[i] |= universe & ~(columns[j] | owners[a] | owners[b])
    for x, y in links:
        first, second = cells.get(x, 0), cells.get(y, 0)
        meter.visit('look_up_anchor_link', 4)
        if first and second:
            for affected, forbidden in ((first, second), (second, first)):
                while affected:
                    bit = affected & -affected
                    affected ^= bit
                    neighbors[bit.bit_length() - 1] &= ~forbidden
                    meter.visit('project_anchor_link', 6 + 3 * words)
    stats.update(vertices=n, triangles=triangles)
    return vertices, neighbors


def packing(lower, links, meter, stats):
    h, w = len(lower[0]), len(lower)
    stats['required'] = h - w
    with workspace(meter):
        graph = sharing_graph(lower, links, meter, stats)
        if graph is None:
            return 'open', None
        vertices, neighbors = graph
        before = meter.work
        chosen = options.maximum_sharing(neighbors, meter)
        stats.update(maximum=chosen.bit_count(), search_work=meter.work - before)
        if stats['maximum'] < h - w:
            return 'unsat', None
        meter.reserve(10 * chosen.bit_count() + 4)
        meter.visit('collect_anchor_groups', (11 + (len(vertices) + 63) // 64) * chosen.bit_count())
        groups = {}
        while chosen:
            bit = chosen & -chosen
            chosen ^= bit
            j, a, b = vertices[bit.bit_length() - 1]
            if j not in groups:
                groups[j] = [a]
            groups[j].append(b)
        result = options.slots.linked.lift_groups(h, w, list(groups.items()), links, meter)
        if result is None:
            stats['boundary'] = 'singleton-extension'
            return 'open', None
    meter.reserve(h + 3)
    return result


def classify(source, proof, meter, stats=None):
    if type(proof) is not dict or set(proof) != {'matrix', 'format'} or proof['format'] != FORMAT:
        raise ValueError('Invalid anchored sharing certificate')
    lower, links = options.slots.relations(source, proof['matrix'], meter)
    return packing(lower, links, meter, {} if stats is None else stats)


def bind(catalog, source, meter):
    with workspace(meter):
        grouped = stars.grouped_certificate(catalog, source, meter)
    if grouped is not None:
        matrix = grouped['matrix']
        meter.reserve(options.evidence_words(grouped))
        lower, links = options.slots.relations(source, matrix, meter)
        return matrix, lower, links
    start = meter.live
    groups, demands = stars.index(source, meter)
    index_words = meter.live - start
    h, w = len(demands), len(demands[0])
    meter.visit('match_indexed_dimensions', 4 * len(catalog.donors))
    if h <= w or not any((d.height, d.width) == (h, w) for d in catalog.donors):
        raise ValueError('Unknown dimensions')
    matrix, _, _ = stars.coordinates(groups, demands, 4, meter)
    lower, links = stars.relations(groups, matrix, catalog.layouts[h], meter)
    del groups, demands
    meter.release(index_words)
    return matrix, lower, links


def probe(catalog, source, limits):
    try:
        meter = packed.Meter(history=catalog.words, limits=limits)
    except packed.LimitReached as stop:
        retained = catalog.words if catalog.words <= limits.storage else 0
        return dict(verdict='open', stop=stop.resource, required_resource=stop.required,
                    work=0, peak=retained), None
    result, cert = dict(verdict='open'), None
    try:
        if type(source) not in (tuple, list) or not source:
            raise ValueError('Missing source')
        matrix, lower, links = bind(catalog, source, meter)
        result['binding_work'] = meter.work
        links, moves = options.prior.repair(lower, links, meter)
        verdict, placement = packing(lower, links, meter, result)
        if verdict != 'open':
            for r, cycle in moves:
                with workspace(meter):
                    meter.reserve(len(cycle) + 2)
                    meter.visit('retain_repaired_matrix', 5 + 5 * len(cycle))
                    cells = [matrix[r][j] for j in cycle]
                    for i, j in enumerate(cycle):
                        matrix[r][j] = cells[i - 1]
            result.update(verdict=verdict, repairs=moves)
            cert = dict(format=FORMAT, matrix=matrix), placement
    except packed.LimitReached as stop:
        result.update(stop=stop.resource, required_resource=stop.required)
    except ValueError:
        result['rejected'] = True
    return dict(result, work=meter.work, peak=meter.peak), cert
