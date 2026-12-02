"""Checked transports of local palettes and reversible peeling of private choices."""
from collections import deque


def edge_loads(choices, graph, denied, meter):
    """Bound how many local choices any single value of a neighbor can forbid."""
    n = len(choices)
    meter.reserve(8*n + 8)
    meter.visit('index_ternary_relations', 4*n)
    load = [{} for _ in graph]
    for u, neighbors in enumerate(graph):
        for v in neighbors:
            meter.visit('visit_palette_incidence', 2)
            if u >= v:
                continue
            meter.reserve(12)
            # Domains have size three. The two maxima are directional for
            # arbitrary restrictions, even though the conflict relation is symmetric.
            meter.visit('profile_ternary_edge', 55)
            rows, columns = [0]*3, [0]*3
            for i,c in enumerate(choices[u]):
                for j,d in enumerate(choices[v]):
                    if (c,d) in denied:
                        rows[i] += 1
                        columns[j] += 1
            load[u][v] = max(columns)
            load[v][u] = max(rows)
    return load


def peel(graph, load, meter):
    """Remove v if the remaining neighbors together can forbid at most two values."""
    n = len(graph)
    meter.reserve(8*n + 8)
    meter.visit('initialize_palette_load', 5*n+2*sum(map(len, graph)))
    total = [sum(row.values()) for row in load]
    pending = deque(v for v in range(n) if total[v] < 3)
    removed = []
    active = [True]*n
    while pending:
        v = pending.popleft()
        active[v] = False
        removed.append(v)
        meter.visit('remove_palette_vertex', 4+5*len(graph[v]))
        for u in graph[v]:
            if active[u]:
                before = total[u]
                total[u] -= load[u][v]
                if before >= 3 > total[u]:
                    pending.append(u)
    meter.visit('collect_palette_core', 2*n)
    return removed, [v for v in range(n) if active[v]]


def transport(choices, graph, denied, live, meter, info):
    """Try one consistent global naming and alternating labels per component."""
    n = len(graph)
    meter.reserve(16*n + 8)
    meter.visit('initialize_color_frames', 6*n)
    active = set(live)
    frame, side, finished = {}, {}, set()
    tree = cycles = 0

    def result(reason, model=None):
        info.update(transport=reason, tree_edges=tree, cycle_edges=cycles)
        return model

    for root in live:
        if root in frame:
            continue
        frame[root], side[root] = choices[root], 0
        pending = deque([root])
        while pending:
            u = pending.popleft()
            meter.visit('traverse_transport_component', 5+3*len(graph[u]))
            for v in graph[u]:
                if v not in active or v in finished:
                    continue
                # Construct just this map in the already aligned order at u.
                # All three rows and columns must participate exactly once.
                meter.visit('align_palette_edge', 42)
                pairs = [(c,d) for c in frame[u] for d in choices[v] if (c,d) in denied]
                if (len(pairs) != 3 or len({c for c,_ in pairs}) != 3
                        or len({d for _,d in pairs}) != 3):
                    return result('non-permutation')
                target = tuple(d for _,d in pairs)
                if v in frame:
                    cycles += 1
                    if frame[v] != target:
                        return result('inconsistent-cycle')
                    if side[u] == side[v]:
                        return result('odd-cycle')
                else:
                    tree += 1
                    frame[v], side[v] = target, 1-side[u]
                    pending.append(v)
            finished.add(u)
    meter.visit('choose_checkerboard_values', 4*len(live))
    return result('aligned', [frame[v][side[v]] for v in live])


def restore(choices, graph, denied, live, core_model, removed, meter, info):
    meter.reserve(3*len(graph)+6)
    meter.visit('initialize_core_witness', 2*len(graph)+3*len(live))
    model = [None]*len(graph)
    info.update(restore_trials=0, max_restored_neighbors=0)
    for v, c in zip(live, core_model):
        model[v] = c
    for v in reversed(removed):
        meter.visit('read_restored_neighbors', 3+3*len(graph[v]))
        neighbors = [model[u] for u in graph[v] if model[u] is not None]
        info['max_restored_neighbors'] = max(info['max_restored_neighbors'], len(neighbors))
        for c in choices[v]:
            meter.visit('extend_palette_witness', 2+3*len(neighbors))
            info['restore_trials'] += 1
            if all((c,d) not in denied for d in neighbors):
                model[v] = c
                break
        if model[v] is None:
            raise AssertionError('peeling bound failed to extend a core model')
    return model
