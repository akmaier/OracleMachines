"""V74: one-clause subset families versus noise (capacity holes).

V70 refuses all-negative pigeon-variable clauses with a variable pair that
occurs only once (noise), which also drops a hole encoded by a single
(k+1)-clause (a machine of degree k+1; V70 lost `sched_subset_2_400`).
`find` runs V70's pass; if it yields no certificate, a second pass also accepts
single-occurrence all-negative clauses whose variables all lie outside every
hole found in the first pass. `local` remains a subset of the source; the
certificate and checker are V68's.
Inputs: V62's frozen panel, V69's and V70's fresh timetabling panels (no
regression), and a new scheduling panel with many degree-(k+1) machines plus
noise (seed 20261274, frozen before inspection): a = 100, 200, 400 jobs,
k = 2, 3, machine degrees drawn from {k+1, k+2, k+3}, noise 0 / 1 / 2 random
3-clauses per job; planted over-subscribed set (UNSAT) / planted assignment
(SAT, noise satisfied by it). Comparators: V70, V48's dispatch.

Run from the repository root:
  python3 -m experiments.claude_v74_single_clause_holes --freeze   (once; commit)
  python3 -m experiments.claude_v74_single_clause_holes
Written by Opus (Claude Opus 5.5) for todo.md task V74.
"""
from collections import Counter, defaultdict, deque
from itertools import combinations
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v66_hole_reuse as V66
import experiments.claude_v68_direct_proofs as V68
import experiments.claude_v69_timetabling as V69
import experiments.claude_v70_robust_holes as V70
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v74-single-clause-holes')
MANIFEST = OUT / 'manifest.json'
SEED = 20261274
capacity = V68.capacity
COVERED = [set()]


def find_pass(cnf, work=None, covered=None):
    """V68.find with noise-robust hole components."""
    pig = [i for i, c in enumerate(cnf) if len(c) >= 2 and all(l > 0 for l in c) and len(set(c)) == len(c)]
    pvars = {l for i in pig for l in cnf[i]}
    parent = {}

    def root(v):
        while parent.setdefault(v, v) != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v
    pigset = set(pig)
    for i, c in enumerate(cnf):                 # 1. join through clauses with an auxiliary variable
        if i not in pigset and any(abs(l) not in pvars for l in c):
            for l in c[1:]:
                parent[root(abs(l))] = root(abs(c[0]))
    aux_comp = {root(abs(l)) for i, c in enumerate(cnf) if i not in pigset for l in c if abs(l) not in pvars}
    accepted = set()
    negs = [i for i, c in enumerate(cnf) if i not in pigset and c and all(abs(l) in pvars for l in c)]
    pair = Counter()
    for i in negs:
        c = cnf[i]
        if len(c) >= 3 and all(l < 0 for l in c):
            vs = sorted({abs(l) for l in c})
            pair.update((a, b) for x, a in enumerate(vs) for b in vs[x + 1:])
    for i in negs:                              # 2. all-negative pigeon-variable clauses
        c = cnf[i]
        if any(l > 0 for l in c):
            if work is not None:
                work['v70_noise_mixed'] += 1
            continue                            # pigeon-only clause with a positive literal: noise
        roots = {root(abs(l)) for l in c}
        if len(c) == 2:                         # conflicts / exclusions: listed only inside one component
            if len(roots) == 1:
                accepted.add(i)
            continue
        vs = sorted({abs(l) for l in c})
        single = any(pair[(a, b)] < 2 for x, a in enumerate(vs) for b in vs[x + 1:])
        if single and covered is not None and not (set(vs) & covered):
            single = False                          # second pass: may be a one-clause subset family
        if len(roots & aux_comp) >= 2 or single:
            if work is not None:
                work['v70_noise_bridge'] += 1
            continue                            # bridges two encodings, or a pair seen once: noise
        accepted.add(i)
        merged = any(r in aux_comp for r in roots)
        for l in c[1:]:
            parent[root(abs(l))] = root(abs(c[0]))
        if merged:
            aux_comp.add(root(abs(c[0])))
    aux_comp = {root(r) for r in aux_comp}
    comp_clauses = defaultdict(list)
    for i, c in enumerate(cnf):
        if i in pigset or not c:
            continue
        if any(abs(l) not in pvars for l in c) or i in accepted:
            comp_clauses[root(abs(c[0]))].append(c)
    comp_vars = defaultdict(set)
    for v in pvars:
        comp_vars[root(v)].add(v)
    holes, classes = [], {}
    for r in sorted(comp_vars, key=lambda r: min(comp_vars[r])):
        vs, local = sorted(comp_vars[r]), comp_clauses.get(r)
        if not local or len(vs) < 2:
            continue
        key = V66.canon(vs, local)
        if key in classes:
            rep = classes[key]
            if rep is not None:
                holes.append(dict(vars=vs, c=holes[rep]['c'], counter=holes[rep]['counter'],
                                  local=[list(x) for x in local], ref=rep))
            continue
        classes[key] = None
        res = capacity(local, vs, work)
        if res:
            c, counter, proof = res
            classes[key] = len(holes)
            holes.append(dict(vars=vs, c=c, counter=counter, local=[list(x) for x in local],
                              proof=[list(x) for x in proof]))
    if work is not None:
        work['v74_holes'] = len(holes)
    COVERED[0] = {v for h in holes for v in h['vars']}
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
    keep = sorted(H | {holes[h]['ref'] for h in H if 'ref' in holes[h]})
    pos = {h: i for i, h in enumerate(keep)}
    out = []
    for h in keep:
        d = dict(holes[h])
        if 'ref' in d:
            d['ref'] = pos[d['ref']]
        if h not in H:
            d['carrier'] = True
        out.append(d)
    return dict(pigeons=[list(cnf[u]) for u in sorted(S)], holes=out)


