"""V61: capacity-k Hall certificates (a new CNF class for the certificates).

Hall certificates (V46, V59) use capacity-1 holes (pairwise exclusions). Here a
hole is a variable set V with an at-most-c constraint, given as all
(c+1)-subsets of its negative literals.
Certificate: pigeons P (source clauses, pairwise variable-disjoint, no repeated
variable) and holes [(lits, c)]; every pigeon literal lies in some hole; for
every hole every (c+1)-subset of its literals (on distinct variables) has its
negation clause in the source; and sum of c < |P|. Sound: a model makes one
literal per pigeon true, on distinct variables; a hole holds at most c true
literals; so |P| <= sum c.
Search (`find`): holes = connected components of the all-negative clauses of
one length L >= 2 that contain all C(|V|, L) subsets (capacity L - 1);
pigeons = clauses whose literals all lie in holes; maximum b-matching
(capacity-many copies per hole, augmenting paths), König's alternating BFS
from a free pigeon gives S and its holes H with sum c < |S|.
Families (truth by construction):
  wphp[k, n]   k*n + 1 pigeons, n holes of capacity k (UNSAT); k*n pigeons
               (SAT control). k = 2, 3, 4; n grows until the encoding passes
               MAX_CLAUSES.
  sched[k, a]  a jobs, a machines, 3 random machines per job, machines of
               capacity k; a planted set of k*q + 1 jobs whose machines lie in
               q machines (UNSAT); SAT control: a planted assignment of every
               job to a distinct machine (perfect matching edges added).
               a = 50, 100, 200, 400.
Routes: V61 alone; V48's frozen dispatch (CDCL fallback); V59 (capacity-1
only, expected to decline). 10 CPU s each via trial().

Run from the repository root: python3 -m experiments.claude_v61_capacity_hall
Written by Opus (Claude Opus 5.5) for todo.md task V61.
"""
from collections import Counter, defaultdict, deque
from itertools import combinations
from math import comb
import json
from pathlib import Path
import random

from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v61-capacity-hall')
SEED = 20261261
MAX_CLAUSES = 400_000


def at_most(vs, k):
    return [tuple(-v for v in s) for s in combinations(vs, k + 1)]


def wphp(k, n, sat):
    m = k * n + (0 if sat else 1)
    x = lambda i, j: i * n + j + 1
    raw = [tuple(x(i, j) for j in range(n)) for i in range(m)]
    for j in range(n):
        raw += at_most([x(i, j) for i in range(m)], k)
    return raw


