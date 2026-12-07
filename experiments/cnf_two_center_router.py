"""Checked selector decisions from exact two-center interfaces or one-bit graph bounds."""
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations

from experiments.cnf_selector_projection import binary_twins, lift_model, physical_normalize, replay_step, selector_route
from experiments.verify_partial_plan_models import checked_model


def bipartition(graph):
    """Color each nonisolated component, rejecting a loop or odd cycle."""
    color = {}
    for start in sorted(graph):
        if start in color or not graph[start]:
            continue
        color[start] = False
        stack = [start]
        while stack:
            v = stack.pop()
            for u in graph[v]:
                if u not in color:
                    color[u] = not color[v]
                    stack.append(u)
                elif color[u] == color[v]:
                    return None
    return {v for v in color if not color[v]}, {v for v in color if color[v]}


def two_rectangles(graph):
    """Find a two-biclique cover of a bipartite conflict graph; reject odd cycles."""
    sides = bipartition(graph)
    if sides is None:
        return None
    left, _ = sides
    types = sorted({frozenset(graph[v]) for v in left}, key=lambda t: (len(t), sorted(t)))
    # A row sees one right side, the other, or their union.
    if len(types) > 2:
        if len(types) != 3 or types[0] | types[1] != types[2]:
            return None
        types.pop()
    return [(sorted(v for v in left if t <= graph[v]), sorted(t)) for t in types]


def one_bit_bounds(graph):
    """Add every cross edge for the strong graph. Keep universal ports for the weak graph."""
    sides = bipartition(graph)
    if sides is None:
        return None
    left, right = sides
    inner_left = sorted(v for v in left if len(graph[v]) == len(right))
    inner_right = sorted(v for v in right if len(graph[v]) == len(left))
    inner = (inner_left, inner_right) if inner_left and inner_right else ([], [])
    return [(sorted(left), sorted(right)), inner]


def preferred_template(classes, full, work, *, supports=None):
    """Choose the unique most frequent demand/complement pair on the eligible supports."""
    if supports is None:
        supports = {full}
    scores = defaultdict(int)
    witness = {}
    for (pos, neg), members in classes.items():
        support = pos | neg
        if support in supports:
            pair = (support, min(pos, neg))
            scores[pair] += len(members)
            label = min(members)
            witness[pair] = min(label, witness.get(pair, label))
    work['template_pairs'] += len(scores)
    if not scores:
        work['template_no_full_demand'] += 1
        return None
    best = max(scores.values())
    winners = [pair for pair in scores if scores[pair] == best]
    if len(winners) != 1:
        work['template_ties'] += 1
        return None
    return witness[winners[0]]


def misses_both(bits, template):
    pos, neg = bits
    plus, minus = template
    clashes = (pos & minus) | (neg & plus)
    clashes_with_complement = (pos & plus) | (neg & minus)
    return bool(clashes and clashes_with_complement)


def covering_supports(classes, work):
    """An observed support must intersect the witness mask of every actual conflict."""
    clashes = set()
    for (p, n), (q, m) in combinations(classes, 2):
        witnesses = (p & m) | (n & q)
        if witnesses:
            clashes.add(witnesses)
    work['cover_type_pairs'] += len(classes)*(len(classes)-1)//2
    work['cover_distinct_masks'] += len(clashes)
    supports = {p | n for p, n in classes}
    work['cover_candidate_supports'] += len(supports)
    # Charge the full product as an upper bound even when a support fails early.
    work['cover_mask_test_bound'] += len(supports)*len(clashes)
    return {s for s in supports if all(s & witnesses for witnesses in clashes)}


def complete_template(classes, anchor, size, work):
    """Extend a nonempty observed anchor while retaining every type that fits either orientation."""
    graph = [[] for _ in range(size)]
    for pos, neg in classes:
        if misses_both((pos, neg), anchor):
            continue
        support = pos | neg
        first = support & -support
        first_index = first.bit_length() - 1
        rest = support ^ first
        while rest:
            bit = rest & -rest
            rest ^= bit
            index = bit.bit_length() - 1
            opposite = bool(pos & first) != bool(pos & bit)
            graph[first_index].append((index, opposite))
            graph[index].append((first_index, opposite))
            work['completion_equations'] += 1

    positive, negative = anchor
    values = [None] * size
    # Visit a pinned coordinate first. The anchor's own star reaches all other pins.
    anchor_support = positive | negative
    pinned = (anchor_support & -anchor_support).bit_length() - 1
    for start in (pinned, *range(size)):
        if values[start] is not None:
            continue
        values[start] = bool(positive & (1 << start))
        stack = [start]
        while stack:
            v = stack.pop()
            for other, opposite in graph[v]:
                work['completion_edge_visits'] += 1
                target = values[v] ^ opposite
                if values[other] is None:
                    values[other] = target
                    stack.append(other)
                elif values[other] != target:
                    work['completion_contradictions'] += 1
                    return None
    return sum(1 << v for v, value in enumerate(values) if value)


