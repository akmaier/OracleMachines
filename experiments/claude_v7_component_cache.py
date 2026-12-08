"""V7: reusable work across different source queries -- warm versus cold component caching.

Decision procedure (per source, the same in every arm): R1's separator S
(find_separator on the primal graph), the components of the primal graph
minus S, and for every boundary value beta of S: separator-only clauses
evaluated, then each component's message "SAT under beta?". The source is SAT
iff some beta passes every check; the SAT model (boundary + component
models, default false) is checked on the original clauses, and every
verdict is compared with V3's Z3 truth.

A component's messages are its full boundary table Rel (2^|B_c| DPLL calls on
a miss, B_c = the separator variables it touches). Cache key (V6, Theorem 3):
  * a colour-refinement signature over the literal/clause incidence graph
    (boundary literals coloured apart; a literal and its complement linked),
    which is invariant under signed renamings fixing the boundary set;
  * a HIT requires an explicit signed renaming phi built from the colours
    (consistent on complements, boundary to boundary) with phi(C) = C' as
    clause sets -- verified, then Rel and models are transported through phi.
    A signature match whose renaming cannot be built or fails verification is
    a charged near-miss and the component is recomputed.
Arms:
  * cold  -- empty cache at every query (within-query reuse still allowed);
  * warm  -- one cache across queries, unbounded;
  * warm_capped -- LRU cache capped at a quarter of the warm arm's peak bytes.
Orders: panel order (each base followed by its signed mate), reversed, a
seeded shuffle, and mates separated (all bases, then all mates).
Adversarial near-match (V6): every cached component is also queried in a
mutated form -- one literal's sign flipped in one clause -- whose signature
collides with the original's in the given number of cases; a hit there would
be a false merge.
Reported per arm and order: CPU (key construction, matching, verification
and misses all charged), first-query cost, break-even query count against
cold, hits, near-misses, peak cache bytes (pickled), verified decisions.

Inputs: V3's frozen panel (claude_v3_transfer_panel.inputs()), the sources
where find_separator returns a separator.

Run from the repository root: python3 -m experiments.claude_v7_component_cache
Written by Opus (Claude Opus 5.5) for todo.md task V7.
"""
from collections import Counter, OrderedDict
from itertools import product
import json
from pathlib import Path
import pickle
import random
import time

import networkx as nx

import experiments.claude_v3_transfer_panel as V3
import experiments.cnf_two_center_router as R
from experiments.claude_b1_separators import primal
from experiments.claude_b2_separator_decide import dpll_model
from experiments.claude_r1_separator_clauses import find_separator

OUT = Path('experiments/results/claude-v7-component-cache')


def signature(clauses, boundary):
    """Colour refinement on literals and clauses; returns (signature, literal colours)."""
    lits = sorted({l for c in clauses for l in c} | {-l for c in clauses for l in c})
    col = {l: ('B' if abs(l) in boundary else 'I') for l in lits}
    ccol = {i: str(len(c)) for i, c in enumerate(clauses)}
    occ = {l: [] for l in lits}
    for i, c in enumerate(clauses):
        for l in c:
            occ[l].append(i)
    for _ in range(len(lits) + 1):
        nc = {i: hash((ccol[i], tuple(sorted(col[l] for l in c)))) for i, c in enumerate(clauses)}
        nl = {l: hash((col[l], col[-l], tuple(sorted(nc[i] for i in occ[l])))) for l in lits}
        if len(set(nl.values())) == len(set(col.values())) and len(set(nc.values())) == len(set(ccol.values())):
            col, ccol = nl, nc
            break
        col, ccol = nl, nc
    sig = hash((tuple(sorted(Counter(col.values()).items())), tuple(sorted(Counter(ccol.values()).items()))))
    return sig, col


