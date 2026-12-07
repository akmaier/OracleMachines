"""A3: optimal repair on bipartite disagreement graphs (Konig), compared with greedy.

Under the pinning premise (A2), a deletion set admits a completion iff it is a
vertex cover of the normalized disagreement graph G. If G is bipartite, a
maximum matching M and Konig's construction give a minimum vertex cover K with
|K| = |M|; M is the lower-bound witness (disjoint edges need distinct cover
vertices). If G has an odd cycle the optimal arm declines.

Generator graph_family(seed, r, edges): essential_family(seed, r) (one private
group, ordinary anchor) plus, for every edge (i, j) of a chosen graph on the
first endpoints a_0..a_{m-1} of half-pairs 0..m-1, a fresh bit z with
(-a_i v z) and (-a_j v -z); the endpoints of an edge then disagree only on z.
Families: pairs (paired_defects, r = 8), star k = 7 (r = 8), guarded star k = 7
(A1; centre indispensable to a required table), path on 6 vertices, even
cycle C6, odd cycle C5 (decline control).

Arms per input (ten CPU seconds):
  * optimal: recover G from the CNF (no generator labels), check premise and
    bipartiteness, maximum matching (augmenting paths), Konig cover; checks:
    matching edges are disjoint edges of G, |cover| = |matching|, cover hits
    every edge; then the cover is forced through the certified repair path
    (claude_a1_repair_verdict.forced_arm): completion, strong/weak kernels, and
    the route's decision with model lift;
  * greedy + reverse-delete (claude_repair_compose.iterated_route) and its
    number of set-asides.
Presentations: canonical, held-out 612383 and new 20261207; both seeds.
Every input whose decision differs between the arms is named.

Run from the repository root: python3 -m experiments.claude_a3_optimal_repair
Written by Opus (Claude Opus 5.5) for todo.md task A3.
"""
from collections import Counter, defaultdict, deque
import json

import experiments.cnf_two_center_router as R
import experiments.claude_repair_compose as X
from experiments.claude_a1_repair_verdict import forced_arm, guarded_star
from experiments.claude_a2_vertex_cover import misses_both
from experiments.claude_challenge_claim import star_family
from experiments.measure_cnf_completed_templates import HELD_OUT, essential_family
from experiments.measure_cnf_covered_templates import half_pair, half_ports
from experiments.measure_cnf_one_bit_bounds import CUBE, oracle, presentation, source_hash
from experiments.measure_cnf_one_type_repair import trial

SHUFFLES = (None, HELD_OUT, 20261207)


def graph_family(seed, r, edges):
    raw, _ = essential_family(seed, r)
    twins = 2 * r + 2
    ports = half_ports(raw, twins)
    a = [half_pair(ports, twins, i)[0] for i in range(r)]
    top = max(abs(l) for c in raw for l in c)
    for n, (i, j) in enumerate(edges, 1):
        z = top + n
        raw.extend([(-a[i], z), (-a[j], -z)])
    return raw


def families():
    return {
        'pairs_r8': lambda s: essential_family(s, 8, paired_defects=True)[0],
        'star_k7': lambda s: star_family(s, 8, 7),
        'guarded_star_k7': lambda s: guarded_star(s, 8, 7)[0],
        'path_P6': lambda s: graph_family(s, 8, [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5)]),
        'cycle_C6': lambda s: graph_family(s, 8, [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0)]),
        'odd_cycle_C5': lambda s: graph_family(s, 8, [(0, 1), (1, 2), (2, 3), (3, 4), (4, 0)]),
    }


def recover_graph(cnf):
    captured = []

    def capture(classes, anchor, size, work):
        captured.append((dict(classes), tuple(anchor), size))
        return None
    with X.patched():
        R.complete_template = capture
        R.discover(cnf, Counter(), completion=True)
    classes, (pos, neg), size = max(captured, key=lambda c: len(c[0]))
    lits = lambda p, n: frozenset([j + 1 for j in range(size) if p >> j & 1] +
                                  [-(j + 1) for j in range(size) if n >> j & 1])
    anchor = lits(pos, neg)
    support = {abs(l) for l in anchor}
    types = {key: lits(*key) for key in classes}
    retained = [k for k, t in types.items() if not misses_both(t, anchor)]
    premise = all(any(abs(l) in support for l in types[k]) for k in retained)

    def norm(t):
        shared = [l for l in t if abs(l) in support]
        return t if all(l in anchor for l in shared) else frozenset(-l for l in t)
    nt = {k: norm(types[k]) for k in retained}
    adj = defaultdict(set)
    for i, u in enumerate(retained):
        for v in retained[i + 1:]:
            if any(-l in nt[v] for l in nt[u]):
                adj[u].add(v)
                adj[v].add(u)
    return classes, premise, adj