# ---------------------------------------------------------------------------
# Opt-in cycle repair (cycle_repair=True). Purely additive: every default and
# earlier mode follows the unchanged code paths above and below.

def _repair_literals(mask_pair, ids):
    pos, neg = mask_pair
    return sorted([v for j, v in enumerate(ids) if pos >> j & 1] +
                  [-v for j, v in enumerate(ids) if neg >> j & 1], key=abs)


def _repair_masks(literals, ids):
    index = {v: j for j, v in enumerate(ids)}
    if any(abs(l) not in index for l in literals):
        raise ValueError('Repair literal outside the group')
    return (sum(1 << index[l] for l in literals if l > 0),
            sum(1 << index[-l] for l in literals if l < 0))


def _parity_adjacency(classes, anchor, size, skip):
    """Labelled parity edges: anchor pins via a root vertex, then type stars."""
    root = size
    adj = [[] for _ in range(size + 1)]
    positive, negative = anchor
    for j in range(size):
        if (positive | negative) >> j & 1:
            edge = (root, j, bool(positive >> j & 1), None)
            adj[root].append((j, edge))
            adj[j].append((root, edge))
    for key in classes:
        pos, neg = key
        if misses_both(key, anchor) or key in skip:
            continue
        support = pos | neg
        first = (support & -support).bit_length() - 1
        rest = support ^ (1 << first)
        while rest:
            bit = rest & -rest
            rest ^= bit
            j = bit.bit_length() - 1
            edge = (first, j, bool(pos >> first & 1) != bool(pos >> j & 1), key)
            adj[first].append((j, edge))
            adj[j].append((first, edge))
    return adj


def _solve_parity(adj, size, work):
    values, parent = [None] * (size + 1), [None] * (size + 1)
    for start in (size, *range(size)):
        if values[start] is not None:
            continue
        values[start] = False
        stack = [start]
        while stack:
            v = stack.pop()
            for other, edge in adj[v]:
                work['repair_edge_visits'] += 1
                target = values[v] ^ edge[2]
                if values[other] is None:
                    values[other], parent[other] = target, (v, edge)
                    stack.append(other)
                elif values[other] != target:
                    def path(x):
                        out = []
                        while parent[x] is not None:
                            x, e = parent[x][0], parent[x][1]
                            out.append((x, e))
                        return out
                    up_v, up_o = path(v), path(other)
                    seen = {v} | {x for x, _ in up_v}
                    lca = other if other in seen else next(x for x, _ in up_o if x in seen)
                    walk = []
                    x = v
                    while x != lca:
                        x, e = parent[x][0], parent[x][1]
                        walk.append(e)
                    tail = []
                    x = other
                    while x != lca:
                        x, e = parent[x][0], parent[x][1]
                        tail.append(e)
                    return None, walk + tail[::-1] + [edge]
    return values, None


def repair_template(classes, anchor, size, ids, work):
    """Iterated one-type repair on contradictory walks, then reverse-delete.

    Returns (positive mask, steps) or None. Each step records the set-aside
    type and its odd closed walk in source literals (0 denotes the root).
    """
    anchor_key = tuple(anchor)
    node = lambda x: 0 if x == size else ids[x]
    skip, steps = [], []
    while True:
        values, walk = _solve_parity(_parity_adjacency(classes, anchor, size, set(skip)), size, work)
        if values is not None:
            break
        work['completion_contradictions'] += 1
        labels = []
        for edge in walk:
            if edge[3] is not None and edge[3] != anchor_key and edge[3] not in labels:
                labels.append(edge[3])
        if not labels or len(skip) >= len(classes):
            work['repair_declines'] += 1
            return None
        labels.sort(key=lambda t: (len(classes[t]), _repair_literals(t, ids)))
        work['repair_candidates_tried'] += 1
        skip.append(labels[0])
        steps.append(dict(set_aside=_repair_literals(labels[0], ids),
                          cycle=[[node(u), node(v), o, 'anchor' if t is None else _repair_literals(t, ids)]
                                 for u, v, o, t in walk]))
    for k in range(len(skip) - 1, -1, -1):
        work['repair_readmission_tests'] += 1
        trial, _ = _solve_parity(_parity_adjacency(classes, anchor, size, set(skip[:k] + skip[k + 1:])), size, work)
        if trial is not None:
            skip.pop(k)
            steps.pop(k)
            values = trial
    positive = sum(1 << j for j in range(size) if values[j])
    full = (1 << size) - 1
    if any(not misses_both(t, (positive, full ^ positive)) for t in skip):
        work['repair_declines'] += 1
        return None
    work['repair_set_asides'] += len(skip)
    return positive, steps or None


