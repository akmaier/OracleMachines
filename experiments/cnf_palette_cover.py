"""Condition a small vertex cover, optionally retaining representative exterior constraints."""
from itertools import combinations, product


# Query policy. The projection bounds themselves hold for every cover size.
QUERY_LIMIT = 6
SCHEMES = ('cover-scan', 'cover-cubes', 'cover-rank', 'cover-mixed')


def find_cover(graph, meter):
    """Prune endpoints of a maximal matching; also try the smaller bipartite shores."""
    n = len(graph)
    meter.reserve(18*n + 16)
    meter.visit('initialize_cover_search', 6*n)
    matched = set()
    for u, peers in enumerate(graph):
        if u not in matched:
            meter.visit('scan_matching_neighbors', 2+3*len(peers))
            v = min((v for v in peers if v not in matched), default=None)
            if v is not None:
                matched.update((u,v))
    meter.visit('order_cover_endpoints', (4+n.bit_length())*len(matched))
    for u in sorted(matched, key=lambda v: (len(graph[v]),v)):
        meter.visit('prune_cover_endpoint', 2+len(graph[u]))
        if graph[u] <= matched:
            matched.remove(u)
    best = matched
    meter.visit('order_selected_cover', (2+n.bit_length())*len(matched))
    # In each bipartite component either shore covers its edges.
    sides, shore = {}, set()
    for root in range(n):
        if root in sides:
            continue
        sides[root] = 0
        parts, stack = [[root], []], [root]
        while stack:
            u = stack.pop()
            meter.visit('inspect_cover_bipartition', 4+4*len(graph[u]))
            for v in graph[u]:
                if v not in sides:
                    sides[v] = 1-sides[u]
                    parts[sides[v]].append(v)
                    stack.append(v)
                elif sides[v] == sides[u]:
                    return tuple(sorted(best))
        shore.update(min(parts, key=len))
    if len(shore) < len(best):
        best = shore
    return tuple(sorted(best))


def exterior_signature(v, cover_index, choices, graph, denied, meter, incomplete=None):
    """Three lists of cover values, one list blocking each exterior color."""
    degree = len(graph[v])
    meter.visit('read_exterior_relation', 8+(36+3*degree.bit_length())*degree)
    groups = [[], [], []]
    perfect = True
    for u in sorted(graph[v]):
        base = 3*cover_index[u]
        hits = [0,0,0]
        bijective = True
        for c, left in enumerate(choices[u]):
            count = 0
            for d, right in enumerate(choices[v]):
                if (left,right) in denied:
                    groups[d].append(base+c)
                    hits[d] += 1
                    count += 1
            if count != 1:
                bijective = False
        if not bijective or hits != [1,1,1]:
            perfect = False
            if incomplete is not None:
                incomplete.add(cover_index[u])
    return tuple(sorted(tuple(sorted(group)) for group in groups)), perfect


