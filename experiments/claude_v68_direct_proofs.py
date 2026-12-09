"""V68: direct per-hole proofs for counter comparisons (capacity-k Hall).

V66's remaining misses are single per-hole refutations -- source at-most-c
counter + checker at-least-(c+1) counter over V -- that CDCL does not finish
(|V| = 161-321, c = 4-5). Such refutations have short resolution proofs that
follow the counters' structure. Here the prover builds them:
  * the checker's counter is either `sequential` (V62.at_least) or `tree`
    (an at-least totalizer over V in the same order, balanced split: node
    register r_j = "at least j of the node's leaves", clauses
    (-r_{i+j+1} v a_{i+1} v b_{j+1}) with a_{p+1}, b_{q+1} false and a_0, b_0
    true; root unit r_{c+1}). Both are built by the CHECKER and both have the
    extension property (registers set to the true counts satisfy them), so a
    refutation still proves at-most-c(V).
  * support(a) of a source auxiliary a = the V-variables it counts, from the
    clauses with exactly one positive literal a (fixpoint over
    support(neg literals)); support of a checker register = its prefix / leaf
    range.
  * for each checker register t, in order of growing support and level, and
    each source auxiliary a with support(a) == support(t), add the lemma
    (-t v a) if it is RUP (V18 engine); then add (-t) where RUP; finally ().
    If () is not RUP, V36's CDCL runs on the problem with the lemmas already
    added (the lemmas stay a valid RUP prefix).
The certificate is V66's with an optional hole field `counter` ('sequential'
default, or 'tree'); V18.check verifies every proof. Inputs: V62's frozen
panel. Comparator: V66. 10 CPU s each via trial().

Run from the repository root: python3 -m experiments.claude_v68_direct_proofs
Written by Opus (Claude Opus 5.5) for todo.md task V68.
"""
from collections import Counter, defaultdict, deque
import json
from pathlib import Path

import experiments.claude_v18_fast_rup as V18
import experiments.claude_v36_cdcl_rup as V36
import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v66_hole_reuse as V66
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v68-direct-proofs')