def _check_repair_walk(step, ids, retained_types, anchor, work):
    """Odd closed walk generated by retained types or anchor pins, set-aside on an odd component."""
    edges = step['cycle']
    if not isinstance(edges, list) or not edges:
        raise ValueError('Empty repair walk')
    index = {v: j for j, v in enumerate(ids)}
    degree, parent, labels = {}, {}, []

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for u, v, o, label in edges:
        work['repair_replay_edges'] += 1
        degree[u] = degree.get(u, 0) + 1
        degree[v] = degree.get(v, 0) + 1
        parent[find(u)] = find(v)
        if label == 'anchor':
            j = index.get(v)
            if u != 0 or j is None or not ((anchor[0] | anchor[1]) >> j & 1) or o != bool(anchor[0] >> j & 1):
                raise ValueError('Invalid anchor pin in repair walk')
            labels.append(None)
            continue
        key = _repair_masks(label, ids)
        if key not in retained_types or misses_both(key, anchor) or u not in index or v not in index:
            raise ValueError('Repair walk edge from a type that is not retained')
        support = key[0] | key[1]
        ju, jv = index[u], index[v]
        if not (support >> ju & 1 and support >> jv & 1) or o != (bool(key[0] >> ju & 1) != bool(key[0] >> jv & 1)):
            raise ValueError('Repair walk edge not generated by its type')
        labels.append(key)
    if any(d % 2 for d in degree.values()):
        raise ValueError('Repair walk is not closed')
    parity = {}
    for u, v, o, label in edges:
        r = find(u)
        parity[r] = parity.get(r, False) ^ bool(o)
    aside = _repair_masks(step['set_aside'], ids)
    if not any(parity[find(u)] for (u, v, o, label), key in zip(edges, labels) if key == aside):
        raise ValueError('Set-aside type is not on an odd component of its walk')
    return aside


def check_repaired_completion(signed, ids, local, port, steps, work):
    """Replay the repair steps in order; return the set-aside demand types."""
    if steps is not None and not isinstance(steps, list):
        raise ValueError('Malformed repair record')
    literals = set(signed) if isinstance(signed, (tuple, list)) else set()
    positive = sum(1 << j for j, v in enumerate(ids) if v in literals)
    full = (1 << len(ids)) - 1
    anchor = tuple(local[port])
    observed = {tuple(bits) for bits in local.values()}
    removed = []
    for step in steps or []:
        if not isinstance(step, dict) or set(step) != {'set_aside', 'cycle'}:
            raise ValueError('Malformed repair step')
        aside = _repair_masks(step['set_aside'], ids)
        if aside not in observed or aside in removed:
            raise ValueError('Set-aside type is not observed or repeated')
        if misses_both(aside, anchor) or not misses_both(aside, (positive, full ^ positive)):
            raise ValueError('Set-aside type must fit the anchor and miss the completion')
        _check_repair_walk(step, ids, observed - set(removed), anchor, work)
        removed.append(aside)
    check_completion(signed, ids, {s: b for s, b in local.items() if tuple(b) not in removed}, port, work)
    return set(removed)