def mark_cubes(groups, seen, meter):
    """One blocker per exterior color. Conflicting cover requirements never co-occur."""
    added = False
    for triple in product(*groups):
        meter.visit('compose_exterior_blockers', 17)
        key = tuple(sorted(set(triple)))
        if len({code//3 for code in key}) == len(key) and key not in seen:
            meter.reserve(6+len(key))
            seen.add(key)
            added = True
    return added


def mark_equations(groups, basis, meter):
    """For a neighbor triple, the rainbow indicator is 1 + the three equalities in GF(2)."""
    added = False
    for triple in combinations(range(len(groups[0])), 3):
        row = 1
        for p,q in combinations(triple,2):
            for group in groups:
                i,a = divmod(group[p],3)
                j,b = divmod(group[q],3)
                bit = 1 + 9*(j*(j-1)//2+i) + 3*a+b
                meter.visit('form_palette_equality', 9+2*(1+bit//64))
                row |= 1 << bit
        while row:
            pivot = row.bit_length()-1
            words = 1+pivot//64
            meter.visit('reduce_palette_equation', 4+words)
            if pivot not in basis:
                meter.reserve(6+words)
                basis[pivot] = row
                added = True
                break
            row ^= basis[pivot]
    return added


def mark_mixed(groups, incomplete, seen, basis, meter):
    """Use parity on complete incidences and partition other blockers by first damaged color."""
    good, damaged = [[], [], []], [[], [], []]
    meter.visit('partition_palette_blockers', 12+5*sum(map(len,groups)))
    for color, group in enumerate(groups):
        for code in group:
            target = damaged if code//3 in incomplete else good
            target[color].append(code)
    added = mark_equations(good, basis, meter)
    for color in range(3):
        # Groups before the first damaged blocker must come from complete edges.
        factors = [*good[:color], damaged[color], *groups[color+1:]]
        if all(factors) and mark_cubes(factors, seen, meter):
            added = True
    return added


def representatives(cover, exterior, choices, graph, denied, meter, info, *, parity, split=False):
    """Retain a source vertex for every new obstruction or independent equation."""
    k = len(cover)
    meter.reserve(28*(k+1) + 4*((1+9*k*(k-1)//2+63)//64))
    meter.visit('index_exterior_cover', 3*k)
    index = {v:i for i,v in enumerate(cover)}
    kept, seen, basis, cache = [], set(), {}, set()
    hits = 0
    if split:
        meter.reserve(16*(k+1))
    for v in exterior:
        incomplete = set() if split else None
        if split:
            meter.visit('classify_palette_incidences', 2+3*len(graph[v]))
        groups, perfect = exterior_signature(v, index, choices, graph, denied, meter, incomplete)
        # Cache only signatures that contributed a representative. Dropping this
        # cache changes preprocessing cost but leaves the projection identical.
        size = sum(map(len,groups))
        meter.visit('compare_exterior_signature', 4+2*size)
        if groups in cache:
            hits += 1
            continue
        if parity and perfect:
            added = mark_equations(groups, basis, meter)
        elif split and len(graph[v])-len(incomplete) >= 3:
            added = mark_mixed(groups, incomplete, seen, basis, meter)
        else:
            added = mark_cubes(groups, seen, meter)
        if added:
            meter.reserve(16+size)
            kept.append(v)
            cache.add(groups)
    info.update(representatives=len(kept), forbidden_tuples=len(seen),
                equation_rank=len(basis), signature_hits=hits)
    return kept


def extend(model, vertices, choices, graph, denied, meter):
    """The complement of the cover is independent, so each choice extends separately."""
    for v in vertices:
        for c in choices[v]:
            meter.visit('check_exterior_choice', 2+3*len(graph[v]))
            if all((c,model[u]) not in denied for u in graph[v]):
                model[v] = c
                break
        else:
            return False
    return True


def decide(cover, choices, graph, denied, meter, info, policy, *, profile=False):
    start = meter.work
    n = len(graph)
    k = len(cover)
    meter.reserve(12*n + 4*k*k + 16)
    meter.visit('bind_verified_cover', 4*n + 3*k*k + 2*sum(map(len, graph)))
    inside = set(cover)
    exterior = [v for v in range(n) if v not in inside]
    if any(not graph[v] <= inside for v in exterior):
        raise ValueError('invalid-vertex-cover')
    internal = [(u,v) for u,v in combinations(cover,2) if v in graph[u]]
    bound = meter.work
    check = exterior
    if policy != 'cover-scan':
        check = representatives(cover, exterior, choices, graph, denied, meter, info,
                                parity=policy in ('cover-rank','cover-mixed'), split=policy=='cover-mixed')
    model = [None]*n
    info.update(cover_assignments=0, exterior=len(exterior))
    compiled = meter.work
    if profile:
        info.update(bind_work=bound-start, compile_work=compiled-bound, lift_omitted_work=0)
    for values in product(*(choices[v] for v in cover)):
        meter.visit('try_cover_assignment', 3+3*k+3*len(internal))
        info['cover_assignments'] += 1
        for v,c in zip(cover, values):
            model[v] = c
        if any((model[u],model[v]) in denied for u,v in internal):
            continue
        if extend(model, check, choices, graph, denied, meter):
            found = meter.work
            if len(check) != len(exterior):
                kept = set(check)
                meter.visit('locate_omitted_vertices', 2*(len(exterior)+len(check)))
                if not extend(model, (v for v in exterior if v not in kept), choices, graph, denied, meter):
                    raise AssertionError('representative cover model failed to lift')
            if profile:
                info.update(query_work=found-compiled, lift_omitted_work=meter.work-found)
            return model
    if profile:
        info['query_work'] = meter.work-compiled
    return None
