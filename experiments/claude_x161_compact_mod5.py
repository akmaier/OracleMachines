"""X161: compact mod-5 transcripts: three bits per edge value, X147's global labelling search over bit patterns.

Instances: Tseitin mod 5 on random connected 3-regular graphs (X147's equations: verbatim / rowequiv / flipped), but each
edge value v in Z_5 is three bits (v & 1, v >> 1 & 1, v >> 2) and the three patterns of 5, 6, 7 are forbidden by three
width-3 clauses on the edge's bits; each equation by one clause per violating value tuple, negating every bit of the
tuple's patterns (width 3d); renamed, sign-flipped, shuffled. Truth: elimination mod 5 on the generator's equations.
Recovery with the map withheld:
  1. edge triples: variable triples carrying exactly three width-3 clauses on exactly those variables (the forbids);
     the five allowed patterns of the triple are the assignments not excluded by them
  2. other clauses are read as one negated pattern per triple whose three variables they contain (all or none), and
     grouped by the set of triples
  3. labelling (X147): only 20 of the 120 bijections pattern -> value are affine, so it is searched: seed a 3-edge group
     (first edge over the 6 coset representatives, second over all 120 bijections, third derived when its pattern is a
     bijective function of v1 + a v2), propagate through groups with one or two unlabelled edges
  4. each group's allowed tuples must be one hyperplane a.x = c (X147's fit); elimination mod 5 gives the transcript
Checker (standalone): each cited triple's three forbid clauses are source clauses and its labelling lists exactly the
five allowed patterns; each cited group's clauses are source clauses and exactly the violating tuples of its claimed
equation under the cited labellings; the weighted sum is 0 = nonzero. Controls: drop one group, change a multiplier,
swap two labels of a triple (non-affine for q = 5), remove one clause from a cited group. Comparator: V89 CDCL, 10 s.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x161_compact_mod5
Written by Opus (Claude Opus 5.5) for todo.md task X161.
"""
from collections import defaultdict
from itertools import combinations, permutations, product
import json
from pathlib import Path
import random
import time

import experiments.claude_x147_mod5_transcript as X147

OUT = Path('experiments/results/x161-compact-mod5')
Q = 5


def instance(n, seed, kind):
    rng = random.Random(seed)
    G = X147.regular3(n, rng)
    edges = sorted(tuple(sorted(e)) for e in G.edges())
    charge = {v: rng.randrange(Q) for v in G.nodes()}
    if sum(charge.values()) % Q == 0:
        charge[0] = (charge[0] + 1) % Q
    eqs = {v: ({i: (1 if e[0] == v else Q - 1) for i, e in enumerate(edges) if v in e}, charge[v]) for v in G.nodes()}
    if kind != 'verbatim':
        free = set(G.nodes())
        for v in rng.sample(sorted(G.nodes()), len(G)):
            if v not in free:
                continue
            nb = [w for w in G.neighbors(v) if w in free]
            if not nb:
                continue
            u = rng.choice(nb)
            free -= {v, u}
            k = rng.randrange(1, Q)
            rv, cv = eqs[v]
            ru, cu = eqs[u]
            row = dict(rv)
            for e, a in ru.items():
                row[e] = (row.get(e, 0) + k * a) % Q
            eqs[v] = ({e: a for e, a in row.items() if a}, (cv + k * cu) % Q)
    if kind == 'flipped':
        v0 = min(eqs)
        eqs[v0] = (eqs[v0][0], (eqs[v0][1] + 1) % Q)
    bit = lambda e, i: 3 * e + i + 1
    pat = lambda e, v: [bit(e, i) if (v >> i) & 1 else -bit(e, i) for i in range(3)]
    cnf = []
    for e in range(len(edges)):
        for v in (5, 6, 7):
            cnf.append(tuple(-l for l in pat(e, v)))
    for row, c in eqs.values():
        es = sorted(row)
        for vals in product(range(Q), repeat=len(es)):
            if sum(row[e] * a for e, a in zip(es, vals)) % Q != c:
                cnf.append(tuple(-l for e, a in zip(es, vals) for l in pat(e, a)))
    nv = 3 * len(edges)
    perm = list(range(1, nv + 1))
    rng.shuffle(perm)
    sign = {x: rng.choice((1, -1)) for x in range(1, nv + 1)}
    cnf = [tuple(sign[abs(l)] * perm[abs(l) - 1] * (1 if l > 0 else -1) for l in c) for c in cnf]
    rng.shuffle(cnf)
    return cnf, X147.consistent(list(eqs.values()), Q)