def bounds_from_demands(ids, ports, work, *, excluded=None, templates=None, covered=False, completions=None,
                        repairs=None):
    """Color the conflict graph of distinct demand types, then expand its two rectangles."""
    masks = {}
    for j, v in enumerate(ids):
        for side, literal in enumerate((v, -v)):
            for s in ports[literal]:
                masks.setdefault(s, [0, 0])[side] |= 1 << j
    classes = defaultdict(list)
    for s, (pos, neg) in masks.items():
        if pos & neg:
            return None
        classes[pos, neg].append(s)
    # Equal consistent demands cannot clash and have the same neighbors.
    by_label = {min(members): members for members in classes.values()}
    graph = {label: set() for label in by_label}
    work['bound_demand_types'] += len(graph)
    work['bound_peak_group_types'] = max(work['bound_peak_group_types'], len(graph))
    work['bound_type_pairs'] += len(graph)*(len(graph)-1)//2
    work['bound_uncompressed_port_pairs'] += len(masks)*(len(masks)-1)//2
    for a, b in combinations(graph, 2):
        pos, neg = masks[a]
        plus, minus = masks[b]
        if pos & minus or neg & plus:
            graph[a].add(b)
            graph[b].add(a)
    edges = sum(map(len, graph.values()))//2
    work['bound_type_edges'] += edges
    work['bound_peak_group_edges'] = max(work['bound_peak_group_edges'], edges)
    rects = one_bit_bounds(graph)
    if templates is not None:
        port = None
        assignment = None
        steps = None
        if rects is None:
            full = (1 << len(ids)) - 1
            supports = {full}
            if completions is not None:
                supports = {p | n for p, n in classes}
            elif covered and all((p | n) != full for p, n in classes):
                supports = covering_supports(classes, work)
                if not supports:
                    work['cover_no_support'] += 1
                    return None
            port = preferred_template(classes, full, work, supports=supports)
            if port is None:
                return None
            template = masks[port]
            if completions is not None:
                if repairs is not None:
                    found = repair_template(classes, template, len(ids), ids, work)
                    if found is None:
                        return None
                    positive, steps = found
                else:
                    positive = complete_template(classes, template, len(ids), work)
                if positive is None:
                    return None
                assignment = sorted((v if positive & (1 << j) else -v for j, v in enumerate(ids)), key=abs)
                work['completed_coordinates'] += len(ids) - (template[0] | template[1]).bit_count()
                template = positive, full ^ positive
            elif supports != {full}:
                work['covered_groups'] += 1
                work['covered_omitted_coordinates'] += len(ids) - (masks[port][0] | masks[port][1]).bit_count()
            outside = {v for v in graph if misses_both(masks[v], template)}
            work['template_types_checked'] += len(graph)
            work['template_types_excluded'] += len(outside)
            work['template_graph_entries_scanned'] += len(graph) + 2 * edges
            residual = {v: graph[v] - outside for v in graph if v not in outside}
            rects = one_bit_bounds(residual)
            for v in outside:
                excluded.extend(by_label[v])
                work['excluded_ports'] += len(by_label[v])
            work['template_groups'] += 1
        templates.append(port)
        if completions is not None:
            completions.append(assignment)
        if repairs is not None:
            repairs.append(steps)
    elif rects is None and excluded is not None:
        # Try one entire demand type at a time. Prefer disabling fewer ports.
        for label in sorted(graph, key=lambda t: (len(by_label[t]), t)):
            work['repair_candidates'] += 1
            # Charge a full directed adjacency scan even if coloring exits early.
            work['repair_graph_entries_scanned'] += len(graph) + 2 * edges
            residual = {v: graph[v] - {label} for v in graph if v != label}
            rects = one_bit_bounds(residual)
            if rects is not None:
                excluded.extend(by_label[label])
                work['repaired_groups'] += 1
                work['excluded_ports'] += len(by_label[label])
                break
    if rects is None:
        return None
    return [(sorted(s for t in left for s in by_label[t]), sorted(s for t in right for s in by_label[t]))
            for left, right in rects]