def find(cnf, work=None):
    cert = find_pass(cnf, work)
    if cert is not None:
        return cert
    covered = set(COVERED[0])
    cert = find_pass(cnf, work, covered=covered)
    if cert is not None and work is not None:
        work['v74_second_pass'] += 1
    return cert


def route(raw, work):
    cnf = [tuple(c) for c in raw]
    cert = find(cnf, work)
    if cert is None or not V68.check(cnf, cert):
        return None, None
    work['step_v74_capacity'] += 1
    return False, None


def sched(rng, k, a, noise, sat):
    jobs = list(range(a))
    machines = list(range(a))
    q = max(2, a // (10 * k))
    S = [] if sat else rng.sample(jobs, k * q + 1)
    Q = rng.sample(machines, q)
    perm = rng.sample(machines, a)
    deg = {w: rng.choice((k + 1, k + 2, k + 3)) for w in machines}
    edges = set()
    if sat:
        edges |= {(u, perm[u]) for u in jobs}
    for u in S:                                    # over-subscribed set: all edges into Q
        edges |= {(u, w) for w in rng.sample(Q, min(2, len(Q)))}
    load = Counter(w for _, w in edges)
    for w in machines:                             # fill machines up to their degree with other jobs
        others = [u for u in jobs if u not in S and (u, w) not in edges]
        rng.shuffle(others)
        for u in others[:max(0, deg[w] - load[w])]:
            edges.add((u, w))
    for u in jobs:                                 # every job needs at least one machine
        if not any(e[0] == u for e in edges):
            edges.add((u, rng.choice(Q if u in S else machines)))
    edges = sorted(edges)
    var = {e: i + 1 for i, e in enumerate(edges)}
    raw = [tuple(var[e] for e in edges if e[0] == u) for u in jobs]
    for w in machines:
        raw += V62.enc_subset([var[e] for e in edges if e[1] == w], k, None)
    model = {var[(u, perm[u])] for u in jobs} if sat else None
    xs = list(range(1, len(var) + 1))
    for _ in range(noise * a):
        while True:
            cl = tuple(v if rng.random() < 0.5 else -v for v in rng.sample(xs, 3))
            if model is None or any((l > 0) == (abs(l) in model) for l in cl):
                raw.append(cl)
                break
    return raw


def panel():
    rng = random.Random(SEED)
    return [(a, k, nz, s, sat, sched(rng, k, a, nz, sat))
            for a in (100, 200, 400) for k in (2, 3) for nz in (0, 1, 2) for s in range(2) for sat in (False, True)]


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [dict(a=a, k=k, noise=nz, seed=s, truth=sat, clauses=len(raw),
                 sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())))
            for a, k, nz, s, sat, raw in panel()]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), seed=SEED, inputs=rows), indent=1))
    print(f'froze {len(rows)} instances')


def main():
    import experiments.claude_v48_ordered_certified as V48
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    log = open(OUT / 'run.jsonl', 'w')

    def emit(row):
        rows.append(row)
        log.write(json.dumps(row) + '\n')
        log.flush()
        print(json.dumps(row), flush=True)
    for (a, k, nz, s, sat, raw), m in zip(panel(), json.loads(MANIFEST.read_text())['inputs']):
        assert source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())) == m['sha256']
        row = dict(set='new', name=f'a{a}_k{k}_n{nz}_{s}', noise=nz, truth=sat)
        for tag, r in (('v74', route), ('v70', V70.route), ('v48', V48.route)):
            t = trial([tuple(c) for c in raw], sat, r, cutoff=True)
            row[tag] = t['answer'] is not None
            row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
        emit(row)
    for (f, k, n, raw, truth), m in zip(V62.instances(), json.loads(V62.MANIFEST.read_text())['inputs']):
        t = trial([tuple(c) for c in raw], truth, route, cutoff=True)
        emit(dict(set='v62', name=f'{f}_{k}_{n}', truth=truth, v74=t['answer'] is not None, v74_cpu=round(t['cpu_seconds'], 3)))
    for src, insts in (('v69', V69.instances()), ('fresh', V70.fresh())):
        for a, k, nz, s, sat, raw in insts:
            t = trial([tuple(c) for c in raw], sat, route, cutoff=True)
            emit(dict(set=src, name=f'a{a}_k{k}_n{nz}_{s}', truth=sat, v74=t['answer'] is not None,
                      v74_cpu=round(t['cpu_seconds'], 3)))
    log.close()
    r70 = {(r['set'], r['name']): r['v70'] for r in json.loads((V70.OUT / 'run.json').read_text())['rows']}
    new = [r for r in rows if r['set'] == 'new']
    s = dict(new={f'noise{nz}': dict(unsat=sum(not r['truth'] and r['noise'] == nz for r in new),
                                     v74=sum(r['v74'] for r in new if not r['truth'] and r['noise'] == nz),
                                     v70=sum(r['v70'] for r in new if not r['truth'] and r['noise'] == nz),
                                     v48=sum(r['v48'] for r in new if not r['truth'] and r['noise'] == nz))
                  for nz in (0, 1, 2)},
             new_sat_certified=sum(r['v74'] or r['v70'] for r in new if r['truth']),
             regression={src: dict(v74=sum(r['v74'] for r in rows if r['set'] == src and not r['truth']),
                                   v70=sum(bool(r70.get((src, r['name']))) for r in rows if r['set'] == src and not r['truth']),
                                   unsat=sum(r['set'] == src and not r['truth'] for r in rows))
                         for src in ('v62', 'v69', 'fresh')},
             sat_certified=sum(r['v74'] for r in rows if r['truth']))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else main()