def tree_at_least(vs, c, top):
    """Checker-built at-least-c totalizer over vs on fresh variables > top; returns (clauses, registers)."""
    nxt = [top]
    out, regs = [], []                      # regs: (support frozenset, level j (1-based), var)

    def build(xs):
        if len(xs) == 1:
            return [xs[0]]
        a, b = build(xs[:len(xs) // 2]), build(xs[len(xs) // 2:])
        r = []
        for _ in range(min(len(a) + len(b), c)):
            nxt[0] += 1
            r.append(nxt[0])
        sup = frozenset(xs)
        for j, v in enumerate(r):
            regs.append((sup, j + 1, v))
        for i in range(len(a) + 1):
            for j in range(len(b) + 1):
                n = i + j + 1
                if n > len(r):
                    continue
                cl = [-r[n - 1]]
                if i < len(a):
                    cl.append(a[i])
                if j < len(b):
                    cl.append(b[j])
                if len(cl) == 1:
                    continue                # i = len(a), j = len(b): r_n with n > |leaves|, excluded above
                out.append(tuple(cl))
        return r
    root = build(list(vs))
    if len(root) < c:
        return [()], regs                   # fewer than c leaves: at-least-c is unsatisfiable by itself
    out.append((root[c - 1],))
    return out, regs


def seq_regs(vs, c, top):
    n = len(vs)
    return [(frozenset(vs[:i + 1]), j + 1, top + i * c + j + 1) for i in range(n) for j in range(c)]


def problem(local, vs, c, counter):
    top = max(abs(l) for cl in local for l in cl)
    if counter == 'tree':
        cl, regs = tree_at_least(list(vs), c + 1, top)
    else:
        cl, regs = V62.at_least(list(vs), c + 1, top), seq_regs(list(vs), c + 1, top)
    return [tuple(x) for x in local] + [tuple(x) for x in cl], regs


def supports(local, vs):
    sup = {v: frozenset((v,)) for v in vs}
    defs = defaultdict(list)
    for cl in local:
        pos = [l for l in cl if l > 0]
        if len(pos) == 1 and pos[0] not in sup:
            defs[pos[0]].append([-l for l in cl if l < 0])
    changed = True
    while changed:
        changed = False
        for a, bodies in defs.items():
            s = set(sup.get(a, ()))
            for body in bodies:
                for v in body:
                    s |= sup.get(v, frozenset())
            if s and frozenset(s) != sup.get(a):
                sup[a] = frozenset(s)
                changed = True
    return {a: s for a, s in sup.items() if a not in set(vs)}


def direct_proof(local, vs, c, counter, work=None, fallback=True):
    prob, regs = problem(local, vs, c, counter)
    cnf = [tuple(x) for x in R.physical_normalize(prob, Counter())]
    if () in cnf:
        return [()]
    sup = supports(local, vs)
    by_sup = defaultdict(list)
    for a, s in sup.items():
        by_sup[s].append(a)
    e = V18.Engine(cnf)
    proof = []
    for s, j, t in sorted(regs, key=lambda r: (len(r[0]), r[1])):
        for a in sorted(by_sup.get(s, ())):
            lem = (-t, a)
            if e.rup(lem):
                e.add(lem)
                proof.append(lem)
        if e.rup((-t,)):
            e.add((-t,))
            proof.append((-t,))
    if e.rup(()):
        proof.append(())
        if work is not None:
            work['v68_direct'] += 1
        return proof
    if not fallback:
        return None
    status, rest = V36.cdcl(cnf + proof, Counter())
    if status != 'UNSAT':
        return None
    if work is not None:
        work['v68_fallback'] += 1
    return proof + [tuple(x) for x in rest]


def hole_ok(h):
    prob, _ = problem(h['local'], h['vars'], h['c'], h.get('counter', 'sequential'))
    cnf = [tuple(x) for x in R.physical_normalize(prob, Counter())]
    return V18.check(cnf, [tuple(l) for l in h['proof']])[0]


def check(cnf, cert):
    clauses = {frozenset(c) for c in cnf}
    seen = set()
    for p in cert['pigeons']:
        vs = {abs(l) for l in p}
        if frozenset(p) not in clauses or len(vs) != len(p) or vs & seen or any(l < 0 for l in p):
            return False
        seen |= vs
    holes = cert['holes']
    covered, total = set(), 0
    for h in holes:
        if h['c'] < 1 or any(frozenset(cl) not in clauses for cl in h['local']):
            return False
        if 'proof' in h:
            if not hole_ok(h):
                return False
        else:
            r = h.get('ref')
            if not isinstance(r, int) or not 0 <= r < len(holes) or 'proof' not in holes[r] \
                    or holes[r]['c'] != h['c'] or holes[r].get('counter', 'sequential') != h.get('counter', 'sequential') \
                    or V66.canon(holes[r]['vars'], holes[r]['local']) != V66.canon(h['vars'], h['local']):
                return False
        if h.get('carrier'):
            if 'proof' not in h:
                return False
            continue
        covered |= set(h['vars'])
        total += h['c']
    if any(l not in covered for p in cert['pigeons'] for l in p):
        return False
    return total < len(cert['pigeons'])


def capacity(local, vs, work):
    """Smallest c with a proof: direct proofs with both checker counters first, then CDCL."""
    for c in range(1, min(len(vs), 9)):
        for counter in ('sequential', 'tree'):
            proof = direct_proof(local, vs, c, counter, work, fallback=False)
            if proof is not None:
                return c, counter, proof
        proof = direct_proof(local, vs, c, 'sequential', work, fallback=True)
        if proof is not None:
            return c, 'sequential', proof
    return None


def find(cnf, work=None):
    """V66.find with direct proofs (falling back to CDCL inside direct_proof)."""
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
    if cert is None or not check(cnf, cert):
        return None, None
    work['v68_proof_lines'] += sum(len(h.get('proof', ())) for h in cert['holes'])
    work['step_v68_capacity'] += 1
    return False, None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    man = json.loads(V62.MANIFEST.read_text())['inputs']
    v66 = {(r['family'], r['k'], r['size']): r for r in json.loads((V66.OUT / 'run.json').read_text())['rows']}
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for (f, k, n, raw, truth), m in zip(V62.instances(), man):
            assert source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())) == m['sha256']
            t = trial([tuple(c) for c in raw], truth, route, cutoff=True)
            b = v66[(f, k, n)]
            row = dict(family=f, k=k, size=n, truth=truth, clauses=len(raw), v68=t['answer'] is not None,
                       v68_cpu=round(t['cpu_seconds'], 3), direct=t['work'].get('v68_direct', 0),
                       fallback=t['work'].get('v68_fallback', 0), lines=t['work'].get('v68_proof_lines', 0),
                       v66=b['v66'], v66_cpu=b['v66_cpu'])
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for f in dict.fromkeys(r['family'] for r in rows):
        for k in (2, 3, 4, 5):
            g = [r for r in rows if r['family'] == f and r['k'] == k]
            if g:
                s[f'{f}|k{k}'] = dict(sizes=[r['size'] for r in g], v68=[int(r['v68']) for r in g],
                                      v66=[int(r['v66']) for r in g])
    s['unsat_decided'] = dict(v68=sum(r['v68'] for r in rows if not r['truth']),
                              v66=sum(r['v66'] for r in rows if not r['truth']), n=sum(not r['truth'] for r in rows))
    s['sat_certified'] = sum(r['v68'] for r in rows if r['truth'])
    s['direct_vs_fallback'] = dict(direct=sum(r['direct'] for r in rows), fallback=sum(r['fallback'] for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