def discover(cnf, work, *, bounds=False, repair=False, templates=False, covered=False, completion=False,
             cycle_repair=False):
    """Read an entire layer of disjoint full-scope tables and private binary targets."""
    completion = completion or cycle_repair
    templates = templates or covered or completion
    bounds = bounds or repair or templates
    excluded = [] if repair or templates else None
    witnesses = [] if templates else None
    completions = [] if completion else None
    repairs = [] if cycle_repair else None
    scopes = defaultdict(list)
    owner = {}
    work['layer_scan_literals'] += sum(map(len, cnf))
    for c in cnf:
        if len(c) < 2:
            return None
        if len(c) > 2:
            scope = tuple(sorted(abs(l) for l in c))
            for v in scope:
                if owner.setdefault(v, scope) != scope:
                    return None
            scopes[scope].append(c)
    if not scopes:
        return None

    ports = defaultdict(list)
    orientation = {}
    for c in cnf:
        if len(c) != 2:
            continue
        a, t = c
        if abs(a) not in owner:
            a, t = t, a
        if abs(a) not in owner or abs(t) in owner or orientation.setdefault(abs(a), -a) != -a:
            return None
        ports[t].append(-a)
    if orientation.keys() != owner.keys():
        return None
    blocks = []
    for scope, rows in scopes.items():
        enabled = [orientation[v] for v in scope]
        enabled_set = set(enabled)
        forbidden = {sum(l not in enabled_set for l in row) for row in rows}
        if 0 in forbidden and 1 in forbidden:
            return None
        blocks.append((0 in forbidden, enabled))

    incident = defaultdict(set)
    for t, enablers in ports.items():
        for s in enablers:
            incident[s].add(abs(t))
    groups = []
    visited = set()
    for root in sorted({abs(t) for t in ports}):
        if root in visited:
            continue
        stack = [root]
        visited.add(root)
        ids = []
        graph = defaultdict(set)
        while stack:
            v = stack.pop()
            ids.append(v)
            pos, neg = ports[v], ports[-v]
            if not bounds:
                work['conflict_pair_visits'] += len(pos)*len(neg)
                for s in pos:
                    graph[s].update(neg)
                for s in neg:
                    graph[s].update(pos)
            for s in (*pos, *neg):
                for neighbor in incident.pop(s, ()):
                    if neighbor not in visited:
                        visited.add(neighbor)
                        stack.append(neighbor)
        if bounds:
            rectangles = bounds_from_demands(ids, ports, work, excluded=excluded, templates=witnesses,
                                             covered=covered, completions=completions, repairs=repairs)
        else:
            work['distinct_conflict_edges'] += sum(map(len, graph.values())) // 2
            rectangles = two_rectangles(graph)
        if rectangles is None:
            work['cover_declines'] += 1
            return None
        groups.append((sorted(ids), rectangles))
    cert = {'groups': groups, 'blocks': blocks}
    if repair or templates:
        cert['mode'] = 'complementary_bounds' if templates else 'one_type_repair'
        cert['excluded_ports'] = sorted(excluded)
        if templates:
            cert['template_ports'] = witnesses
            if covered:
                cert['mode'] = 'covered_templates'
            if completion:
                cert['mode'] = 'completed_templates'
                cert['completed_assignments'] = completions
            if cycle_repair:
                cert['mode'] = 'repaired_templates'
                cert['cycle_repairs'] = repairs
    elif bounds:
        cert['mode'] = 'one_bit_bounds'
    return cert


@dataclass
class Layer:
    certificate: dict
    demands: dict
    terms: dict
    strong: tuple
    weak: tuple


def checked_bounds(ids, rectangles, local, work):
    """Verify inner edges are real and every original clash is in the outer graph."""
    (left, right), (inner_left, inner_right) = rectangles
    for a, b in rectangles:
        if (len(set(a)) != len(a) or len(set(b)) != len(b) or set(a) & set(b)
                or bool(a) != bool(b) or any(type(s) is not int or s not in local for s in (*a, *b))):
            raise ValueError('Invalid bound endpoints')
    if not set(inner_left) <= set(left) or not set(inner_right) <= set(right):
        raise ValueError('Inner ports are outside their proposed sides')
    # Each outer side together with the isolates must have consistent demands.
    # This proves the supergraph inclusion, including every singleton, in two scans.
    isolated = local.keys() - set(left) - set(right)
    for subset in (set(left) | isolated, set(right) | isolated):
        pos = neg = 0
        for s in subset:
            p, n = local[s]
            pos |= p
            neg |= n
        if pos & neg:
            raise ValueError('Outer bound omits a conflict')
        work['outer_checked_ports'] += len(subset)
    left_types = {tuple(local[s]) for s in inner_left}
    right_types = {tuple(local[s]) for s in inner_right}
    for p, n in left_types:
        for plus, minus in right_types:
            if not (p & minus or n & plus):
                raise ValueError('Inner bound invents a conflict')
    work['inner_checked_type_pairs'] += len(left_types) * len(right_types)
    work['inner_certified_port_pairs'] += len(inner_left) * len(inner_right)
    work['bound_groups'] += 1
    work['bound_port_entries'] += sum(len(side) for rect in rectangles for side in rect)
    outer = dict.fromkeys(left, ids[0]) | dict.fromkeys(right, -ids[0])
    return outer, set(inner_left) | set(inner_right)


