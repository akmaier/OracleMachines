"""Replace a private implication component by one Boolean center, with replay."""
from collections import defaultdict
from itertools import combinations

from experiments.cnf_occurrence_elimination import physical_normalize


def center_sides(links, work):
    """Read conflict neighborhoods as unions of opposite occurrence lists."""
    ports = defaultdict(set)
    requirements = defaultdict(set)
    for s, t in links:
        ports[t].add(s)
        requirements[s].add(t)
    if any(-s in requirements for s in requirements):
        return None
    work['center_link_entries'] += len(links)
    pivot = next((t for t in ports if -t in ports), None)
    if pivot is None:
        return (), ()

    def neighbors(s):
        out = set()
        for t in requirements[s]:
            work['center_neighbor_entries'] += len(ports[-t])
            out.update(ports[-t])
        return out

    a, b = min(ports[pivot]), min(ports[-pivot])
    left, right = neighbors(b), neighbors(a)
    if left & right:
        return None
    for s in requirements:
        wanted = right if s in left else left if s in right else set()
        if neighbors(s) != wanted:
            return None
    return tuple(sorted(left)), tuple(sorted(right))


def discover_centers(cnf, work):
    """Find private binary targets grouped by shared enablers on the wide-clause boundary."""
    wide = {abs(l) for c in cnf if len(c) >= 3 for l in c}
    excluded = {abs(l) for c in cnf if len(c) == 1 for l in c}
    by_center = defaultdict(list)
    for c in cnf:
        if len(c) != 2:
            continue
        a, b = c
        if abs(a) in wide and abs(b) not in wide:
            by_center[abs(b)].append((-a, b))
        elif abs(b) in wide and abs(a) not in wide:
            by_center[abs(a)].append((-b, a))
        else:
            excluded.update((abs(a), abs(b)))
    work['center_scan_literals'] += 2 * sum(map(len, cnf))
    unseen = set(by_center) - excluded
    via = defaultdict(list)
    for v in unseen:
        for s, _ in by_center[v]:
            via[abs(s)].append(v)

    groups = []
    removed = set()
    added = []
    for root in sorted(unseen):
        if root not in unseen:
            continue
        unseen.remove(root)
        stack = [root]
        centers, links = [], []
        while stack:
            v = stack.pop()
            centers.append(v)
            links.extend(by_center[v])
            for s, _ in by_center[v]:
                for neighbor in via.pop(abs(s), ()):
                    if neighbor in unseen:
                        unseen.remove(neighbor)
                        stack.append(neighbor)
        work['center_component_links'] += len(links)
        if len(centers) < 2:
            continue
        sides = center_sides(links, work)
        if sides is None:
            work['center_declined_components'] += 1
            continue
        left, right = sides
        groups.append((tuple(sorted(centers)), left, right, tuple(sorted(links))))
        removed.update(centers)
        added.extend((-s, root) for s in left)
        added.extend((-s, -root) for s in right)
        work['center_projected_components'] += 1
    if not groups:
        return None
    kept = [c for c in cnf if all(abs(l) not in removed for l in c)]
    return physical_normalize(kept + added, work), ('centers', groups)


def replay_centers(cnf, groups, work):
    """Independently check original links and all pairs using signed bit masks."""
    removed = set()
    expected = set()
    boundary = set()
    target = []
    for centers, left, right, links in groups:
        ids = set(centers)
        if (len(ids) < 2 or len(ids) != len(centers) or ids & removed or
                any(type(v) is not int or v <= 0 for v in ids)):
            raise ValueError('Invalid private center set')
        removed.update(ids)
        bit_index = {v: i for i, v in enumerate(centers)}
        masks = defaultdict(lambda: [0, 0])
        used = set()
        for s, t in links:
            if type(s) is not int or not s or type(t) is not int or abs(t) not in ids:
                raise ValueError('Invalid center link')
            pair = frozenset((-s, t))
            if pair in expected:
                raise ValueError('Duplicate center link')
            expected.add(pair)
            masks[s][int(t < 0)] |= 1 << bit_index[abs(t)]
            boundary.add(abs(s))
            used.add(abs(t))
        if (used != ids or any(-s in masks or pos & neg for s, (pos, neg) in masks.items())):
            raise ValueError('Invalid enabling literal or inconsistent singleton')
        lset, rset = set(left), set(right)
        if (lset & rset or not (lset | rset) <= masks.keys() or bool(lset) != bool(rset)
                or len(lset) != len(left) or len(rset) != len(right)
                or any(type(s) is not int for s in (*left, *right))):
            raise ValueError('Invalid center sides')
        count = len(masks)
        work['center_checked_pairs'] += count * (count - 1) // 2
        for (s, (pos, neg)), (q, (plus, minus)) in combinations(masks.items(), 2):
            clash = bool(pos & minus or neg & plus)
            if clash != ((s in lset and q in rset) or (s in rset and q in lset)):
                raise ValueError('Center changes a boundary pair')
        rep = min(ids)
        target.extend((-s, rep) for s in lset)
        target.extend((-s, -rep) for s in rset)
    if boundary & removed:
        raise ValueError('Deleted enabling variable')
    for c in cnf:
        if any(abs(l) in removed for l in c):
            if len(c) != 2 or frozenset(c) not in expected:
                raise ValueError('Unrecorded use of a private center')
            expected.remove(frozenset(c))
        else:
            target.append(c)
    if expected:
        raise ValueError('Absent center link')
    return physical_normalize(target, work)


def restore_centers(model, groups, work):
    """Replace each synthetic center value by all the original private values."""
    for centers, _, _, links in groups:
        forced = {}
        for s, t in links:
            if model.get(abs(s), False) == (s > 0):
                if forced.setdefault(abs(t), t > 0) != (t > 0):
                    raise ValueError('Conflicting demands in center restoration')
        for v in centers:
            model[v] = forced.get(v, False)
        work['center_lift_links'] += len(links)
        work['lift_entries'] += len(centers)
