"""D4: audit the branching parameter of the exact walk search (minimum_set_aside).

The exact minimum repair of claude_challenge_claim.minimum_set_aside is
iterative deepening: at each node solve the labelled parity system; on a
contradiction take the returned odd closed walk and branch on each of its
distinct non-anchor type labels. With minimum m and at most L labels per walk
it explores O(L^m) residual systems (XP in m; FPT only in (m, L)).

Family with walk length growing while m stays fixed -- the THETA(L) gadget,
built directly as type classes over private bits (the router's own parity
edges via claude_repair_compose._edges_skip and claude_cycle_repair._solve):
  * bits u, v joined by three paths of fresh bits: the single type t* (u, v
    with DIFFERENT values: odd edge), and two paths P1, P2 of L-1 types each
    (both bits positive: even edges);
  * every type has support two fresh bits and no anchor bit, so it fits an
    orientation unless deleted (it is never excluded up front);
  * C1 = t* + P1 and C2 = t* + P2 are odd; P1 + P2 is even. Deleting t* is the
    UNIQUE minimum (m = 1): every other single deletion leaves an odd cycle,
    and t* misses both orientations of the repaired completion (u = v).
m disjoint thetas give minimum m. Every shortest odd walk has >= L labels.
Measured for m in {1, 2, 3} and L in {3, 5, 9, 17, 33, 65} (m = 3 up to 17), over
8 random relabellings of the bits (which change the DFS order and hence the
position of t* among the walk labels): explored nodes (residual systems),
distinct branch labels seen, CPU and wall time; a brute-force check that the
minimum is m and the minimum set is exactly the m copies of t*.

Run from the repository root: python3 -m experiments.claude_d4_branching_audit
Written by Opus (Claude Opus 5.5) for todo.md task D4.
"""
from collections import Counter
from itertools import combinations
import json
import random
import time

import experiments.claude_cycle_repair as C
import experiments.claude_repair_compose as X


def theta(L, copies, seed):
    """Return (classes, anchor, size, t_star_types). Bit 0 is the anchor-pinned bit (isolated)."""
    rng = random.Random(seed)
    edges, stars, n = [], [], 1
    for _ in range(copies):
        u, v = n, n + 1
        n += 2
        stars.append(len(edges))
        edges.append((u, v, True))                       # odd: u != v
        for _ in range(2):
            path = [u] + list(range(n, n + L - 2)) + [v]
            n += L - 2
            edges += [(a, b, False) for a, b in zip(path, path[1:])]
    perm = list(range(1, n))
    rng.shuffle(perm)
    relabel = {0: 0, **{old: new for old, new in zip(range(1, n), perm)}}
    classes, types = {}, []
    for k, (a, b, odd) in enumerate(edges):
        a, b = relabel[a], relabel[b]
        pos = (1 << a) | (0 if odd else 1 << b)
        neg = (1 << b) if odd else 0
        t = (pos, neg)
        classes[t] = [10_000 + k]
        types.append(t)
    anchor = (1, 0)                                      # bit 0 pinned positive
    order = list(classes.items())
    rng.shuffle(order)                                   # type iteration order also varies
    return dict(order), anchor, n, [types[i] for i in stars]


def search_min(classes, anchor, size, limit):
    nodes, labels_seen = Counter(), set()
    full = (1 << size) - 1

    def search(skip, budget):
        nodes['nodes'] += 1
        values, cycle = C._solve(X._edges_skip(classes, anchor, size, set(skip)), size, Counter())
        if values is not None:
            positive = C._positive(values, size)
            if all(C.ORIGINAL['misses_both'](t, (positive, full ^ positive)) for t in skip):
                return list(skip)
            return None
        if budget == 0:
            return None
        labels = []
        for e in cycle:
            if e[3] is not anchor and e[3] not in labels and e[3] not in skip:
                labels.append(e[3])
        nodes['max_walk_labels'] = max(nodes['max_walk_labels'], len(labels))
        labels_seen.update(labels)
        for t in labels:
            found = search(skip + [t], budget - 1)
            if found is not None:
                return found
        return None
    for budget in range(limit + 1):
        found = search([], budget)
        if found is not None:
            return found, nodes, len(labels_seen)
    return None, nodes, len(labels_seen)


def brute_minimum(classes, anchor, size, m):
    """Independent check for small inputs: no deletion set of size < m works; the m t* copies do."""
    types = list(classes)
    full = (1 << size) - 1
    for k in range(m):
        for sub in combinations(types, k):
            if C._solve(X._edges_skip(classes, anchor, size, set(sub)), size, Counter())[0] is not None:
                return False
    return True


def main():
    rows = []
    for m in (1, 2, 3):
        for L in (3, 5, 9, 17, 33, 65):
            if m == 3 and L > 17:
                continue
            for seed in range(8):
                classes, anchor, size, stars = theta(L, m, seed)
                t0, w0 = time.process_time(), time.perf_counter()
                found, nodes, distinct = search_min(classes, anchor, size, m + 1)
                cpu, wall = time.process_time() - t0, time.perf_counter() - w0
                assert found is not None and len(found) == m and set(found) == set(stars)
                checked = brute_minimum(classes, anchor, size, m) if len(classes) <= 40 and m <= 2 else None
                if checked is not None:
                    assert checked
                rows.append(dict(m=m, L=L, seed=seed, types=len(classes), bits=size, nodes=nodes['nodes'],
                                 max_walk_labels=nodes['max_walk_labels'], distinct_labels=distinct,
                                 cpu=round(cpu, 4), wall=round(wall, 4), brute_checked=checked))
            g = [r for r in rows if r['m'] == m and r['L'] == L]
            print(json.dumps(dict(m=m, L=L, types=g[0]['types'], nodes_min=min(r['nodes'] for r in g),
                                  nodes_max=max(r['nodes'] for r in g),
                                  max_walk_labels=max(r['max_walk_labels'] for r in g),
                                  distinct_max=max(r['distinct_labels'] for r in g),
                                  cpu_max=max(r['cpu'] for r in g), wall_max=max(r['wall'] for r in g),
                                  brute_checked=sum(bool(r['brute_checked']) for r in g))), flush=True)
    print(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main()