def check_completion(signed, ids, local, port, work):
    """Verify a total source assignment directly against the anchor and original demand types."""
    if (not isinstance(signed, (tuple, list)) or len(signed) != len(ids)
            or any(type(v) is not int for v in signed) or {abs(v) for v in signed} != set(ids)):
        raise ValueError('Completion must cover the original private variables')
    literals = set(signed)
    positive = sum(1 << j for j, v in enumerate(ids) if v in literals)
    negative = ((1 << len(ids)) - 1) ^ positive
    p, n = local[port]
    if (p & negative) or (n & positive):
        raise ValueError('Completion disagrees with the anchor')
    for bits in set(map(tuple, local.values())):
        work['completion_replay_types'] += 1
        if bits[0] & bits[1] or misses_both(bits, (positive, negative)) != misses_both(bits, (p, n)):
            raise ValueError('Completion changes a source demand type')


def replay(cnf, cert, work, *, bounds=False, repair=False, templates=False, covered=False, completion=False,
           cycle_repair=False):
    """Check a certificate against a physically normalized CNF."""
    completion = completion or cycle_repair
    if not cert['blocks'] or not cert['groups']:
        raise ValueError('Missing selector tables or private variables')
    mode = 'one_type_repair' if repair else 'one_bit_bounds' if bounds else None
    templates = templates or covered or completion
    if templates:
        mode = 'covered_templates' if covered else 'complementary_bounds'
    if completion:
        mode = 'completed_templates'
    if cycle_repair:
        mode = 'repaired_templates'
    bounds = bounds or repair or templates
    if (cert.get('mode') != mode or ('excluded_ports' in cert) != (repair or templates)
            or ('template_ports' in cert) != templates or ('completed_assignments' in cert) != completion
            or ('cycle_repairs' in cert) != cycle_repair):
        raise ValueError('Wrong layer certificate mode')
    if templates:
        witnesses = cert['template_ports']
        if not isinstance(witnesses, (list, tuple)) or len(witnesses) != len(cert['groups']):
            raise ValueError('Missing group template')
    if completion:
        assignments = cert['completed_assignments']
        if not isinstance(assignments, (list, tuple)) or len(assignments) != len(witnesses):
            raise ValueError('Missing group completion')
    if cycle_repair and (not isinstance(cert['cycle_repairs'], (list, tuple)) or len(cert['cycle_repairs']) != len(witnesses)):
        raise ValueError('Missing group repair record')
    scopes = {}
    tables = []
    scopes_by_var = {}
    for i, (active, enabled) in enumerate(cert['blocks']):
        zero = frozenset(enabled)
        if type(active) is not bool or len(zero) < 3 or len(zero) != len(enabled):
            raise ValueError('Invalid table')
        for s in enabled:
            if type(s) is not int or not s or abs(s) in scopes_by_var:
                raise ValueError('Repeated or invalid selector')
            scopes_by_var[abs(s)] = i
        scopes[i] = zero
        tables.append(set())
    membership = {}
    for i, (ids, rectangles) in enumerate(cert['groups']):
        valid_count = len(rectangles) == 2 if bounds else len(rectangles) <= min(2, len(ids))
        if not ids or not valid_count:
            raise ValueError('Invalid center count')
        for j, v in enumerate(ids):
            if type(v) is not int or v <= 0 or v in scopes_by_var or v in membership:
                raise ValueError('Invalid private variable')
            membership[v] = (i, j)

    demands = defaultdict(list)
    masks = [dict() for _ in cert['groups']]
    group_of = {}
    seen = set()
    work['replay_input_literals'] += sum(map(len, cnf))
    for c in cnf:
        if len(c) == 2:
            a, t = c
            if abs(a) not in scopes_by_var:
                a, t = t, a
            if abs(a) not in scopes_by_var or abs(t) not in membership:
                raise ValueError('Unrecorded link endpoint')
            s = -a
            group, j = membership[abs(t)]
            if s not in scopes[scopes_by_var[abs(s)]] or group_of.setdefault(s, group) != group:
                raise ValueError('Inconsistent enabling literal or group')
            demands[s].append(t)
            masks[group].setdefault(s, [0, 0])[int(t < 0)] |= 1 << j
            seen.add(abs(t))
        else:
            if not c or abs(c[0]) not in scopes_by_var:
                raise ValueError('Unrecorded clause')
            i = scopes_by_var[abs(c[0])]
            if len(c) != len(scopes[i]) or any(scopes_by_var.get(abs(l)) != i for l in c):
                raise ValueError('Partial or coupled table')
            tables[i].add(frozenset(c))
    if seen != membership.keys() or len(demands) != len(scopes_by_var):
        raise ValueError('Absent private bit or selector link')

    excluded = set(cert.get('excluded_ports', ()))
    if repair or templates:
        if (len(excluded) != len(cert['excluded_ports'])
                or any(type(s) is not int or s not in demands for s in excluded)):
            raise ValueError('Invalid excluded ports')
    terms = {s: [] for s in demands}
    diagonal = {}
    retained = set()
    for index, ((ids, rectangles), local) in enumerate(zip(cert['groups'], masks)):
        if bounds:
            available = local
            if templates:
                port = witnesses[index]
                outside = set()
                if cycle_repair and port is None and cert['cycle_repairs'][index] is not None:
                    raise ValueError('Repair record without a template port')
                if completion and (assignments[index] is None) != (port is None):
                    raise ValueError('Completion requires a template port')
                if port is not None:
                    if type(port) is not int or port not in local:
                        raise ValueError('Invalid template port')
                    p, n = local[port]
                    support = p | n
                    if p & n:
                        raise ValueError('Inconsistent template demand')
                    aside = set()
                    if cycle_repair:
                        aside = check_repaired_completion(assignments[index], ids, local, port,
                                                          cert['cycle_repairs'][index], work)
                    elif completion:
                        check_completion(assignments[index], ids, local, port, work)
                    elif support != (1 << len(ids)) - 1:
                        if not covered:
                            raise ValueError('Template port must specify a consistent full assignment')
                        types = set(map(tuple, local.values()))
                        if any(a & b for a, b in types):
                            raise ValueError('Inconsistent private demand')
                        work['cover_replay_type_pairs'] += len(types)*(len(types)-1)//2
                        for (a, b), (c, d) in combinations(types, 2):
                            clash = (a & d) | (b & c)
                            if clash and not (clash & support):
                                raise ValueError('Template support hides a source conflict')
                    outside = {s for s, bits in local.items() if misses_both(bits, (p, n)) or tuple(bits) in aside}
                    work['template_replay_ports'] += len(local)
                if outside != local.keys() & excluded:
                    raise ValueError('Excluded ports disagree with source template')
                if outside:
                    available = {s: bits for s, bits in local.items() if s not in outside}
            elif repair and any(s in excluded for s in local):
                types = {tuple(bits) for s, bits in local.items() if s in excluded}
                if (len(types) != 1 or any(p & n for p, n in types)
                        or any((tuple(bits) in types) != (s in excluded) for s, bits in local.items())):
                    raise ValueError('Exclusion must contain exactly one complete demand type')
                available = {s: bits for s, bits in local.items() if s not in excluded}
            outer, inner = checked_bounds(ids, rectangles, available, work)
            for s in local:
                diagonal[s] = outer.get(s, 0)
                if s in outer:
                    terms[s].append(outer[s])
            retained.update(inner)
            continue
        for j, (left, right) in enumerate(rectangles):
            pos, neg = set(left), set(right)
            if (not pos or not neg or len(pos) != len(left) or len(neg) != len(right)
                    or pos & neg or not (pos | neg) <= local.keys()
                    or any(type(s) is not int for s in (*left, *right))):
                raise ValueError('Invalid rectangle')
            for s in pos:
                terms[s].append(ids[j])
            for s in neg:
                terms[s].append(-ids[j])
        for s, (pos, neg) in local.items():
            signs = {t > 0 for t in terms[s]}
            if pos & neg or len(signs) > 1:
                raise ValueError('Inconsistent singleton or unoriented cover')
            diagonal[s] = (ids[0] if True in signs else -ids[0]) if signs else 0
            if diagonal[s] in terms[s]:
                retained.add(s)
        work['checked_port_pairs'] += len(local)*(len(local)-1)//2
        for (s, (pos, neg)), (q, (plus, minus)) in combinations(local.items(), 2):
            clash = bool(pos & minus or neg & plus)
            if clash != any(-t in terms[q] for t in terms[s]):
                raise ValueError('Cover changes a possible pair')
        work['checked_rectangles'] += len(rectangles)
        work['two_center_groups'] += int(len(rectangles) == 2)

    strong, weak = [], []
    for i, (active, enabled) in enumerate(cert['blocks']):
        zero, table = scopes[i], tables[i]
        if not table or active != (zero in table):
            raise ValueError('Wrong all-disabled row')
        if not active:
            continue
        work['singleton_check_literals'] += len(zero)**2
        if any(((zero - {s}) | {-s}) in table for s in enabled):
            raise ValueError('Forbidden singleton row')
        # Excluded ports are forbidden in the strong lane and free in the weak lane.
        eligible = [s for s in enabled if s not in excluded] if excluded else enabled
        if all(diagonal[s] for s in eligible):
            clause = tuple(diagonal[s] for s in eligible)
            strong.append(clause)
            if all(s in retained for s in enabled):
                weak.append(clause)
    work['layer_recipe_entries'] += sum(len(v) for v in demands.values()) + sum(map(len, terms.values())) + len(diagonal)
    return Layer(cert, demands, terms, physical_normalize(strong, work), physical_normalize(weak, work))