def triples(cnf):
    by = defaultdict(list)
    for c in cnf:
        if len(c) == 3:
            by[frozenset(abs(l) for l in c)].append(tuple(c))
    out = {}
    for vs, cl in by.items():
        if len(vs) == 3 and len(cl) == 3 and len(set(map(frozenset, cl))) == 3:
            vs_s = sorted(vs)
            excl = {tuple(-l for l in sorted(c, key=abs)) for c in cl}
            allowed = []
            for bits in product((1, -1), repeat=3):
                a = tuple(s * v for s, v in zip(bits, vs_s))
                if a not in excl:
                    allowed.append(a)
            if len(allowed) == 5:
                out[frozenset(vs)] = allowed
    return out


class Rec:
    def __init__(self, cnf):
        self.trip = triples(cnf)
        self.trip_of = {v: t for t in self.trip for v in t}
        forb = {frozenset(c) for c in cnf if len(c) == 3 and frozenset(abs(l) for l in c) in self.trip}
        self.groups = defaultdict(set)
        for c in cnf:
            fc = frozenset(c)
            if fc in forb:
                continue
            ts = {self.trip_of.get(abs(l)) for l in c}
            if None in ts or any(sum(abs(l) in t for l in c) != 3 for t in ts):
                continue
            self.groups[frozenset(ts)].add(fc)
        self.label = {}

    def table(self, key, order):
        bad = self.groups[key]
        out = []
        for pats in product(*[self.trip[t] for t in order]):
            if frozenset(-l for p in pats for l in p) not in bad:
                out.append(pats)
        return out

    def derive(self, key, last, known):
        order = list(known) + [last]
        allowed = self.table(key, order)
        if len(allowed) != Q ** (len(order) - 1):
            return False
        val = [{p: i for i, p in enumerate(self.label[t])} for t in known]
        pts = [(tuple(val[i][p] for i, p in enumerate(tup[:-1])), tup[-1]) for tup in allowed]
        for coefs in product(range(1, Q), repeat=len(known) - 1):
            a = (1,) + coefs
            m, ok = {}, True
            for v, p in pts:
                s = sum(x * y for x, y in zip(a, v)) % Q
                if m.setdefault(s, p) != p:
                    ok = False
                    break
            if ok and len(m) == Q and len(set(m.values())) == Q:
                self.label[last] = [m[s] for s in range(Q)]
                return True
        return False

    def seed(self, key):
        un = sorted((t for t in key if t not in self.label), key=lambda t: min(t))
        kn = [t for t in key if t in self.label]
        if len(un) == 3 and not kn:
            a = un[0]
            for r in X147.affine_reps(Q):
                self.label[a] = [self.trip[a][r[i]] for i in range(Q)]
                if self.seed(key):
                    return True
            self.label.pop(a, None)
            return False
        if len(un) != 2:
            return False
        b, c = un
        perms = X147.affine_reps(Q) if not kn else list(permutations(range(Q)))
        for p in perms:
            self.label[b] = [self.trip[b][p[i]] for i in range(Q)]
            if self.derive(key, c, kn + [b]):
                return True
        self.label.pop(b, None)
        return False

    def label_all(self):
        keys = sorted(self.groups, key=len)
        while True:
            progress = True
            while progress:
                progress = False
                for key in keys:
                    un = [t for t in key if t not in self.label]
                    if len(un) == 1 and self.derive(key, un[0], [t for t in key if t in self.label]):
                        progress = True
            cand = sorted((k for k in keys if sum(t not in self.label for t in k) == 2 and any(t in self.label for t in k)), key=len)
            cand += [k for k in keys if len(k) == 3 and all(t not in self.label for t in k)]
            if not any(self.seed(k) for k in cand):
                return

    def equation(self, key):
        order = sorted(key, key=lambda t: min(t))
        if any(t not in self.label for t in order):
            return None
        val = [{p: i for i, p in enumerate(self.label[t])} for t in order]
        allowed = [tuple(val[i][p] for i, p in enumerate(tup)) for tup in self.table(key, order)]
        d = len(order)
        if len(allowed) != Q ** (d - 1):
            return None
        t0 = allowed[0]
        a = X147.nullvec([[(x - y) % Q for x, y in zip(t, t0)] for t in allowed[1:]], d, Q)
        if a is None:
            return None
        c = sum(x * y for x, y in zip(a, t0)) % Q
        if any(sum(x * y for x, y in zip(a, t)) % Q != c for t in allowed):
            return None
        return dict(zip(order, a)), c


