"""One guarded private group whose odd cycle transversal is exactly r, for any r.

Construction growing_copy(seed, r): matching_copy(seed, holes=r, twins=2r+2).
Its private group (twins 1..2r+2) has the full negative type
N0 = {-1..-(2r+2)} on at least 2r+2 ports, r half-support negative types, the full
positive type, 2r+2 "all but one" positive types and r half positive types.
For k = 1..r, one distinct full-negative port (largest labels first) has its
demand on twin u_k reversed, giving the mixed type
    C_k = {+u_k} u {-j : j != u_k}.
u_1 = 1; for k >= 2, u_k is a twin in the support of the (k-1)-th half negative
type, distinct from earlier choices. At least r+2 full-negative ports stay
unchanged, so the ordinary full demand types N0 and P0 are preserved.

Planned triangle k: C_k - X_k - Y_k with Y_1 = N0, Y_k = (k-1)-th half negative
type (contains -u_k: conflict with C_k), X_k = the "all but twin x_k" positive
type with x_k != u_k chosen so that X_k still meets supp(Y_k) and contains
some +j, j != u_k. All X_k, Y_k, C_k distinct -> r vertex-disjoint triangles.

Theorem: minimum number of demand types whose deletion makes the group's
conflict graph bipartite is exactly r.
  >= r: r vertex-disjoint triangles.
  <= r: deleting C_1..C_r leaves only pure-signed types; equal signs never
        conflict, so the sign classes are a bipartition.

Verification for r = 4, 8, 16, SAT seed [] and UNSAT cube, identity and the
held-out signed renaming 20261206 (not used elsewhere in this project):
  * groups are recovered from the CNF and the unique nonbipartite type graph
    is located in source coordinates before comparing the planted witnesses;
  * lower-bound certificate: the r planned triangles are checked to be
    triangles of the recovered graph and pairwise vertex-disjoint;
  * upper-bound certificate: deleting the recovered C_k leaves a bipartite
    graph (explicit 2-colouring);
  * r = 4 additionally by exhaustive deletion (every 3-set fails);
  * connectivity and the number of cut edges are recorded;
  * verdicts by Z3.

Run from the repository root: python3 -m experiments.claude_growing_guarded_packing
Written by the Claude assistant.
"""
from collections import defaultdict
from itertools import combinations, product
import json

from experiments.claude_odd_cycle_packing import bipartite, connected, min_transversal
from experiments.claude_selector_conflicts import groups, normalize, solve
from experiments.measure_cnf_binary_block_join import presentation
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.measure_cnf_two_centers import matching_copy

CUBE = list(product((1, -1), (2, -2), (3, -3)))
HELD_OUT = 20261206