def lift(layer, bits, work):
    """Choose one enabled port per required table and satisfy its original demands."""
    original = {}
    for ids, _ in layer.certificate['groups']:
        original.update(dict.fromkeys(ids, False))
    forced = {}
    excluded = set(layer.certificate.get('excluded_ports', ()))
    for active, enablers in layer.certificate['blocks']:
        chosen = None
        if active:
            chosen = next((s for s in enablers if s not in excluded and
                           all(bits.get(abs(t), False) == (t > 0) for t in layer.terms[s])), None)
            if chosen is None:
                raise ValueError('No feasible singleton')
            for t in layer.demands[chosen]:
                if forced.setdefault(abs(t), t > 0) != (t > 0):
                    raise ValueError('Inconsistent restored bit')
            work['lift_demands'] += len(layer.demands[chosen])
        for s in enablers:
            original[abs(s)] = (s == chosen) == (s > 0)
    original.update(forced)
    return original


def dominance_template_route(raw, work):
    """Run the previously checked dominance-first composition and retain the template portfolio."""
    raw = tuple(map(tuple, raw))
    root = physical_normalize(raw, work)
    reduction = binary_twins(root, work)
    if reduction is not None:
        kernel, step = reduction
        if replay_step(root, step, work) != kernel:
            raise ValueError('Dominance replay changes the proposed kernel')
        answer, model = layer_route(kernel, work, templates=True)
        if answer is not None:
            return answer, lift_model(raw, model, [step], work) if answer else None
    return layer_route(raw, work, templates=True)


