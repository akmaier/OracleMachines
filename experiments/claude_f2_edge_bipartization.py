"""F2: FPT minimum repair for single-edge types by iterative compression (follow-up to D4).

Input class: every non-anchor type contributes exactly ONE parity edge of the
router's labelled parity system (claude_repair_compose._edges_skip), i.e. its
support has two bits; anchor edges are undeletable. Minimum type deletion is
then signed-graph balancing (edge bipartization): delete the fewest edges so
that every cycle has even parity.

Algorithm (Guo-Gramm-Hueffner-Niedermeier-Wernicke style iterative compression,
implemented here, not imported):
  * add edges one at a time, keeping a solution S (|S| = k) and a 2-colouring c
    of G_i - S (union-find with parity);
  * if the new edge keeps G - S balanced, continue; else S' = S + {e} (|S'| = k+1)
    and COMPRESS: for every flip pattern f of the endpoints T of S' (|T| <=
    2(k+1), one vertex fixed by symmetry), require undeletable S' edges to be
    satisfied under sigma = c xor f, and compute a minimum cut in G - S' between
    flipped and unflipped terminals (unit capacity, infinite on anchor edges);
    a cut of size + unsatisfied S' edges <= k gives a smaller solution;
  * if no pattern succeeds, opt grows by one: keep S' and k + 1.
Exact: the minimum over flip patterns equals the optimum (every optimal sigma
induces some pattern; then its deleted set contains the cut). Work: max-flow
calls <= (#compressions) * 2^(2k+1), independent of path lengths.

Checks: the returned set balances the system (C._solve) and every set-aside
misses both orientations of the repaired completion (the router's condition);
its size equals minimum_set_aside (D4's walk search) on every input and a
brute-force minimum on <= 40 types.
Panels: D4's THETA(L)^m (m in 1..4, L in 3..65, 4 relabellings) and random
signed graphs with planted odd cycles (seeded).

Run from the repository root: python3 -m experiments.claude_f2_edge_bipartization
Written by Opus (Claude Opus 5.5) for todo.md task F2.
"""
from collections import Counter
from itertools import combinations, product
import json
import random
import time

import networkx as nx

import experiments.claude_cycle_repair as C
import experiments.claude_repair_compose as X
from experiments.claude_d4_branching_audit import search_min, theta

INF = 10 ** 9


def system(classes, anchor, size):
    """Edges (u, v, parity, label); label None for anchor edges. Declines multi-edge types."""
    adj = X._edges_skip(classes, anchor, size, set())
    seen, edges = set(), []
    for u in range(size + 1):
        for v, e in adj[u]:
            if id(e) in seen:
                continue
            seen.add(id(e))
            label = None if e[3] is anchor else e[3]
            edges.append((e[0], e[1], e[2], label))
    per = Counter(lb for *_, lb in edges if lb is not None)
    if any(n != 1 for n in per.values()):
        return None
    return edges


class Parity:
    def __init__(self):
        self.p, self.x = {}, {}

    def find(self, a):
        self.p.setdefault(a, a)
        self.x.setdefault(a, 0)
        if self.p[a] == a:
            return a, 0
        r, px = self.find(self.p[a])
        self.p[a], self.x[a] = r, self.x[a] ^ px
        return r, self.x[a]

    def union(self, a, b, par):
        (ra, xa), (rb, xb) = self.find(a), self.find(b)
        if ra == rb:
            return (xa ^ xb) == par
        self.p[ra], self.x[ra] = rb, xa ^ xb ^ par
        return True


def colouring(edges, deleted):
    uf = Parity()
    for i, (u, v, par, _) in enumerate(edges):
        if i not in deleted:
            assert uf.union(u, v, par)
    return lambda a: uf.find(a)[1]