def growing_copy(seed, r, *, width=3):
    twins = 2 * r + 2
    raw = [tuple(c) for c in matching_copy(seed, r, twins, width=width)]
    d = defaultdict(set)
    for c in raw:
        if len(c) == 2 and abs(c[1]) <= twins:
            d[-c[0]].add(c[1])
    full_neg_type = frozenset(-j for j in range(1, twins + 1))
    full_neg = sorted((s for s, ts in d.items() if ts == full_neg_type), reverse=True)
    halves = sorted({frozenset(ts) for ts in d.values()
                     if all(t < 0 for t in ts) and len(ts) == twins // 2}, key=sorted)
    assert len(halves) == r and len(full_neg) >= twins
    Y = [full_neg_type] + halves[:r - 1]
    used, plan = set(), []
    for k in range(r):
        u = 1 if k == 0 else next(j for j in sorted(-t for t in Y[k]) if j not in used and j != 1)
        used.add(u)
        plan.append((full_neg[k], u))
    flips = {(-port, -u): (-port, u) for port, u in plan}
    out = [flips.get(c, c) for c in raw]
    mixed = [frozenset({u} | {-j for j in range(1, twins + 1) if j != u}) for _, u in plan]
    # X_k: "all but x_k" positive types, distinct, x_k != u_k, meeting supp(Y_k).
    all_twins = frozenset(range(1, twins + 1))
    base_types = {frozenset(ts) for ts in d.values()}
    assert all(all_twins - {x} in base_types for x in all_twins)
    X, taken = [], set()
    for _, u in plan:
        x = next(x for x in range(1, twins + 1) if x != u and x not in taken)
        taken.add(x)
        X.append(all_twins - {x})
    triangles = list(zip(mixed, X, Y))
    return out, plan, triangles, twins


def recover_group(cnf):
    """Locate the sole nonbipartite group without construction labels."""
    found = []
    for group, nbhd in groups(cnf):
        demands = defaultdict(set)
        for y, (positive, negative) in nbhd.items():
            for port in positive:
                demands[port].add(y)
            for port in negative:
                demands[port].add(-y)
        members = defaultdict(list)
        for port, demands_at_port in demands.items():
            members[frozenset(demands_at_port)].append(port)
        types = sorted(members, key=sorted)
        edges = {(a, b) for a, b in combinations(range(len(types)), 2)
                 if any(-lit in types[b] for lit in types[a])}
        if not bipartite(len(types), edges, set()):
            found.append((group, types, members, edges))
    (result,) = found
    return result


def complementary_pairs(group, types):
    private = set(group)
    full = {t for t in types if {abs(lit) for lit in t} == private}
    pairs = set()
    for t in full:
        opposite = frozenset(-lit for lit in t)
        if opposite in full:
            pairs.add(frozenset((t, opposite)))
    return pairs


def cut_edges(n, edges):
    count = 0
    for e in edges:
        rest = edges - {e}
        if not connected(n, rest):
            count += 1
    return count


def verify_case(seed, r, shuffle, *, expected_sat, negative_control=False):
    raw, plan, triangles, twins = growing_copy(seed, r)
    source, mapping = presentation(raw, shuffle)
    cnf = normalize(source)
    group, types, members, edges = recover_group(cnf)
    pairs = complementary_pairs(group, types)
    index = {t: i for i, t in enumerate(types)}
    n = len(types)

    def signed(demands):
        return frozenset(mapping[abs(l)] if l > 0 else -mapping[abs(l)] for l in demands)

    # The generator's labels enter only after independent recovery of the graph and full pairs.
    assert set(group) == {abs(mapping[y]) for y in range(1, twins + 1)}
    positive = signed(range(1, twins + 1))
    negative = frozenset(-l for l in positive)
    mixed = {i for i, t in enumerate(types) if t & positive and t & negative}
    tri_idx = [tuple(index[signed(t)] for t in tri) for tri in triangles]
    assert all(tuple(sorted(edge)) in edges for tri in tri_idx for edge in combinations(tri, 2))
    assert len({v for tri in tri_idx for v in tri}) == 3 * r
    assert {tri[0] for tri in tri_idx} == mixed
    assert bipartite(n, edges, mixed)
    assert all((types[a] <= positive) != (types[b] <= positive)
               for a, b in edges if a not in mixed and b not in mixed)
    assert len(members[negative]) >= r + 2

    if negative_control:
        assert positive not in index and not pairs
    else:
        assert pairs == {frozenset((positive, negative))}
        assert n == 5 * r + 4
        # The unique observed complementary pair identifies every mixed type without mapped labels.
        axis_a, axis_b = next(iter(pairs))
        assert mixed == {i for i, t in enumerate(types) if not (t <= axis_a or t <= axis_b)}

    # Any surviving pair of mixed types and any untouched near-full positive form a triangle.
    near = {i for i, t in enumerate(types) if len(t) == twins - 1 and t <= positive}
    assert len(near) == twins and len(near) > r

    def adjacent(a, b):
        return tuple(sorted((a, b))) in edges

    assert all(adjacent(a, b) for a, b in combinations(mixed, 2))
    for a in mixed:
        assert all(adjacent(a, b) for b in near)
        neighbors = [b for b, t in enumerate(types) if t <= negative and adjacent(a, b)]
        assert all(adjacent(b, c) for b in neighbors for c in near)
        if r >= 2:
            assert len(neighbors) >= 2
        else:
            assert neighbors == [index[negative]]

    exhaustive = None
    if r <= 4:
        size, count, hits, tested = min_transversal(n, edges, r)
        assert size == r and count == (2 if r == 1 else 1)
        assert tuple(sorted(mixed)) in hits
        if r == 1:
            assert (index[negative],) in hits
        exhaustive = dict(min_deletion=size, minimum_sets=count, subsets_tested=tested)
    truth, model = solve(cnf)
    assert truth == expected_sat
    if truth:
        assert all(any(model[abs(l)] == (l > 0) for l in c) for c in source)
    assert connected(n, edges)
    bridges = cut_edges(n, edges)
    reps = {i: min(members[t]) for i, t in enumerate(types)}
    return dict(r=r, twins=twins, shuffle=shuffle, clauses=len(cnf), types=n, conflicts=len(edges),
                source_sha256=source_hash(cnf), reversed=[u for _, u in plan],
                triangles=[[reps[i] for i in tri] for tri in tri_idx],
                minimum_deletion=r, minimum_sets=2 if r == 1 else 1, exhaustive=exhaustive,
                observed_full_pairs=len(pairs), positive_ports=len(members.get(positive, ())),
                negative_ports=len(members[negative]), connected=True, cut_edges=bridges, verdict_sat=truth)


def main():
    rows = []
    for name, seed in (('SAT', []), ('UNSAT', CUBE)):
        for r in (1, 2, 3, 4, 8, 16):
            for shuffle in (None, HELD_OUT):
                row = verify_case(seed, r, shuffle, expected_sat=(name == 'SAT'))
                if r in (4, 8, 16):
                    assert row['cut_edges'] == 0
                rows.append(dict(seed=name, **row))
    controls = [verify_case([(-1, -2, -3)], 2, shuffle, expected_sat=True, negative_control=True)
                for shuffle in (None, HELD_OUT)]
    print(json.dumps(dict(guarded=rows, missing_positive=controls), indent=1))


if __name__ == '__main__':
    main()
