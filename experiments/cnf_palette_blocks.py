"""Eliminate isolated four-vertex interiors through exact two-terminal relations."""
from collections import defaultdict
from itertools import permutations

SCHEMES = ('block-direct', 'block-reuse')
IDENTITY = (0, 1, 2)
# Six fixed ternary permutations, indexed by their nine-bit forbidden relation.
MATCHINGS = {sum(1 << (3*a+b) for a,b in enumerate(p)):p for p in permutations(IDENTITY)}
IDENTITY_MASK = sum(1 << (4*a) for a in range(3))


def discover(graph, meter, info):
    """Three degree-three twins and one private common neighbor certify the boundary."""
    twins = defaultdict(list)
    meter.reserve(19*len(graph)+8)
    for v, neighbors in enumerate(graph):
        meter.visit('index_block_neighborhood', 3)
        if len(neighbors) == 3:
            meter.visit('index_three_neighbors', 16)
            twins[tuple(sorted(neighbors))].append(v)
    private, terminals, blocks = set(), set(), []
    candidates = overlaps = ambiguous = 0
    for side, spokes in twins.items():
        meter.visit('recognize_block_boundary', 10)
        if len(spokes) != 3:
            continue
        centers = [u for u in side if len(graph[u]) == 3]
        if not centers:
            continue
        candidates += 1
        ambiguous += len(centers) > 1
        center = centers[0]
        pair = tuple(v for v in side if v != center)
        interior = (center,*spokes)
        meter.visit('check_block_overlap', 25)
        if (private.intersection(pair) or private.intersection(interior)
                or terminals.intersection(interior)):
            overlaps += 1
            continue
        private.update(interior)
        terminals.update(pair)
        blocks.append((*pair,*interior))
    info.update(blocks=len(blocks), block_candidates=candidates, ambiguous_centers=ambiguous,
                overlapping_candidates=overlaps)
    return blocks


def local_description(nodes, choices, denied, meter, reuse):
    """Normalize on a tree of perfect edges when available. Keep inverse maps for lifting."""
    domains = [choices[v] for v in nodes]
    edges = []
    for spoke in domains[3:]:
        masks = []
        for left in domains[:3]:
            meter.visit('read_block_edge', 32)
            masks.append(sum(1 << (3*a+b) for a,c in enumerate(left)
                             for b,d in enumerate(spoke) if (c,d) in denied))
        edges.append(tuple(masks))
    if not reuse:
        return nodes, domains, tuple(edges)
    return normalize(nodes, domains, edges, meter)


def normalize(nodes, domains, edges, meter):
    """Transport a local nine-mask description and preserve its witness coordinates."""
    meter.visit('find_block_frames', 42)
    pivot = next((i for i in range(3) if all(row[i] in MATCHINGS for row in edges)), None)
    anchor = next((j for j,row in enumerate(edges) if all(m in MATCHINGS for m in row)), None)
    if pivot is not None and anchor is not None:
        # The pivot names each spoke. The anchor spoke then names the other two vertices.
        frames = [MATCHINGS[row[pivot]] for row in edges]
        left_frames = [tuple(MATCHINGS[m].index(d) for d in frames[anchor]) for m in edges[anchor]]
        meter.visit('transport_block_frames', 52)
        domains = [tuple(cols[j] for j in frame) for cols,frame in zip(domains,left_frames+frames)]
        for j,row in enumerate(edges):
            normalized = []
            for i,(mask,frame) in enumerate(zip(row,left_frames)):
                if i == pivot or j == anchor:
                    meter.visit('reuse_aligned_tree_edge', 3)
                    normalized.append(IDENTITY_MASK)
                else:
                    meter.visit('normalize_block_edge', 35)
                    normalized.append(sum(1 << (3*a+b) for a,c in enumerate(frame)
                                          for b,d in enumerate(frames[j]) if mask & (1 << (3*c+d))))
            edges[j] = tuple(normalized)
    meter.visit('sort_block_spokes', 32)
    order = sorted(range(3),key=edges.__getitem__)
    nodes = (*nodes[:3],*(nodes[3+j] for j in order))
    domains = domains[:3]+[domains[3+j] for j in order]
    return nodes, domains, tuple(edges[j] for j in order)


