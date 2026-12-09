"""V70: noise-robust capacity holes.

V69: random noise clauses over the slot variables merge the hole components
of V62 / V66 / V68 (a hole = connected component of the non-pigeon clauses),
so V66 decided 0 / 24 noisy timetabling instances. Here components are built
  1. through clauses containing an auxiliary (non-pigeon) variable;
  2. then through all-negative pigeon-variable clauses of length >= 3 whose
     variable pairs each occur in at least two such clauses (a subset family
     repeats every pair; a random noise clause almost never does), except one
     that would merge two components each carrying auxiliaries; all-negative
     binary clauses (conflicts) are listed only inside one component, never
     joined through;
  pigeon-variable-only clauses with a positive literal are noise and are not
  joined or listed.
`local` is still a subset of the source clauses, so the certificate and its
check are V68's, unchanged (sound whatever is dropped). Proofs: V68's direct
counter-comparison proofs with CDCL fallback; reuse across isomorphic holes.
Inputs: V69's frozen panel -- NOT held-out for V70: the rule was designed
after V69's results and piloted on its seed-0 instances --; a fresh
timetabling panel from V69's generator with seed 20261270 (the held-out
test, frozen before the full run); V62's frozen panel (regression).
Comparators: V66 (V69 run), V68 (V62 run), V48's dispatch on the fresh panel.
10 CPU s each via trial().

Run from the repository root:
  python3 -m experiments.claude_v70_robust_holes --freeze   (fresh panel; once; commit)
  python3 -m experiments.claude_v70_robust_holes
Written by Opus (Claude Opus 5.5) for todo.md task V70.
"""
from collections import Counter, defaultdict, deque
import json
from pathlib import Path

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v66_hole_reuse as V66
import experiments.claude_v68_direct_proofs as V68
import experiments.claude_v69_timetabling as V69
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v70-robust-holes')
MANIFEST = OUT / 'manifest.json'
FRESH_SEED = 20261270


def fresh():
    import random
    rng = random.Random(FRESH_SEED)
    return [(a, k, nz, s, sat, V69.instance(rng, a, k, nz, sat))
            for a in (60, 120, 240) for k in (2, 3) for nz in (0, 1, 2) for s in range(2) for sat in (False, True)]


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [dict(a=a, k=k, noise=nz, seed=s, truth=sat, clauses=len(raw),
                 sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())))
            for a, k, nz, s, sat, raw in fresh()]
    import time
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), seed=FRESH_SEED, inputs=rows),
                                   indent=1))
    print(f'froze {len(rows)} instances')
capacity = V68.capacity


def find(cnf, work=None):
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
        if len(roots & aux_comp) >= 2 or any(pair[(a, b)] < 2 for x, a in enumerate(vs) for b in vs[x + 1:]):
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


def route(raw, work):
    cnf = [tuple(c) for c in raw]
    cert = find(cnf, work)
    if cert is None or not V68.check(cnf, cert):
        return None, None
    work['step_v70_capacity'] += 1
    return False, None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    log = open(OUT / 'run.jsonl', 'w')
    m69 = json.loads(V69.MANIFEST.read_text())['inputs']
    r69 = {(r['a'], r['k'], r['noise'], r['seed'], r['truth']): r
           for r in json.loads((V69.OUT / 'run.json').read_text())['rows']}
    for (a, k, nz, s, sat, raw), m in zip(V69.instances(), m69):
        assert source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())) == m['sha256']
        t = trial([tuple(c) for c in raw], sat, route, cutoff=True)
        b = r69[(a, k, nz, s, sat)]
        row = dict(set='v69', name=f'a{a}_k{k}_n{nz}_{s}', noise=nz, truth=sat, v70=t['answer'] is not None,
                   v70_cpu=round(t['cpu_seconds'], 3), base=b['v66'], v48=b['v48'],
                   noise_mixed=t['work'].get('v70_noise_mixed', 0), noise_bridge=t['work'].get('v70_noise_bridge', 0))
        rows.append(row)
        log.write(json.dumps(row) + '\n')
        log.flush()
        print(json.dumps(row), flush=True)
    import experiments.claude_v48_ordered_certified as V48
    mf = json.loads(MANIFEST.read_text())['inputs']
    for (a, k, nz, s, sat, raw), m in zip(fresh(), mf):
        assert source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())) == m['sha256']
        t = trial([tuple(c) for c in raw], sat, route, cutoff=True)
        t48 = trial([tuple(c) for c in raw], sat, V48.route, cutoff=True)
        row = dict(set='fresh', name=f'a{a}_k{k}_n{nz}_{s}', noise=nz, truth=sat, v70=t['answer'] is not None,
                   v70_cpu=round(t['cpu_seconds'], 3), v48=t48['answer'] is not None, v48_cpu=round(t48['cpu_seconds'], 3))
        rows.append(row)
        log.write(json.dumps(row) + '\n')
        log.flush()
        print(json.dumps(row), flush=True)
    m62 = json.loads(V62.MANIFEST.read_text())['inputs']
    p68 = V68.OUT / 'run.json'
    r68 = {(r['family'], r['k'], r['size']): r for r in json.loads(p68.read_text())['rows']} if p68.exists() else {}
    for (f, k, n, raw, truth), m in zip(V62.instances(), m62):
        assert source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())) == m['sha256']
        t = trial([tuple(c) for c in raw], truth, route, cutoff=True)
        b = r68.get((f, k, n), {})
        row = dict(set='v62', name=f'{f}_{k}_{n}', truth=truth, v70=t['answer'] is not None,
                   v70_cpu=round(t['cpu_seconds'], 3), base=b.get('v68'))
        rows.append(row)
        log.write(json.dumps(row) + '\n')
        log.flush()
        print(json.dumps(row), flush=True)
    log.close()
    v = [r for r in rows if r['set'] == 'v69']
    w = [r for r in rows if r['set'] == 'v62']
    fr = [r for r in rows if r['set'] == 'fresh']
    s = dict(v69={f'noise{nz}': dict(unsat=sum(not r['truth'] and r['noise'] == nz for r in v),
                                     v70=sum(r['v70'] for r in v if not r['truth'] and r['noise'] == nz),
                                     v66=sum(r['base'] for r in v if not r['truth'] and r['noise'] == nz),
                                     v48=sum(r['v48'] for r in v if not r['truth'] and r['noise'] == nz))
                  for nz in (0, 1, 2)},
             fresh={f'noise{nz}': dict(unsat=sum(not r['truth'] and r['noise'] == nz for r in fr),
                                       v70=sum(r['v70'] for r in fr if not r['truth'] and r['noise'] == nz),
                                       v48=sum(r['v48'] for r in fr if not r['truth'] and r['noise'] == nz))
                    for nz in (0, 1, 2)},
             fresh_sat_v48=sum(r['v48'] for r in fr if r['truth']),
             v69_either_v70_or_v48=sum(r['v70'] or r['v48'] for r in v if not r['truth']),
             v62=dict(unsat=sum(not r['truth'] for r in w), v70=sum(r['v70'] for r in w if not r['truth']),
                      v68=sum(bool(r['base']) for r in w if not r['truth']),
                      lost_vs_v68=[r['name'] for r in w if not r['truth'] and r['base'] and not r['v70']]),
             sat_certified=sum(r['v70'] for r in rows if r['truth']))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    import sys
    freeze() if '--freeze' in sys.argv else main()