def bipartition(adj):
    colour = {}
    for s in adj:
        if s in colour:
            continue
        colour[s] = 0
        q = deque([s])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if v not in colour:
                    colour[v] = 1 - colour[u]
                    q.append(v)
                elif colour[v] == colour[u]:
                    return None
    return colour


def konig(adj, colour):
    left = [v for v in adj if colour[v] == 0]
    match = {}

    def augment(u, seen):
        for v in adj[u]:
            if v in seen:
                continue
            seen.add(v)
            if v not in match or augment(match[v], seen):
                match[v] = u
                match[u] = v
                return True
        return False
    for u in left:
        if u not in match:
            augment(u, set())
    matching = {frozenset((u, match[u])) for u in left if u in match}
    # Konig: Z = vertices reachable from unmatched left vertices by alternating paths.
    Z = set()
    q = deque(u for u in left if u not in match)
    Z.update(q)
    while q:
        u = q.popleft()
        if colour[u] == 0:
            for v in adj[u]:
                if v not in Z and match.get(u) != v:
                    Z.add(v)
                    q.append(v)
        elif u in match and match[u] not in Z:
            Z.add(match[u])
            q.append(match[u])
    cover = {v for v in left if v not in Z} | {v for v in adj if colour[v] == 1 and v in Z}
    return matching, cover


def main():
    rows = []
    for fam, gen in families().items():
        for seed_name, seed in (('SAT', []), ('UNSAT', CUBE)):
            sat = seed_name == 'SAT'
            base = gen(seed)
            for shuffle in SHUFFLES:
                source, _ = presentation(base, shuffle)
                cnf = R.physical_normalize(source, Counter())
                assert oracle(cnf) == sat
                classes, premise, adj = recover_graph(cnf)
                edges = {frozenset((u, v)) for u in adj for v in adj[u]}
                colour = bipartition(adj) if premise else None
                row = dict(family=fam, seed=seed_name, shuffle=shuffle, sha256=source_hash(cnf),
                           premise=premise, edges=len(edges), bipartite=colour is not None)
                if colour is None:
                    row['optimal'] = dict(status='declined', reason='premise' if not premise else 'odd_cycle')
                else:
                    matching, cover = konig(adj, colour)
                    assert all(e <= set(adj) and len(e) == 2 for e in matching)
                    assert len(set().union(*matching)) == 2 * len(matching) if matching else True
                    assert all(e & cover for e in edges) and len(cover) == len(matching)
                    ports = [p for t in cover for p in classes[t]]
                    arm = forced_arm(cnf, source, sat, ports) if cover else None
                    row['optimal'] = dict(matching=len(matching), cover=len(cover),
                                          cover_port_counts=sorted(len(classes[t]) for t in cover),
                                          **({k: arm[k] for k in ('certificate', 'strong_sat', 'weak_sat',
                                                                    'answer', 'route', 'cpu_seconds')
                                              if k in arm} if arm else {}))
                greedy = trial(source, sat, X.iterated_route, cutoff=True)
                with X.patched():
                    cert = R.discover(cnf, Counter(), completion=True)
                steps = sum(len(rep) for rep in (cert['repairs'] if cert else []) if isinstance(rep, list))
                row['greedy'] = dict(set_asides=steps if cert else None, answer=greedy['answer'],
                                     status=greedy['status'], cpu_seconds=greedy['cpu_seconds'])
                opt_answer = row['optimal'].get('answer')
                row['decision_changes'] = opt_answer != greedy['answer']
                rows.append(row)
                print(json.dumps({k: row[k] for k in ('family', 'seed', 'shuffle', 'edges', 'bipartite',
                                                      'decision_changes')}
                                 | {'opt': {k: row['optimal'].get(k) for k in ('cover', 'matching', 'answer',
                                                                                'strong_sat', 'weak_sat', 'status')},
                                    'greedy': row['greedy']}), flush=True)
    changed = [dict(family=r['family'], seed=r['seed'], shuffle=r['shuffle'], sha256=r['sha256'],
                    optimal=r['optimal'].get('answer', r['optimal'].get('status')), greedy=r['greedy']['answer'])
               for r in rows if r['decision_changes']]
    print(json.dumps(dict(rows=rows, decision_changes=changed), indent=1, default=str))


if __name__ == '__main__':
    main()