def compile_table(edges, meter):
    """For each terminal pair, save one center/spoke extension, or None."""
    table = []
    for a in range(3):
        for b in range(3):
            selected = None
            for z in range(3):
                meter.visit('try_block_center', 4)
                spokes = []
                for x,y,c in edges:
                    meter.visit('intersect_spoke_choices', 9)
                    allowed = 7 & ~((x >> (3*a)) | (y >> (3*b)) | (c >> (3*z)))
                    if not allowed:
                        break
                    spokes.append((allowed & -allowed).bit_length()-1)
                if len(spokes) == 3:
                    selected = (z,*spokes)
                    break
            table.append(selected)
    return tuple(table)


def reduce_graph(choices, graph, denied, blocks, meter, info, cache):
    n = len(graph)
    meter.reserve(22*n+96)
    meter.visit('index_block_residual', 7*n+5*len(blocks))
    private = {v for block in blocks for v in block[2:]}
    live = [u for u in range(n) if u not in private]
    index = {u:i for i,u in enumerate(live)}
    neighbors, conflicts = [set() for _ in live], set()
    for i,u in enumerate(live):
        meter.visit('scan_surviving_neighbors', 3+3*len(graph[u]))
        for v in graph[u]:
            if v not in index or u >= v:
                continue
            j = index[v]
            meter.visit('copy_surviving_edge', 32)
            meter.reserve(8)
            neighbors[i].add(j)
            neighbors[j].add(i)
            for x in choices[u]:
                for y in choices[v]:
                    if (x,y) in denied:
                        meter.reserve(8)
                        conflicts.update(((x,y),(y,x)))
    reuse = cache is not None
    records = []
    builds = generation = framing = 0
    for block in blocks:
        start = meter.work
        nodes, domains, key = local_description(block, choices, denied, meter, reuse)
        if reuse:
            meter.visit('lookup_block_description', 24)
        framing += meter.work-start
        table = cache.get(key) if reuse else None
        if table is None:
            meter.reserve(72)
            start = meter.work
            table = compile_table(key, meter)
            generation += meter.work-start
            builds += 1
            if reuse:
                meter.reserve(32)
                cache[key] = table
        meter.reserve(42)
        records.append((nodes,domains,table))
        i,j = (index[v] for v in nodes[:2])
        meter.visit('intersect_terminal_relation', 48)
        for t,extension in enumerate(table):
            if extension is None:
                x,y = domains[0][t//3],domains[1][t%3]
                if (x,y) not in conflicts:
                    meter.reserve(8)
                    conflicts.update(((x,y),(y,x)))
                if j not in neighbors[i]:
                    meter.reserve(8)
                    neighbors[i].add(j)
                    neighbors[j].add(i)
    info.update(tables_built=builds, table_hits=len(blocks)-builds, table_work=generation,
                description_work=framing, residual_vertices=len(live),
                residual_edges=sum(map(len,neighbors))//2)
    meter.visit('emit_block_residual', 3*len(live))
    return live, [choices[v] for v in live], neighbors, conflicts, records


def restore(n, live, reduced, records, meter):
    meter.reserve(2*n+8)
    meter.visit('bind_terminal_assignment', 2*n+3*len(live))
    model = [None]*n
    for v,c in zip(live,reduced):
        model[v] = c
    lift_into(model, records, meter)
    return model


def lift_into(model, records, meter):
    for nodes,domains,table in records:
        a,b = (cols.index(model[v]) for v,cols in zip(nodes[:2],domains[:2]))
        meter.visit('lift_block_witness', 28)
        extension = table[3*a+b]
        if extension is None:
            raise AssertionError('unextendible terminal pair')
        for v,cols,c in zip(nodes[2:],domains[2:],extension):
            model[v] = cols[c]
