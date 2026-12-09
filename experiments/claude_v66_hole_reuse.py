"""V66: proof reuse across isomorphic holes (capacity-k Hall, V62).

V62 refutes every hole separately, although the holes of a weak PHP instance
are identical up to renaming. Canonical form of a hole (V, local): V's
variables get indices 1..|V| in the given order, every other variable the
next index at its first occurrence scanning `local` in order (clauses and
literals in order); `canon` is the tuple of renamed clauses. If two holes
have equal canonical forms (and equal |V|, c), there is a bijection sigma of
variables with local_B = sigma(local_A) and V_B = sigma(V_A) position by
position; the checker's at-least-(c+1) counter is built from V by position,
so hole_problem(B) = sigma'(hole_problem(A)) and A's refutation proves B
unsatisfiable. The checker therefore verifies a reusing hole by recomputing
both canonical forms and comparing them -- the proof is not renamed and
nothing is trusted.
Certificate: as V62, but a hole may carry `ref` (index of a hole in the same
certificate that carries a proof) instead of `proof`. A hole marked `carrier`
only holds a proof referenced by others: its proof is checked, but it covers
no pigeon literal and its capacity is not counted.
Inputs: V62's frozen panel (118 instances, hashes checked). Comparator: V62.
10 CPU s each via trial().

Run from the repository root: python3 -m experiments.claude_v66_hole_reuse
Written by Opus (Claude Opus 5.5) for todo.md task V66.
"""
from collections import Counter, defaultdict, deque
import json
from pathlib import Path

import experiments.claude_v18_fast_rup as V18
import experiments.claude_v62_encoded_capacity as V62
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v66-hole-reuse')


def canon(vs, local):
    idx = {v: i + 1 for i, v in enumerate(vs)}
    out = []
    for c in local:
        row = []
        for l in c:
            v = abs(l)
            if v not in idx:
                idx[v] = len(idx) + 1
            row.append(idx[v] if l > 0 else -idx[v])
        out.append(tuple(row))
    return len(vs), tuple(out)


def check(cnf, cert):
    clauses = {frozenset(c) for c in cnf}
    seen = set()
    for p in cert['pigeons']:
        vs = {abs(l) for l in p}
        if frozenset(p) not in clauses or len(vs) != len(p) or vs & seen or any(l < 0 for l in p):
            return False
        seen |= vs
    holes = cert['holes']
    in_holes = set()
    for h in holes:
        if h['c'] < 1 or any(frozenset(cl) not in clauses for cl in h['local']):
            return False
        if 'proof' in h:
            prob = [tuple(c) for c in R.physical_normalize(V62.hole_problem(h['local'], h['vars'], h['c']), Counter())]
            if not V18.check(prob, [tuple(l) for l in h['proof']])[0]:
                return False
        else:
            r = h.get('ref')
            if not isinstance(r, int) or not 0 <= r < len(holes) or 'proof' not in holes[r] \
                    or holes[r]['c'] != h['c'] or canon(holes[r]['vars'], holes[r]['local']) != canon(h['vars'], h['local']):
                return False
        if h.get('carrier'):
            if 'proof' not in h:
                return False
            continue
        in_holes |= set(h['vars'])
    if any(l not in in_holes for p in cert['pigeons'] for l in p):
        return False
    return sum(h['c'] for h in holes if not h.get('carrier')) < len(cert['pigeons'])


def find(cnf, work=None):
    """V62.find with one refutation per canonical class."""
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
        if i not in pigset:
            for l in c[1:]:
                parent[root(abs(l))] = root(abs(c[0]))
    comp_clauses = defaultdict(list)
    for i, c in enumerate(cnf):
        if i not in pigset and c:
            comp_clauses[root(abs(c[0]))].append(c)
    comp_vars = defaultdict(set)
    for v in pvars:
        comp_vars[root(v)].add(v)
    holes, classes = [], {}
    for r in sorted(comp_vars, key=lambda r: min(comp_vars[r])):
        vs, local = sorted(comp_vars[r]), comp_clauses.get(r)
        if not local or len(vs) < 2:
            continue
        key = canon(vs, local)
        if key in classes:
            rep = classes[key]
            if rep is not None:
                holes.append(dict(vars=vs, c=holes[rep]['c'], local=[list(x) for x in local], ref=rep))
                if work is not None:
                    work['v66_reused'] += 1
            continue
        classes[key] = None
        for c in range(1, min(len(vs), 9)):
            proof = V62.refute(V62.hole_problem(local, vs, c), V62.PER_HOLE)
            if proof is not None:
                classes[key] = len(holes)
                holes.append(dict(vars=vs, c=c, local=[list(x) for x in local], proof=[list(x) for x in proof]))
                if work is not None:
                    work['v66_proved'] += 1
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
    keep = sorted(H | {holes[h]['ref'] for h in H if 'ref' in holes[h]})     # representatives travel along
    pos = {h: i for i, h in enumerate(keep)}
    out = []
    for h in keep:
        d = dict(holes[h])
        if 'ref' in d:
            d['ref'] = pos[d['ref']]
        if h not in H:
            d['carrier'] = True                      # carries a proof for others; not counted
        out.append(d)
    return dict(pigeons=[list(cnf[u]) for u in sorted(S)], holes=out)


def route(raw, work):
    cnf = [tuple(c) for c in raw]
    cert = find(cnf, work)
    if cert is None or not check(cnf, cert):
        return None, None
    work['step_v66_capacity'] += 1
    return False, None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    man = json.loads(V62.MANIFEST.read_text())['inputs']
    v62 = {(r['family'], r['k'], r['size']): r for r in json.loads((V62.OUT / 'run.json').read_text())['rows']}
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for (f, k, n, raw, truth), m in zip(V62.instances(), man):
            assert source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())) == m['sha256']
            t = trial([tuple(c) for c in raw], truth, route, cutoff=True)
            b = v62[(f, k, n)]
            row = dict(family=f, k=k, size=n, truth=truth, clauses=len(raw), v66=t['answer'] is not None,
                       v66_cpu=round(t['cpu_seconds'], 3), proved=t['work'].get('v66_proved', 0),
                       reused=t['work'].get('v66_reused', 0), v62=b['v62'], v62_cpu=b['v62_cpu'])
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for f in dict.fromkeys(r['family'] for r in rows):
        for k in (2, 3, 4, 5):
            g = [r for r in rows if r['family'] == f and r['k'] == k]
            if g:
                s[f'{f}|k{k}'] = dict(sizes=[r['size'] for r in g], v66=[int(r['v66']) for r in g],
                                      v62=[int(r['v62']) for r in g])
    s['unsat_decided'] = dict(v66=sum(r['v66'] for r in rows if not r['truth']),
                              v62=sum(r['v62'] for r in rows if not r['truth']), n=sum(not r['truth'] for r in rows))
    s['sat_certified'] = sum(r['v66'] for r in rows if r['truth'])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
