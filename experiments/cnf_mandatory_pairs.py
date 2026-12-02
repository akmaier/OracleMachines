"""Certify many mandatory edges of a row matching with one odd-component barrier."""
from . import cnf_rectangle_matching as matching


def parity_bridges(graph, barrier, required, meter):
    """Find edge deletions certified by this barrier in one undirected DFS."""
    n = len(graph)
    meter.reserve(22*n + 4*len(barrier) + 16)
    meter.visit('initialize_barrier_bridges', 8*n + 2*len(barrier))
    removed = set(barrier)
    depth, low, size = [-1]*n, [0]*n, [1]*n
    parent, cursor = [-1]*n, [0]*n
    odd, qualifying = 0, set()
    for root in range(n):
        if root in removed or depth[root] >= 0:
            continue
        depth[root] = low[root] = 0
        stack, bridges = [root], []
        while stack:
            v = stack[-1]
            if cursor[v] < len(graph[v]):
                u = graph[v][cursor[v]]
                cursor[v] += 1
                meter.visit('visit_barrier_incidence', 8)
                if u in removed or u == parent[v]:
                    continue
                if depth[u] < 0:
                    parent[u] = v
                    depth[u] = low[u] = depth[v]+1
                    stack.append(u)
                else:
                    low[v] = min(low[v], depth[u])
            else:
                stack.pop()
                p = parent[v]
                meter.visit('finish_barrier_vertex', 8)
                if p >= 0:
                    if low[v] > depth[p] and size[v] % 2:
                        bridges.append((min(v,p),max(v,p)))
                    size[p] += size[v]
                    low[p] = min(low[p],low[v])
        if size[root] % 2:
            odd += 1
        else:
            meter.visit('collect_odd_splits', 4*len(bridges))
            qualifying.update(bridges)
    # Only a bridge splitting an even component into two odd pieces raises q.
    if (n - max(0,odd+2-len(barrier)))//2 >= required:
        return set()
    return qualifying


def certified_pairs(graph, selected, meter, stats, *, reuse=True):
    required = len(selected)
    # Isolated rows affect neither a matching nor its odd-component bound.
    meter.visit('compact_matching_rows', 3*len(graph))
    active = [v for v, neighbors in enumerate(graph) if neighbors]
    n = len(active)
    edges = sum(len(graph[v]) for v in active)
    meter.reserve(58*n + 3*edges + 10*required + 16)
    meter.visit('translate_matching_rows', 6*n + 3*edges + 4*required)
    index = {v:i for i,v in enumerate(active)}
    compact = [[index[u] for u in graph[v]] for v in active]
    larger, barrier = matching.select_pairs(compact, required+1, meter)
    stats['mandatory_pairs'] = []
    if larger is not None:
        # Any single deletion leaves at least required edges of this matching.
        stats['larger_row_matching'] = True
        return []
    stats['deletion_barrier'] = [active[v] for v in barrier]
    start = meter.work
    forced = []
    if reuse:
        bridges = parity_bridges(compact, barrier, required, meter)
        meter.visit('test_mandatory_edges', 4*required)
        forced = [(a,b) for a,b in selected if (index[a],index[b]) in bridges]
    else:
        # Matched ablation. Recount the same barrier after each deletion.
        for a,b in selected:
            i,j = index[a],index[b]
            neighbors_i,neighbors_j = compact[i],compact[j]
            meter.visit('omit_matching_edge', 5 + 2*(len(neighbors_i)+len(neighbors_j)))
            compact[i] = [v for v in neighbors_i if v != j]
            compact[j] = [v for v in neighbors_j if v != i]
            bound = matching.matching_bound(compact, barrier, meter)
            compact[i],compact[j] = neighbors_i,neighbors_j
            if bound < required:
                forced.append((a,b))
    stats.update(mandatory_pairs=forced, deletion_work=meter.work-start)
    return forced