def renaming(q, entry):
    """phi: query variable -> signed entry variable, from unique colours; verified phi(C) = C'."""
    by_col = {}
    for l, c in entry['col'].items():
        by_col.setdefault(c, []).append(l)
    phi = {}
    for l, c in q['col'].items():
        if l < 0:
            continue
        cand = by_col.get(c, [])
        if len(cand) != 1:
            return None
        m = cand[0]
        if (abs(l) in q['boundary']) != (abs(m) in entry['boundary']):
            return None
        phi[l] = m
    if len({abs(m) for m in phi.values()}) != len(phi):
        return None
    mapped = {frozenset((phi[abs(l)] if l > 0 else -phi[abs(l)]) for l in c) for c in q['clauses']}
    return phi if mapped == entry['clause_set'] else None


def table(clauses, boundary):
    out = {}
    for bits in product((False, True), repeat=len(boundary)):
        units = [(v if b else -v,) for v, b in zip(boundary, bits)]
        out[bits] = dpll_model(list(clauses) + units)
    return out


class Cache:
    def __init__(self, cap=None):
        self.d, self.cap, self.c = OrderedDict(), cap, Counter()
        self.bytes = 0

    def size(self):
        return len(pickle.dumps(list(self.d.values())))

    def get(self, clauses, boundary):
        sig, col = signature(clauses, set(boundary))
        q = dict(clauses=clauses, boundary=set(boundary), col=col)
        for key in [k for k in self.d if k[0] == sig]:
            e = self.d[key]
            phi = renaming(q, e)
            if phi is None:
                self.c['near_miss'] += 1
                continue
            self.d.move_to_end(key)
            self.c['hit'] += 1
            return e, phi
        self.c['miss'] += 1
        e = dict(clause_set={frozenset(c) for c in clauses}, col=col, boundary=set(boundary),
                 order=list(boundary), table=table(clauses, boundary))
        self.d[(sig, len(self.d), time.process_time())] = e
        if self.cap is not None:
            while self.d and self.size() > self.cap:
                self.d.popitem(last=False)
                self.c['evicted'] += 1
        return e, {v: v for v in boundary} | {abs(l): abs(l) for c in clauses for l in c}


def decide(raw, cache):
    cnf = R.physical_normalize(raw, Counter())
    if any(len(c) == 0 for c in cnf):
        return False, None
    g = primal(cnf)
    sep = find_separator(g)
    if sep is None:
        return None, None
    S = set(sep)
    comps = [sorted(c) for c in nx.connected_components(g.subgraph(v for v in g.nodes if v not in S))]
    parts = []
    for comp in comps:
        cl = [c for c in cnf if {abs(l) for l in c} & set(comp)]
        bnd = sorted({abs(l) for c in cl for l in c} & S)
        e, phi = cache.get(cl, bnd)
        parts.append((cl, bnd, e, phi))
    sep_cl = [c for c in cnf if {abs(l) for l in c} <= S]
    for bits in product((False, True), repeat=len(sep)):
        val = dict(zip(sep, bits))
        if any(not any(val[abs(l)] == (l > 0) for l in c) for c in sep_cl):
            continue
        model, ok = dict(val), True
        for cl, bnd, e, phi in parts:
            ebits = []
            for v in e['order']:
                q = next(u for u in bnd if abs(phi[u]) == v)          # query boundary var mapped onto v
                ebits.append(val[q] if phi[q] > 0 else not val[q])
            m = e['table'][tuple(ebits)]
            if m is None:
                ok = False
                break
            inv = {abs(w): (u, w > 0) for u, w in phi.items()}
            for l in m:
                if abs(l) in inv:
                    u, pos = inv[abs(l)]
                    if u not in S:
                        model[u] = (l > 0) == pos
        if ok:
            for c in raw:
                for l in c:
                    model.setdefault(abs(l), False)
            assert all(any(model[abs(l)] == (l > 0) for l in c) for c in raw), 'lifted model fails'
            return True, model
    return False, None


