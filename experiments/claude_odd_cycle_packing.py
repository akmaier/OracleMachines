"""r vertex-disjoint triangles in one demand-type conflict graph; exactly r types must go.

Construction (extends triangle_copy of measure_cnf_one_bit_bounds). Start from
matching_copy(seed, 3). In the group of twins 1..10, a port's demand type is the
signed set of twins it forces. Pure-negative types: N0 = {-1..-10} (ten ports)
and three half supports; pure-positive types are many. For k = 1..r choose a
distinct full-negative port (largest labels first) and reverse its demand on
twin u_k: the port's type becomes the mixed type
    C_k = {+u_k} u {-j : j != u_k}.
u_1 = 1 reproduces triangle_copy exactly. u_k for k >= 2 is taken from the
support of the k-th pure-negative type Y_k, distinct from earlier choices.

Triangle k: C_k - X_k - Y_k, where Y_k is a pure-negative type containing -u_k
(conflict via twin u_k), X_k is a pure-positive type containing some +j, j != u_k
(conflict with C_k) and meeting the support of Y_k (conflict X_k - Y_k). The
X_k and Y_k are chosen distinct, so the r triangles are vertex-disjoint.
Cross edges: every pure-positive type conflicting with a pure-negative type of
another triangle, and the C_k among themselves, join the triangles; the graph
is connected.

Claim: the minimum number of demand types whose removal makes the graph
bipartite (odd cycle transversal) is exactly r.
  >= r: the r triangles are vertex-disjoint and each needs a deleted vertex.
  <= r: delete C_1..C_r. Every remaining type is pure-signed; two types of the
        same sign cannot conflict (a conflict needs +y in one and -y in the
        other), so the sign classes are a bipartition.

Verification on the graph recovered from the CNF (binary clauses only), for
r = 1..4, SAT seed [] and UNSAT cube, presentations None / 42913 / 7 (signed
relabeling): exhaustive deletion shows every set of r-1 types leaves an odd
cycle (deletion is monotone, so no smaller set works either) and some set of
r types works; r disjoint triangles are found by search; the verdict is
recorded with Z3.

Run from the repository root: python3 -m experiments.claude_odd_cycle_packing
Written by the Claude assistant.
"""
from collections import defaultdict
from itertools import combinations, product
import json

from experiments.claude_selector_conflicts import groups, normalize, solve
from experiments.measure_cnf_binary_block_join import presentation
from experiments.measure_cnf_one_bit_bounds import triangle_copy
from experiments.measure_cnf_two_centers import matching_copy

CUBE = list(product((1, -1), (2, -2), (3, -3)))
SHUFFLES = (None, 42913, 7)
TWINS = 10


def demands(raw):
    d = defaultdict(set)
    for c in raw:
        if len(c) == 2 and abs(c[1]) <= TWINS:
            d[-c[0]].add(c[1])
    return d


def odd_cycle_copy(seed, r):
    raw = [tuple(c) for c in matching_copy(seed, 3)]
    d = demands(raw)
    full_neg = sorted((s for s, ts in d.items() if ts == {-j for j in range(1, TWINS + 1)}), reverse=True)
    neg_types = sorted({frozenset(ts) for ts in d.values() if all(t < 0 for t in ts)},
                       key=lambda t: (-len(t), sorted(t)))
    assert len(neg_types) >= r and len(full_neg) >= r
    used, plan = set(), []
    for k in range(r):
        support = sorted(-t for t in neg_types[k])
        u = 1 if k == 0 else next(j for j in support if j not in used and j != 1)
        used.add(u)
        plan.append((full_neg[k], u))
    flips = {(-port, -u): (-port, u) for port, u in plan}
    out = [flips.get(c, c) for c in raw]
    assert len([c for c in out if c in flips.values()]) == r
    return out, plan