def recover(cnf):
    R = Rec(cnf)
    R.label_all()
    eqs = [(e[0], e[1], key) for key in R.groups for e in [R.equation(key)] if e]
    tid = {t: i for i, t in enumerate(R.label)}
    piv = {}
    for k, (row, c, _) in enumerate(eqs):
        r = {tid[t]: a for t, a in row.items()}
        comb = {k: 1}
        while r:
            p = min(r)
            if p not in piv:
                f = X147.inv(r[p], Q)
                piv[p] = ({x: v * f % Q for x, v in r.items()}, c * f % Q, {x: v * f % Q for x, v in comb.items()})
                break
            pr, pc, pcomb = piv[p]
            f = r[p]
            for x, v in pr.items():
                r[x] = (r.get(x, 0) - f * v) % Q
                if not r[x]:
                    del r[x]
            c = (c - f * pc) % Q
            for x, v in pcomb.items():
                comb[x] = (comb.get(x, 0) - f * v) % Q
                if not comb[x]:
                    del comb[x]
        else:
            if c:
                cited = sorted(comb.items())
                used = {t for kk, _ in cited for t in eqs[kk][0]}
                return R, eqs, dict(labels={tid[t]: [list(p) for p in R.label[t]] for t in used},
                                    groups=[dict(clauses=sorted(sorted(cl) for cl in R.groups[eqs[kk][2]]),
                                                 coefs={tid[t]: a for t, a in eqs[kk][0].items()}, const=eqs[kk][1], mult=m) for kk, m in cited])
    return R, eqs, None


def check(cnf, tr):
    cset = {frozenset(c) for c in cnf}
    lab = {}
    for i, ps in tr['labels'].items():
        ps = [tuple(p) for p in ps]
        vs = {abs(l) for p in ps for l in p}
        if len(vs) != 3 or len(set(ps)) != Q or any({abs(l) for l in p} != vs for p in ps):
            return False, 'cited labelling is not five patterns of one triple'
        allp = [tuple(s * v for s, v in zip(bits, sorted(vs))) for bits in product((1, -1), repeat=3)]
        forbidden = [p for p in allp if tuple(sorted(p, key=abs)) not in {tuple(sorted(x, key=abs)) for x in ps}]
        if len(forbidden) != 3 or any(frozenset(-l for l in p) not in cset for p in forbidden):
            return False, 'forbid clauses of a cited triple are not in the source'
        lab[i] = ps
    total, const = defaultdict(int), 0
    for g in tr['groups']:
        m = g['mult']
        if not 1 <= m < Q:
            return False, 'multiplier out of range'
        cl = {frozenset(c) for c in g['clauses']}
        if any(c not in cset for c in cl):
            return False, 'cited clause not in source'
        ids = sorted(g['coefs'])
        if any(i not in lab for i in ids):
            return False, 'coefficient on an unlabelled triple'
        want = set()
        for vals in product(range(Q), repeat=len(ids)):
            if sum(g['coefs'][i] * v for i, v in zip(ids, vals)) % Q != g['const']:
                want.add(frozenset(-l for i, v in zip(ids, vals) for l in lab[i][v]))
        if want != cl:
            return False, 'group is not the claimed equation under the cited labelling'
        for i in ids:
            total[i] = (total[i] + m * g['coefs'][i]) % Q
        const = (const + m * g['const']) % Q
    if any(total.values()) or const == 0:
        return False, 'weighted sum is not 0 = nonzero'
    return True, None