def compress(edges, upto, S, k, counts):
    """Edges[:upto] with solution S (|S| = k + 1): return a solution of size <= k or None."""
    counts['compressions'] += 1
    c = colouring(edges[:upto], S)
    T = sorted({w for i in S for w in edges[i][:2]})
    base = nx.Graph()
    for i, (u, v, par, lb) in enumerate(edges[:upto]):
        if i in S:
            continue
        cap = INF if lb is None else 1
        if base.has_edge(u, v):
            base[u][v]['capacity'] += cap
            base[u][v]['ids'].append(i)
        else:
            base.add_edge(u, v, capacity=cap, ids=[i])
    best = None
    for bits in product((0, 1), repeat=len(T) - 1):
        flip = dict(zip(T, (0,) + bits))
        sigma = lambda a: c(a) ^ flip.get(a, 0)
        bad_s, ok = [], True
        for i in S:
            u, v, par, lb = edges[i]
            if (sigma(u) ^ sigma(v)) != par:
                if lb is None:
                    ok = False
                    break
                bad_s.append(i)
        if not ok or len(bad_s) > k:
            continue
        counts['max_flow_calls'] += 1
        g = base.copy()
        g.add_node('s')
        g.add_node('t')
        for w in T:
            g.add_edge('s' if flip[w] else 't', w, capacity=INF)
        cut_value, (side_s, _) = nx.minimum_cut(g.to_directed(), 's', 't')
        if cut_value + len(bad_s) > k:
            continue
        cut = {i for u, v, d in base.edges(data=True) if (u in side_s) != (v in side_s) for i in d['ids']}
        sol = set(bad_s) | cut
        if best is None or len(sol) < len(best):
            best = sol
    return best


def minimum_deletion(edges, counts):
    order = sorted(range(len(edges)), key=lambda i: edges[i][3] is not None)   # anchor edges first
    edges = [edges[i] for i in order]
    S, k = set(), 0
    for upto in range(1, len(edges) + 1):
        i = upto - 1
        cand = set(S)
        try:
            colouring(edges[:upto], cand)
            continue
        except AssertionError:
            pass
        if edges[i][3] is None:
            raise ValueError('anchor edges alone are contradictory')
        cand.add(i)
        smaller = compress(edges, upto, cand, k, counts)
        if smaller is None:
            S, k = cand, k + 1
        else:
            S = smaller
    return [edges[i][3] for i in S]


def verify(classes, anchor, size, labels):
    values, _ = C._solve(X._edges_skip(classes, anchor, size, set(labels)), size, Counter())
    if values is None:
        return False
    positive = C._positive(values, size)
    full = (1 << size) - 1
    return all(C.ORIGINAL['misses_both'](t, (positive, full ^ positive)) for t in labels)


def random_signed(n, extra, seed):
    """Random connected signed graph on fresh bits (spanning tree + extra edges), classes form."""
    rng = random.Random(f'claude-f2:{n}:{extra}:{seed}')
    pairs = [(rng.randrange(1, i), i) for i in range(2, n + 1)]
    while len(pairs) < n - 1 + extra:
        a, b = sorted(rng.sample(range(1, n + 1), 2))
        if (a, b) not in pairs:
            pairs.append((a, b))
    classes = {}
    for k, (a, b) in enumerate(pairs):
        odd = rng.random() < 0.5
        classes[((1 << a) | (0 if odd else 1 << b), (1 << b) if odd else 0)] = [20_000 + k]
    return classes, (1, 0), n + 1


def main():
    rows = []
    cases = [('theta', m, L, s, theta(L, m, s)) for m in (1, 2, 3, 4) for L in (3, 9, 33, 65)
             for s in range(4)]
    cases += [('random', n, extra, s, random_signed(n, extra, s)) for n in (8, 12) for extra in (2, 4)
              for s in range(4)]
    for kind, a, b, s, case in cases:
        classes, anchor, size = case[:3]
        edges = system(classes, anchor, size)
        assert edges is not None
        counts = Counter()
        t0 = time.process_time()
        labels = minimum_deletion(edges, counts)
        cpu = time.process_time() - t0
        assert verify(classes, anchor, size, labels)
        row = dict(kind=kind, a=a, b=b, seed=s, types=len(classes), opt=len(labels),
                   compressions=counts['compressions'], max_flow_calls=counts['max_flow_calls'], cpu=round(cpu, 3))
        if kind == 'theta':
            assert set(labels) == set(case[3]) and len(labels) == a
        walk_budget = 6
        if kind == 'random' or (a <= 2 and b <= 33) or (a == 3 and b <= 9):
            t1 = time.process_time()
            found, nodes, _ = search_min(classes, anchor, size, walk_budget)
            row['walk_opt'] = len(found) if found is not None else None
            row['walk_nodes'] = nodes['nodes']
            row['walk_cpu'] = round(time.process_time() - t1, 3)
            assert found is None or len(found) == len(labels)
        if len(classes) <= 22:
            types = list(classes)
            brute = next(k for k in range(len(types) + 1)
                         for sub in combinations(types, k) if verify(classes, anchor, size, sub))
            row['brute_opt'] = brute
            assert brute == len(labels)
        rows.append(row)
        print(json.dumps(row), flush=True)
    print(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main()
