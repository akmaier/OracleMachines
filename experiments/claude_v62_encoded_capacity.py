"""V62: held-out capacity-k Hall test with compact encodings.

V61 recognizes capacity-c holes only as complete sets of (c+1)-subset
clauses, which hit 400k clauses at n = 24 (k = 2). Here at-most-k is also
given as a Sinz sequential counter or a totalizer, and the capacity of a hole
is certified by a per-hole RUP refutation:
  hole   = (V, c, local): V a set of variables, `local` a list of source
           clauses (here: the clauses of V's connected component, excluding
           the all-positive pigeon clauses);
  proof  = a RUP refutation (V36's CDCL, logged) of local + AL(V, c+1), where
           AL is an at-least-(c+1) counter over V on fresh variables that the
           CHECKER builds itself (`at_least`).
Soundness: any assignment of V with >= c+1 true literals extends to AL's
auxiliary variables (t_{i,j} = "at least j of the first i+1 true"), so if
local + AL is unsatisfiable, local -- and hence the source -- implies
at-most-c(V). The rest is V61's argument (variable-disjoint pigeons, every
pigeon literal in a hole, sum c < |P|).
Search: pigeons = all-positive clauses; components = variables joined by the
other clauses; V = component variables that occur in pigeons; c = the
smallest value whose refutation CDCL finds within PER_HOLE seconds (tried
from 1 up); then V61's b-matching + König.
Panel (seed 20261262, frozen before inspection): weak PHP (k*n + 1 pigeons,
n holes of capacity k; SAT control k*n pigeons) with k = 2, 3, 4, 5 and
encodings subset / sinz / totalizer, n = 4, 8, 16, 32, 64 (subset only while
<= 400k clauses); scheduling a = 100, 400 with the same encodings, k = 2, 4.
Routes: V62, V61 (subset-only), V48's frozen dispatch; 10 CPU s each.

Run from the repository root:
  python3 -m experiments.claude_v62_encoded_capacity --freeze   (once; commit)
  python3 -m experiments.claude_v62_encoded_capacity
Written by Opus (Claude Opus 5.5) for todo.md task V62.
"""
from collections import Counter, defaultdict, deque
from itertools import combinations
import json
from pathlib import Path
import random
import signal
import sys
import time

import experiments.claude_v18_fast_rup as V18
import experiments.claude_v36_cdcl_rup as V36
import experiments.claude_v61_capacity_hall as V61
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v62-encoded-capacity')
MANIFEST = OUT / 'manifest.json'
SEED = 20261262
MAX_CLAUSES = 400_000
PER_HOLE = 2.0


# ---------------------------------------------------------------- encodings
class Fresh:
    def __init__(self, start):
        self.n = start

    def __call__(self):
        self.n += 1
        return self.n


def enc_subset(vs, k, fresh):
    return [tuple(-v for v in s) for s in combinations(vs, k + 1)]


def enc_sinz(vs, k, fresh):
    n = len(vs)
    if n <= k:
        return []
    s = [[fresh() for _ in range(k)] for _ in range(n - 1)]
    out = [(-vs[0], s[0][0])] + [(-s[0][j],) for j in range(1, k)]
    for i in range(1, n - 1):
        out += [(-vs[i], s[i][0]), (-s[i - 1][0], s[i][0])]
        for j in range(1, k):
            out += [(-vs[i], -s[i - 1][j - 1], s[i][j]), (-s[i - 1][j], s[i][j])]
        out.append((-vs[i], -s[i - 1][k - 1]))
    out.append((-vs[n - 1], -s[n - 2][k - 1]))
    return out