def type_graph(cnf, twin_var):
    """Demand types and conflicts of the group containing `twin_var`, from binary clauses."""
    group, nbhd = next(g for g in groups(cnf) if twin_var in g[0])
    demand = defaultdict(set)
    for y, (P, N) in nbhd.items():
        for s in P:
            demand[s].add(y)
        for s in N:
            demand[s].add(-y)
    types = sorted({frozenset(v) for v in demand.values() if v}, key=lambda t: sorted(t))
    index = {t: i for i, t in enumerate(types)}
    edges = set()
    for a, b in combinations(types, 2):
        if any(-x in b for x in a):
            edges.add((index[a], index[b]))
    return types, edges


def bipartite(n, edges, removed):
    adj = defaultdict(list)
    for a, b in edges:
        if a not in removed and b not in removed:
            adj[a].append(b)
            adj[b].append(a)
    colour = {}
    for s in range(n):
        if s in removed or s in colour:
            continue
        colour[s] = 0
        stack = [s]
        while stack:
            u = stack.pop()
            for v in adj[u]:
                if v not in colour:
                    colour[v] = 1 - colour[u]
                    stack.append(v)
                elif colour[v] == colour[u]:
                    return False
    return True


def min_transversal(n, edges, limit):
    tested = 0
    for size in range(limit + 1):
        hits = []
        for subset in combinations(range(n), size):
            tested += 1
            if bipartite(n, edges, set(subset)):
                hits.append(subset)
        if hits:
            return size, len(hits), hits, tested
    return None, 0, [], tested


def disjoint_triangles(n, edges, r):
    adj = defaultdict(set)
    for a, b in edges:
        adj[a].add(b)
        adj[b].add(a)
    tris = [t for t in combinations(range(n), 3)
            if t[1] in adj[t[0]] and t[2] in adj[t[0]] and t[2] in adj[t[1]]]

    def search(chosen, used, start):
        if len(chosen) == r:
            return chosen
        for i in range(start, len(tris)):
            if not used & set(tris[i]):
                found = search(chosen + [tris[i]], used | set(tris[i]), i + 1)
                if found:
                    return found
        return None
    return search([], set(), 0), len(tris)


def connected(n, edges):
    adj = defaultdict(set)
    for a, b in edges:
        adj[a].add(b)
        adj[b].add(a)
    seen, stack = {0}, [0]
    while stack:
        for v in adj[stack.pop()] - seen:
            seen.add(v)
            stack.append(v)
    return len(seen) == n


def main():
    rows = []
    # r = 1 must coincide with the existing triangle_copy.
    for seed in ([], CUBE):
        assert sorted(odd_cycle_copy(seed, 1)[0]) == sorted(tuple(c) for c in triangle_copy(seed))
    for sat_seed, seed in ((True, []), (False, CUBE)):
        for r in (1, 2, 3, 4):
            raw, plan = odd_cycle_copy(seed, r)
            for shuffle in SHUFFLES:
                source, mapping = presentation(raw, shuffle)
                cnf = normalize(source)
                twin_var = abs(mapping[1]) if shuffle is not None else 1
                types, edges = type_graph(cnf, twin_var)
                n = len(types)
                size, count, hits, tested = min_transversal(n, edges, r)
                tris, triangle_count = disjoint_triangles(n, edges, r)
                assert size == r and tris is not None and connected(n, edges)
                cut_edges = sum(not connected(n, edges - {e}) for e in edges)
                assert cut_edges == 0
                # Translate the planted types only after the exhaustive search.
                mixed = {frozenset(mapping[y] if y == u else -mapping[y] for y in range(1, TWINS + 1))
                         for _, u in plan}
                truth, _ = solve(cnf)
                assert truth == sat_seed and count == 1
                assert mixed == {types[i] for i in hits[0]}
                rows.append(dict(seed='SAT' if sat_seed else 'UNSAT', r=r, shuffle=shuffle,
                                 reversed_demands=[[p, u] for p, u in plan],
                                 types=n, conflicts=len(edges), triangles=triangle_count,
                                 min_deletion=size, minimum_sets=count,
                                 subsets_tested=tested,
                                 disjoint_triangles_found=len(tris),
                                 mixed_types=len(mixed), mixed_set_is_minimum=True,
                                 cut_edges=cut_edges, connected=True, verdict_sat=truth))
    print(json.dumps(rows, indent=1))


if __name__ == '__main__':
    main()