def sched(rng, k, a, sat):
    jobs, machines = list(range(a)), list(range(a))
    q = max(2, a // (10 * k))
    S = rng.sample(jobs, k * q + 1) if not sat else []
    Q = rng.sample(machines, q)
    edges = set()
    perm = rng.sample(machines, a)
    for u in jobs:
        pool = Q if u in S else machines
        edges |= {(u, w) for w in rng.sample(pool, min(3, len(pool)))}
        if sat:
            edges.add((u, perm[u]))
    edges = sorted(edges)
    var = {e: i + 1 for i, e in enumerate(edges)}
    raw = [tuple(var[e] for e in edges if e[0] == u) for u in jobs]
    for w in machines:
        raw += at_most([var[e] for e in edges if e[1] == w], k)
    return raw


def find(cnf):
    neg = defaultdict(list)
    for c in cnf:
        if len(c) >= 2 and all(l < 0 for l in c) and len({abs(l) for l in c}) == len(c):
            neg[len(c)].append(tuple(sorted(-l for l in c)))
    holes = []
    for L, cls in neg.items():
        parent = {}

        def root(v):
            while parent.setdefault(v, v) != v:
                parent[v] = parent[parent[v]]
                v = parent[v]
            return v
        for c in cls:
            for v in c[1:]:
                parent[root(v)] = root(c[0])
        comp = defaultdict(set)
        for v in list(parent):
            comp[root(v)].add(v)
        count = Counter(root(c[0]) for c in set(cls))
        for r, vs in comp.items():
            if count[r] == comb(len(vs), L):
                holes.append((tuple(sorted(vs)), L - 1))
    if not holes:
        return None
    hole_of = defaultdict(list)
    for hi, (vs, c) in enumerate(holes):
        for v in vs:
            hole_of[v].append(hi)
    pig = [i for i, c in enumerate(cnf) if len(c) >= 2 and all(l > 0 and hole_of[l] for l in c)
           and len(set(c)) == len(c)]
    seen, P = set(), []
    for i in pig:                                   # variable-disjoint pigeons, first come
        if not set(cnf[i]) & seen:
            P.append(i)
            seen |= set(cnf[i])
    adj = {i: sorted({h for l in cnf[i] for h in hole_of[l]}) for i in P}
    cap = {h: holes[h][1] for h in range(len(holes))}
    load = defaultdict(set)                         # hole -> pigeons assigned
    where = {}

    def augment(u0):
        parent, seen_h, stack = {}, set(), [u0]
        while stack:
            u = stack.pop()
            for h in adj[u]:
                if h in seen_h:
                    continue
                seen_h.add(h)
                parent[h] = u
                if len(load[h]) < cap[h]:
                    while True:                     # shift assignments along the path
                        u = parent[h]
                        prev = where.get(u)
                        load[h].add(u)
                        where[u] = h
                        if prev is not None:
                            load[prev].discard(u)
                        if u == u0:
                            return True
                        h = prev
                stack.extend(v for v in load[h] if v != u)
        return False
    free = [u for u in P if not augment(u)]
    if not free:
        return None
    u0 = free[0]
    S, H, q = {u0}, set(), deque([u0])
    while q:
        u = q.popleft()
        for h in adj[u]:
            if h not in H:
                H.add(h)
                for v in load[h]:
                    if v not in S:
                        S.add(v)
                        q.append(v)
    if sum(cap[h] for h in H) >= len(S):
        return None
    return dict(pigeons=[list(cnf[u]) for u in sorted(S)],
                holes=[[list(holes[h][0]), holes[h][1]] for h in sorted(H)])


def check(cnf, cert):
    clauses = {frozenset(c) for c in cnf}
    seen = set()
    for p in cert['pigeons']:
        vs = {abs(l) for l in p}
        if frozenset(p) not in clauses or len(vs) != len(p) or vs & seen:
            return False
        seen |= vs
    in_holes = set()
    for lits, c in cert['holes']:
        if c < 1 or len({abs(l) for l in lits}) != len(lits):
            return False
        for s in combinations(lits, c + 1):
            if frozenset(-l for l in s) not in clauses:
                return False
        in_holes |= set(lits)
    if any(l not in in_holes for p in cert['pigeons'] for l in p):
        return False
    return sum(c for _, c in cert['holes']) < len(cert['pigeons'])


def route(raw, work):
    cnf = [tuple(c) for c in raw]
    cert = find(cnf)
    if cert is None or not check(cnf, cert):
        return None, None
    work['step_v61_capacity'] += 1
    return False, None


def instances():
    rng = random.Random(SEED)
    out = []
    for k in (2, 3, 4):
        for n in (3, 5, 8, 12, 16, 24, 32):
            raws = [wphp(k, n, False), wphp(k, n, True)]
            if len(raws[0]) > MAX_CLAUSES:
                break
            out += [('wphp', k, n, raws[0], False), ('wphp_sat', k, n, raws[1], True)]
    for k in (2, 3, 4):
        for a in (50, 100, 200, 400):
            out += [('sched', k, a, sched(rng, k, a, False), False), ('sched_sat', k, a, sched(rng, k, a, True), True)]
    return out


def main():
    import experiments.claude_v48_ordered_certified as V48
    import experiments.claude_v59_overlap_hall as V59
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for fam, k, size, raw, truth in instances():
            row = dict(family=fam, k=k, size=size, truth=truth, clauses=len(raw))
            for tag, r in (('v61', route), ('v59', V59.route), ('v48', V48.route)):
                t = trial([tuple(c) for c in raw], truth, r, cutoff=True)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{tag}_step'] = next((w[5:] for w in t['work'] if w.startswith('step_')), None)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for fam in dict.fromkeys(r['family'] for r in rows):
        for k in (2, 3, 4):
            g = [r for r in rows if r['family'] == fam and r['k'] == k]
            if g:
                s[f'{fam}|k{k}'] = dict(sizes=[r['size'] for r in g], v61=[r['v61'] for r in g],
                                        v59=sum(r['v59'] for r in g), v48=[r['v48'] for r in g],
                                        v61_max_cpu=max(r['v61_cpu'] for r in g))
    s['certificates_on_sat'] = sum(r['v61'] or r['v59'] for r in rows if r['truth'] and (r['v61'] or r['v59']))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