def enc_totalizer(vs, k, fresh):
    out = []

    def build(xs):
        if len(xs) == 1:
            return [xs[0]]
        a, b = build(xs[:len(xs) // 2]), build(xs[len(xs) // 2:])
        r = [fresh() for _ in range(min(len(a) + len(b), k + 1))]
        for i in range(len(a) + 1):
            for j in range(len(b) + 1):
                if 1 <= i + j <= len(r):
                    out.append(tuple(([-a[i - 1]] if i else []) + ([-b[j - 1]] if j else []) + [r[i + j - 1]]))
        return r
    if len(vs) <= k:
        return []
    r = build(list(vs))
    out.append((-r[k],))
    return out


ENC = dict(subset=enc_subset, sinz=enc_sinz, totalizer=enc_totalizer)


def wphp(k, n, sat, enc):
    m = k * n + (0 if sat else 1)
    x = lambda i, j: i * n + j + 1
    raw = [tuple(x(i, j) for j in range(n)) for i in range(m)]
    fresh = Fresh(m * n)
    for j in range(n):
        raw += ENC[enc]([x(i, j) for i in range(m)], k, fresh)
    return raw


def sched(rng, k, a, sat, enc):
    jobs, machines = list(range(a)), list(range(a))
    q = max(2, a // (10 * k))
    S = [] if sat else rng.sample(jobs, k * q + 1)
    Q = rng.sample(machines, q)
    perm = rng.sample(machines, a)
    edges = set()
    for u in jobs:
        pool = Q if u in S else machines
        edges |= {(u, w) for w in rng.sample(pool, min(3, len(pool)))}
        if sat:
            edges.add((u, perm[u]))
    edges = sorted(edges)
    var = {e: i + 1 for i, e in enumerate(edges)}
    raw = [tuple(var[e] for e in edges if e[0] == u) for u in jobs]
    fresh = Fresh(len(var))
    for w in machines:
        raw += ENC[enc]([var[e] for e in edges if e[1] == w], k, fresh)
    return raw


# ---------------------------------------------------------------- certificate
def at_least(vs, c, start):
    """Checker-built at-least-c over vs on fresh variables > start: t[i][j] = at least j+1 of vs[:i+1]."""
    n = len(vs)
    t = [[start + i * c + j + 1 for j in range(c)] for i in range(n)]
    out = [(t[n - 1][c - 1],), (-t[0][0], vs[0])] + [(-t[0][j],) for j in range(1, c)]
    for i in range(1, n):
        out.append((-t[i][0], t[i - 1][0], vs[i]))
        for j in range(1, c):
            out += [(-t[i][j], t[i - 1][j], vs[i]), (-t[i][j], t[i - 1][j], t[i - 1][j - 1])]
    return out


def hole_problem(local, vs, c):
    top = max(abs(l) for cl in local for l in cl)
    return [tuple(cl) for cl in local] + at_least(list(vs), c + 1, top)


class Timeout(Exception):
    pass


def refute(clauses, seconds):
    """V36's CDCL; returns a RUP proof or None. Under trial() the outer ITIMER_PROF budget governs;
    outside it a local cap of `seconds` applies."""
    if signal.getitimer(signal.ITIMER_PROF)[0]:
        cnf = [tuple(c) for c in R.physical_normalize(clauses, Counter())]
        status, proof = V36.cdcl(cnf, Counter())
        return proof if status == 'UNSAT' else None

    def expired(*_):
        raise Timeout
    old = signal.signal(signal.SIGPROF, expired)
    signal.setitimer(signal.ITIMER_PROF, seconds)
    try:
        cnf = [tuple(c) for c in R.physical_normalize(clauses, Counter())]
        status, proof = V36.cdcl(cnf, Counter())
        return proof if status == 'UNSAT' else None
    except Timeout:
        return None
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.signal(signal.SIGPROF, old)


def check(cnf, cert):
    clauses = {frozenset(c) for c in cnf}
    seen = set()
    for p in cert['pigeons']:
        vs = {abs(l) for l in p}
        if frozenset(p) not in clauses or len(vs) != len(p) or vs & seen or any(l < 0 for l in p):
            return False
        seen |= vs
    in_holes = set()
    for h in cert['holes']:
        if h['c'] < 1 or any(frozenset(cl) not in clauses for cl in h['local']):
            return False
        prob = [tuple(c) for c in R.physical_normalize(hole_problem(h['local'], h['vars'], h['c']), Counter())]
        if not V18.check(prob, [tuple(l) for l in h['proof']])[0]:
            return False
        in_holes |= set(h['vars'])
    if any(l not in in_holes for p in cert['pigeons'] for l in p):
        return False
    return sum(h['c'] for h in cert['holes']) < len(cert['pigeons'])


def find(cnf, work=None):
    pig = [i for i, c in enumerate(cnf) if len(c) >= 2 and all(l > 0 for l in c) and len(set(c)) == len(c)]
    pvars = {l for i in pig for l in cnf[i]}
    parent = {}

    def root(v):
        while parent.setdefault(v, v) != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v
    pigset = set(pig)
    for i, c in enumerate(cnf):
        if i in pigset:
            continue
        for l in c[1:]:
            parent[root(abs(l))] = root(abs(c[0]))
    comp_clauses = defaultdict(list)
    for i, c in enumerate(cnf):
        if i not in pigset and c:
            comp_clauses[root(abs(c[0]))].append(c)
    comp_vars = defaultdict(set)
    for v in pvars:
        comp_vars[root(v)].add(v)
    holes = []
    for r, vs in comp_vars.items():
        local = comp_clauses.get(r)
        if not local or len(vs) < 2:
            continue
        vs = sorted(vs)
        for c in range(1, len(vs)):
            proof = refute(hole_problem(local, vs, c), PER_HOLE)
            if proof is not None:
                holes.append(dict(vars=vs, c=c, local=[list(x) for x in local], proof=[list(x) for x in proof]))
                break
            if work is not None:
                work['v62_capacity_tries'] += 1
            if c >= 8:
                break
    if not holes:
        return None
    hole_of = defaultdict(list)
    for hi, h in enumerate(holes):
        for v in h['vars']:
            hole_of[v].append(hi)
    seen, P = set(), []
    for i in pig:
        if all(hole_of[l] for l in cnf[i]) and not set(cnf[i]) & seen:
            P.append(i)
            seen |= set(cnf[i])
    adj = {i: sorted({h for l in cnf[i] for h in hole_of[l]}) for i in P}
    cap = {hi: h['c'] for hi, h in enumerate(holes)}
    load, where = defaultdict(set), {}

    def augment(u0):
        parent_h, seen_h, stack = {}, set(), [u0]
        while stack:
            u = stack.pop()
            for h in adj[u]:
                if h in seen_h:
                    continue
                seen_h.add(h)
                parent_h[h] = u
                if len(load[h]) < cap[h]:
                    while True:
                        u = parent_h[h]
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
    S, H, q = {free[0]}, set(), deque([free[0]])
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
    return dict(pigeons=[list(cnf[u]) for u in sorted(S)], holes=[holes[h] for h in sorted(H)])


def route(raw, work):
    cnf = [tuple(c) for c in raw]
    cert = find(cnf, work)
    if cert is None or not check(cnf, cert):
        return None, None
    work['v62_proof_lines'] += sum(len(h['proof']) for h in cert['holes'])
    work['step_v62_capacity'] += 1
    return False, None


# ---------------------------------------------------------------- panel
def instances():
    rng = random.Random(SEED)
    out = []
    for enc in ('subset', 'sinz', 'totalizer'):
        for k in (2, 3, 4, 5):
            for n in (4, 8, 16, 32, 64):
                u = wphp(k, n, False, enc)
                if len(u) > MAX_CLAUSES:
                    break
                out += [(f'wphp_{enc}', k, n, u, False), (f'wphp_{enc}_sat', k, n, wphp(k, n, True, enc), True)]
        for k in (2, 4):
            for a in (100, 400):
                out += [(f'sched_{enc}', k, a, sched(rng, k, a, False, enc), False),
                        (f'sched_{enc}_sat', k, a, sched(rng, k, a, True, enc), True)]
    return out


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [dict(family=f, k=k, size=n, truth=t, clauses=len(raw),
                 sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())))
            for f, k, n, raw, t in instances()]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), seed=SEED, inputs=rows), indent=1))
    print(f'froze {len(rows)} instances')