def run(order, arm, cap=None, near=False):
    cache = Cache(cap) if arm != 'cold' else None
    rows, peak = [], 0
    for x in order:
        c = cache if cache is not None else Cache()
        t0 = time.process_time()
        before = Counter(c.c)
        verdict, _ = decide(x['raw'], c)
        cpu = time.process_time() - t0
        assert verdict == x['truth'], (x['name'], verdict)
        d = c.c - before
        rows.append(dict(name=x['name'], cpu=cpu, hit=d['hit'], miss=d['miss'], near_miss=d['near_miss']))
        if cache is not None:
            peak = max(peak, cache.size())
    out = dict(cpu_total=round(sum(r['cpu'] for r in rows), 3), first_query_cpu=round(rows[0]['cpu'], 4),
               hits=sum(r['hit'] for r in rows), misses=sum(r['miss'] for r in rows),
               near_misses=sum(r['near_miss'] for r in rows), peak_bytes=peak,
               evicted=cache.c['evicted'] if cache else 0, decisions=len(rows))
    if near and cache is not None:
        # Adversarial near-matches (V6): flip one literal in one clause of each cached component.
        rng = random.Random(1)
        stats = Counter()
        for e in list(cache.d.values()):
            cl = [sorted(c, key=abs) for c in e['clause_set']]
            i = rng.randrange(len(cl))
            j = rng.randrange(len(cl[i]))
            cl[i][j] = -cl[i][j]
            mutated = [tuple(c) for c in cl]
            if {frozenset(c) for c in mutated} == e['clause_set']:
                continue
            stats['queries'] += 1
            sig, col = signature(mutated, e['boundary'])
            q = dict(clauses=mutated, boundary=e['boundary'], col=col)
            same = [k for k in cache.d if k[0] == sig]
            if not same:
                continue
            stats['signature_collisions'] += 1
            true_rel = {b: m is not None for b, m in table(mutated, e['order']).items()}
            for k in same:
                other = cache.d[k]
                phi = renaming(q, other)
                if phi is not None:
                    stats['verified_renamings'] += 1      # a true isomorphism (V6, Theorem 3)
                    continue
                stats['rejected_by_verification'] += 1
                # Would a signature-only key have merged wrongly? Compare Rel in the entry's own order
                # when both sides use the same boundary variables (identity map), else count as unknown.
                if other['order'] == e['order']:
                    stats['signature_only_false_merge'] += true_rel != {b: m is not None
                                                                        for b, m in other['table'].items()}
        out['near_match'] = dict(stats)
    return out, rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    truth = {r['name']: r['truth'] for r in json.loads((V3.OUT / 'run.json').read_text())['rows']}
    xs = []
    for x in V3.inputs()[0]:
        g = primal(R.physical_normalize(x['raw'], Counter()))
        if find_separator(g) is not None:
            xs.append(dict(x, truth=truth[x['name']]))
    orders = {'panel': xs, 'reversed': xs[::-1], 'shuffled': random.Random(20261208).sample(xs, len(xs)),
              'mates_separated': [x for x in xs if x['shuffle'] is None] + [x for x in xs if x['shuffle'] is not None]}
    result = dict(inputs=len(xs), families=dict(Counter(x['family'] for x in xs)), arms={})
    for oname, order in orders.items():
        cold, crow = run(order, 'cold')
        warm, wrow = run(order, 'warm', near=True)
        capped, _ = run(order, 'warm_capped', cap=max(1, warm['peak_bytes'] // 4))
        acc_c = acc_w = 0
        breakeven = None
        for i, (a, b) in enumerate(zip(crow, wrow)):
            acc_c += a['cpu']
            acc_w += b['cpu']
            if breakeven is None and i > 0 and acc_w <= acc_c:
                breakeven = i + 1
        warm['break_even_queries'] = breakeven
        result['arms'][oname] = dict(cold=cold, warm=warm, warm_capped=capped)
        print(json.dumps({oname: result['arms'][oname]}), flush=True)
    (OUT / 'run.json').write_text(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
