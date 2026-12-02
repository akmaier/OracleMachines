"""Price simultaneous pair and triple occupancies in a verified signed rectangle."""
from . import cnf_exclusion_stars as stars

options, packed, workspace = stars.options, stars.packed, stars.workspace
FORMAT = 'cnf-weighted-sharing-v1'


def sharing_graph(lower, links, meter, stats):
    """Expand a triple into two mutually adjacent copies with identical external neighbors."""
    height, width = len(lower[0]), len(lower)
    row_words = (height + 63) // 64
    owners, columns = [0] * height, [0] * width
    cells, choices = {}, []
    vertices = 0
    triples = 0
    meter.reserve(3 * (height + width) + 12)
    meter.visit('scan_occupancy_masks', 2 * height * width)

    def add(column, rows):
        nonlocal vertices, triples
        weight = len(rows) - 1
        if vertices + weight > options.MAX_OPTIONS:
            stats['boundary'] = 'vertex-limit'
            return False
        copies = ((1 << weight) - 1) << vertices
        vertices += weight
        triples += weight - 1
        words = (vertices + 63) // 64
        meter.reserve(12 + len(rows) * (6 + 2 * words) + weight * (3 + words))
        meter.visit('index_occupancy_choice', 8 + (3 + 2 * words) * len(rows))
        choices.append((column, rows, copies))
        columns[column] |= copies
        for row in rows:
            owners[row] |= copies
            cells[column, row] = cells.get((column, row), 0) | copies
        return True

    for j, column in enumerate(lower):
        for b, mask in enumerate(column):
            while mask:
                bit = mask & -mask
                mask ^= bit
                a = bit.bit_length() - 1
                common = column[a] & column[b]
                meter.visit('find_occupancy_triangle', 7 + 3 * row_words)
                if not add(j, (a, b)):
                    return None
                while common:
                    third = common & -common
                    common ^= third
                    c = third.bit_length() - 1
                    meter.visit('screen_four_row_sharing', 8 + 4 * row_words)
                    if column[c] & column[a] & column[b]:
                        stats['boundary'] = 'four-row-clique'
                        return None
                    if not add(j, (c, a, b)):
                        return None

    words = (vertices + 63) // 64
    universe = (1 << vertices) - 1
    neighbors = []
    for j, rows, copies in choices:
        blocked = columns[j]
        for r in rows:
            blocked |= owners[r]
        available = (universe & ~blocked) | copies
        meter.visit('bind_occupancy_resources', (4 + 2 * words) * (len(rows) + 1))
        for _ in range(len(rows) - 1):
            neighbors.append(available ^ (1 << len(neighbors)))
    for left, right in links:
        first, second = cells.get(left, 0), cells.get(right, 0)
        meter.visit('look_up_occupancy_link', 4)
        if first and second:
            for affected, forbidden in ((first, second), (second, first)):
                while affected:
                    bit = affected & -affected
                    affected ^= bit
                    neighbors[bit.bit_length() - 1] &= ~forbidden
                    meter.visit('project_occupancy_link', 6 + 3 * words)
    stats.update(pairs=len(choices) - triples, triples=triples, vertices=vertices)
    return choices, neighbors


def packing(lower, links, meter, stats):
    height, width = len(lower[0]), len(lower)
    stats['required'] = height - width
    with workspace(meter):
        graph = sharing_graph(lower, links, meter, stats)
        if graph is None:
            return 'open', None
        choices, neighbors = graph
        selected = options.maximum_sharing(neighbors, meter)
        stats['maximum'] = selected.bit_count()
        if stats['maximum'] < height - width:
            verdict, placement = 'unsat', None
        else:
            meter.reserve(4 * len(choices))
            meter.visit('extract_occupancy_choices', (5 + (len(neighbors) + 63) // 64) * len(choices))
            groups = [(j, rows) for j, rows, copies in choices if selected & copies]
            result = options.slots.linked.lift_groups(height, width, groups, links, meter)
            if result is None:
                stats['boundary'] = 'singleton-extension'
                return 'open', None
            verdict, placement = result
    if placement is not None:
        meter.reserve(height + 3)
    return verdict, placement


def classify(source, proof, meter, stats=None):
    if type(proof) is not dict or set(proof) != {'matrix', 'format'} or proof['format'] != FORMAT:
        raise ValueError('Invalid weighted-sharing certificate')
    lower, links = options.slots.relations(source, proof['matrix'], meter)
    return packing(lower, links, meter, {} if stats is None else stats)


def decide_matrix(lower, links, matrix, meter, stats):
    links, moves = options.prior.repair(lower, links, meter)
    stats['repairs'] = moves
    verdict, placement = packing(lower, links, meter, stats)
    if verdict == 'open':
        return verdict, placement
    for r, cycle in moves:
        with workspace(meter):
            meter.reserve(len(cycle) + 2)
            meter.visit('retain_repaired_matrix', 5 + 5 * len(cycle))
            cells = [matrix[r][j] for j in cycle]
            for i, j in enumerate(cycle):
                matrix[r][j] = cells[i - 1]
    return verdict, placement


def probe(catalog, source, limits):
    try:
        meter = packed.Meter(history=catalog.words, limits=limits)
    except packed.LimitReached as stop:
        retained = catalog.words if catalog.words <= limits.storage else 0
        return dict(verdict='open', stage='startup', stop=stop.resource,
                    required_resource=stop.required, work=0, peak=retained), None
    result = dict(verdict='open', stage='discovery')
    evidence = None
    try:
        if type(source) not in (tuple, list) or not source:
            raise ValueError('Missing source')
        with workspace(meter):
            grouped = stars.grouped_certificate(catalog, source, meter)
        if grouped is not None:
            matrix = grouped['matrix']
            meter.reserve(options.evidence_words(grouped))
            result['route'] = 'grouped'
            lower, links = options.slots.relations(source, matrix, meter)
        else:
            start = meter.live
            groups, demands = stars.index(source, meter)
            index_words = meter.live - start
            h, w = len(demands), len(demands[0])
            meter.visit('match_indexed_dimensions', 4 * len(catalog.donors))
            if h <= w or not any((d.height, d.width) == (h, w) for d in catalog.donors):
                raise ValueError('Unknown dimensions')
            result['route'] = 'shuffled'
            matrix, _, _ = stars.coordinates(groups, demands, 4, meter)
            lower, links = stars.relations(groups, matrix, catalog.layouts[h], meter)
            del groups, demands
            meter.release(index_words)
        result.update(stage='sharing', binding_work=meter.work)
        verdict, placement = decide_matrix(lower, links, matrix, meter, result)
        if verdict != 'open':
            result['verdict'] = verdict
            evidence = dict(format=FORMAT, matrix=matrix), placement
    except packed.LimitReached as stop:
        result.update(stop=stop.resource, required_resource=stop.required)
    except ValueError:
        result['rejected'] = True
    return dict(result, work=meter.work, peak=meter.peak), evidence