def main():
    from collections import Counter as C
    import copy
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for n in (10, 20, 30):
        for s in range(3):
            for kind in ('verbatim', 'rowequiv', 'flipped'):
                cnf, truth = instance(n, f'x161:{n}:{s}:{kind}', kind)
                t0 = time.process_time()
                R, eqs, tr = recover(cnf)
                rec = time.process_time() - t0
                r = dict(n=n, seed=s, kind=kind, truth_sat=truth, clauses=len(cnf), triples=len(R.trip), groups=len(R.groups), labelled=len(R.label),
                         equations=len(eqs), recover_cpu=round(rec, 3), recovered_unsat=tr is not None, cited=len(tr['groups']) if tr else 0)
                if tr:
                    t1 = time.process_time()
                    ok, why = check(cnf, tr)
                    r.update(check_ok=ok, check_reason=why, check_cpu=round(time.process_time() - t1, 3))
                    ctrl = dict(drop_one=check(cnf, dict(tr, groups=tr['groups'][1:]))[0])
                    t2_ = copy.deepcopy(tr)
                    t2_['groups'][0]['mult'] = t2_['groups'][0]['mult'] % (Q - 1) + 1
                    ctrl['change_multiplier'] = check(cnf, t2_)[0]
                    t3 = copy.deepcopy(tr)
                    k0 = sorted(t3['labels'])[0]
                    t3['labels'][k0][0], t3['labels'][k0][1] = t3['labels'][k0][1], t3['labels'][k0][0]
                    ctrl['swapped_labels'] = check(cnf, t3)[0]
                    t4 = copy.deepcopy(tr)
                    t4['groups'][-1]['clauses'] = t4['groups'][-1]['clauses'][:-1]
                    ctrl['group_missing_clause'] = check(cnf, t4)[0]
                    r['controls_accepted'] = ctrl
                t2 = time.process_time()
                try:
                    res = V93.run_slice(lambda: V89.cdcl([tuple(c) for c in cnf], C()), 10)
                    st = res[0] if res else 'timeout'
                except (V93.Slice, TimeoutError):
                    st = 'timeout'
                r.update(cdcl=st, cdcl_cpu=round(time.process_time() - t2, 2), answer_correct=(tr is None) == truth)
                rows.append(r)
                print(json.dumps(r), flush=True)
    u = [r for r in rows if r['recovered_unsat']]
    summ = dict(inputs=len(rows), correct=sum(r['answer_correct'] for r in rows), unsat=len(u), checked=sum(r.get('check_ok', False) for r in u),
                fully_labelled=sum(r['labelled'] == r['triples'] for r in rows), all_equations=sum(r['equations'] == r['groups'] for r in rows),
                controls_rejected={k: sum(r['controls_accepted'][k] is False for r in u) for k in ('drop_one', 'change_multiplier', 'swapped_labels', 'group_missing_clause')},
                max_recover_cpu=max(r['recover_cpu'] for r in rows), max_check_cpu=max(r.get('check_cpu', 0) for r in rows),
                max_clauses=max(r['clauses'] for r in rows), cdcl_timeouts_on_unsat=sum(r['cdcl'] == 'timeout' for r in u))
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, summary=summ), indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