def run():
    import experiments.claude_v48_ordered_certified as V48
    man = json.loads(MANIFEST.read_text())['inputs']
    insts = instances()
    assert [(f, k, n) for f, k, n, _, _ in insts] == [(m['family'], m['k'], m['size']) for m in man]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for (f, k, n, raw, truth), m in zip(insts, man):
            assert source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())) == m['sha256']
            row = dict(family=f, k=k, size=n, truth=truth, clauses=len(raw))
            for tag, r in (('v62', route), ('v61', V61.route), ('v48', V48.route)):
                t = trial([tuple(c) for c in raw], truth, r, cutoff=True)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                if tag == 'v62':
                    row['v62_proof_lines'] = t['work'].get('v62_proof_lines', 0)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for f in dict.fromkeys(r['family'] for r in rows):
        for k in (2, 3, 4, 5):
            g = [r for r in rows if r['family'] == f and r['k'] == k]
            if g:
                s[f'{f}|k{k}'] = dict(sizes=[r['size'] for r in g], v62=[int(r['v62']) for r in g],
                                      v61=[int(r['v61']) for r in g], v48=[int(r['v48']) for r in g],
                                      v62_max_cpu=max(r['v62_cpu'] for r in g))
    s['certificates_on_sat'] = dict(v62=sum(r['v62'] for r in rows if r['truth']),
                                    v61=sum(r['v61'] for r in rows if r['truth']))
    s['unsat_decided'] = {t: sum(r[t] for r in rows if not r['truth']) for t in ('v62', 'v61', 'v48')}
    s['unsat_n'] = sum(not r['truth'] for r in rows)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
