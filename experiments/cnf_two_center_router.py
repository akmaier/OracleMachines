"""Checked exact two-center selector interfaces with two polynomial CNF decision paths."""
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations

from experiments.cnf_selector_projection import physical_normalize, selector_route
from experiments.verify_partial_plan_models import checked_model


def two_rectangles(graph):
    """Find a two-biclique cover of a bipartite conflict graph; reject odd cycles."""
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
    left = [v for v in color if not color[v]]
    types = sorted({frozenset(graph[v]) for v in left}, key=lambda t: (len(t), sorted(t)))
    # A row sees one right side, the other, or their union.
    if len(types) > 2:
        if len(types) != 3 or types[0] | types[1] != types[2]:
            return None
        types.pop()
    return [(sorted(v for v in left if t <= graph[v]), sorted(t)) for t in types]


def discover(cnf, work):
    """Read an entire layer of disjoint full-scope tables and private binary targets."""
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
        work['distinct_conflict_edges'] += sum(map(len, graph.values())) // 2
        rectangles = two_rectangles(graph)
        if rectangles is None:
            work['cover_declines'] += 1
            return None
        groups.append((sorted(ids), rectangles))
    return {'groups': groups, 'blocks': blocks}


@dataclass
class Layer:
    certificate: dict
    demands: dict
    terms: dict
    strong: tuple
    weak: tuple


def replay(cnf, cert, work):
    """Check a certificate against a physically normalized CNF."""
    if not cert['blocks'] or not cert['groups']:
        raise ValueError('Missing selector tables or private variables')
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
        if not ids or len(rectangles) > min(2, len(ids)):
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

    terms = {s: [] for s in demands}
    diagonal = {}
    for (ids, rectangles), local in zip(cert['groups'], masks):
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
        # Equate the two bits in the strong lane. In the weak lane erase
        # demands on the second bit, which can turn an entire clause true.
        if all(diagonal[s] for s in enabled):
            clause = tuple(diagonal[s] for s in enabled)
            strong.append(clause)
            if all(diagonal[s] in terms[s] for s in enabled):
                weak.append(clause)
    work['layer_recipe_entries'] += sum(len(v) for v in demands.values()) + sum(map(len, terms.values())) + len(diagonal)
    return Layer(cert, demands, terms, physical_normalize(strong, work), physical_normalize(weak, work))


def lift(layer, bits, work):
    """Choose one enabled port per required table and satisfy its original demands."""
    original = {}
    for ids, _ in layer.certificate['groups']:
        original.update(dict.fromkeys(ids, False))
    forced = {}
    for active, enablers in layer.certificate['blocks']:
        chosen = None
        if active:
            chosen = next((s for s in enablers if all(bits.get(abs(t), False) == (t > 0)
                                                       for t in layer.terms[s])), None)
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


def layer_route(raw, work):
    """Follow at most two paths, accepting a strong SAT witness or a weak UNSAT proof."""
    raw = tuple(map(tuple, raw))
    root = physical_normalize(raw, work)
    cert = discover(root, work)
    if cert is None:
        return selector_route(raw, work, conflicts=True)
    first = replay(root, cert, work)
    for direction in ('strong', 'weak'):
        layer = first
        trace = []
        exact = True
        while True:
            trace.append(layer)
            exact &= layer.strong == layer.weak
            cnf = getattr(layer, direction)
            work[direction + '_layers'] += 1
            cert = discover(cnf, work)
            if cert is None:
                break
            layer = replay(cnf, cert, work)
        answer, model = selector_route(cnf, work, conflicts=True)
        if direction == 'strong' and answer is True:
            for layer in reversed(trace):
                bits = {v: model.get(ids[0], False)
                        for ids, rectangles in layer.certificate['groups'] for v in ids[:len(rectangles)]}
                model = lift(layer, bits, work)
            return True, checked_model(raw, model, work)
        if answer is False and (direction == 'weak' or exact):
            return False, None
        if exact and direction == 'strong':
            break
    work['previous_fallbacks'] += 1
    return selector_route(raw, work, conflicts=True)