def layer_route(raw, work, *, bounds=False, repair=False, templates=False, covered=False, completion=False,
                cycle_repair=False):
    """Follow two monotone decision paths per mode; preserve earlier decisions on a miss."""
    raw = tuple(map(tuple, raw))
    root = physical_normalize(raw, work)
    completion = completion or cycle_repair
    templates = templates or covered or completion
    bounds = bounds or repair or templates
    options = dict(bounds=bounds, repair=repair, templates=templates, covered=covered, completion=completion,
                   cycle_repair=cycle_repair)

    def previous():
        if cycle_repair:
            return layer_route(raw, work, completion=True)
        if completion:
            return layer_route(raw, work, covered=True)
        if covered:
            return dominance_template_route(raw, work)
        if templates:
            return layer_route(raw, work, repair=True)
        if repair:
            return layer_route(raw, work, bounds=True)
        if bounds:
            return layer_route(raw, work)
        return selector_route(raw, work, conflicts=True)

    cert = discover(root, work, **options)
    if cert is None:
        return previous()
    first = replay(root, cert, work, **options)
    for direction in ('strong', 'weak'):
        layer = first
        trace = []
        exact = True
        while True:
            trace.append(layer)
            exact &= layer.strong == layer.weak
            cnf = getattr(layer, direction)
            work[direction + '_layers'] += 1
            if bounds:
                work['bound_' + direction + '_layers'] += 1
            cert = discover(cnf, work, **options)
            if cert is None:
                break
            layer = replay(cnf, cert, work, **options)
        answer, model = selector_route(cnf, work, conflicts=True)
        if direction == 'strong' and answer is True:
            for layer in reversed(trace):
                bits = model if bounds else {v: model.get(ids[0], False)
                                             for ids, rectangles in layer.certificate['groups']
                                             for v in ids[:len(rectangles)]}
                model = lift(layer, bits, work)
            return True, checked_model(raw, model, work)
        if answer is False and (direction == 'weak' or exact):
            return False, None
        if exact and direction == 'strong':
            break
    work['previous_fallbacks'] += 1
    return previous()
