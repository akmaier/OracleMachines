"""X147: row-operation transcripts mod 5 (X144 beyond q = 3): blind recovery needs a global labelling search.

Instances: Tseitin mod q (q = 5; q = 3 as a cross-check) on a random connected 3-regular graph, x_e in Z_q per edge,
oriented + at the smaller endpoint and - at the larger; total charge nonzero (UNSAT). Kinds: verbatim; rowequiv (on a
random matching v <- v + k u, k in 1..q-1, u kept); flipped (rowequiv with one constant changed). Encoding: x_e one-hot
over q literals (at-least-one and all at-most-one pairs); each equation by one clause per violating value tuple;
variables renamed and sign-flipped, clauses shuffled. Truth: elimination mod q on the generator's equations.
Recovery with the map withheld:
  1. one-hot sets: q-clauses whose pairwise negated pairs are all present
  2. groups: the remaining clauses grouped by the one-hot sets they touch; a clause is a tuple of chosen literals
  3. labelling (the new step): for q = 5 only 20 of the 120 bijections literal -> value are affine, so a group is linear
     only if its edges' labellings are affinely right. Seed a 3-edge group: first edge over the 6 coset representatives
     of AGL(1, q) in S_q, second edge over all q! bijections, and accept the first pair for which the third edge's
     literal is a function of v1 + a v2 (a in 1..q-1) that is a bijection; label the third edge by that value. Propagate:
     any group with exactly one unlabelled edge labels it the same way (coefficients a_2.. in 1..q-1 tried, a_1 = 1);
     when stuck, seed again in an untouched 3-edge group (a new component of the labelling)
  4. each labelled group: its allowed tuples must be exactly one hyperplane a.x = c (normal vector from the
     differences by elimination mod q, checked against all q^d tuples)
  5. elimination mod q with multiplier tracking: a weighted sum with zero coefficients and nonzero constant is the
     transcript (groups, coefficients, constants, multipliers, and the labellings of the one-hot sets used)
Checker (standalone): every cited one-hot set is one-hot in the source; every cited group's clauses are source clauses
and are exactly the violating tuples of its claimed equation under the cited labellings; weighted sum 0 = nonzero.
Controls on every UNSAT transcript: drop one, change one multiplier, a labelling with two literals swapped (non-affine
for q = 5), a group missing one clause. Comparator: V89 CDCL with a 10 s slice.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x147_mod5_transcript
Written by Opus (Claude Opus 5.5) for todo.md task X147.
"""
from collections import defaultdict
from itertools import combinations, permutations, product
import json
from pathlib import Path
import random
import time

OUT = Path('experiments/results/x147-mod5-transcript')


def regular3(n, rng):
    import networkx as nx
    while True:
        G = nx.random_regular_graph(3, n, seed=rng.randrange(10 ** 9))
        if nx.is_connected(G):
            return G


def inv(a, q):
    return pow(a, q - 2, q)


def consistent(system, q):
    piv = {}
    for row, c in system:
        row = {k: v % q for k, v in row.items() if v % q}
        c %= q
        while row:
            p = min(row)
            if p not in piv:
                f = inv(row[p], q)
                piv[p] = ({k: v * f % q for k, v in row.items()}, c * f % q)
                break
            pr, pc = piv[p]
            f = row[p]
            for k, v in pr.items():
                row[k] = (row.get(k, 0) - f * v) % q
                if not row[k]:
                    del row[k]
            c = (c - f * pc) % q
        else:
            if c:
                return False
    return True


def instance(n, q, seed, kind):
    rng = random.Random(seed)
    G = regular3(n, rng)
    edges = sorted(tuple(sorted(e)) for e in G.edges())
    charge = {v: rng.randrange(q) for v in G.nodes()}
    if sum(charge.values()) % q == 0:
        charge[0] = (charge[0] + 1) % q
    eqs = {v: ({i: (1 if e[0] == v else q - 1) for i, e in enumerate(edges) if v in e}, charge[v]) for v in G.nodes()}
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
            k = rng.randrange(1, q)
            rv, cv = eqs[v]
            ru, cu = eqs[u]
            row = dict(rv)
            for e, a in ru.items():
                row[e] = (row.get(e, 0) + k * a) % q
            eqs[v] = ({e: a for e, a in row.items() if a}, (cv + k * cu) % q)
    if kind == 'flipped':
        v0 = min(eqs)
        eqs[v0] = (eqs[v0][0], (eqs[v0][1] + 1) % q)
    lit = lambda e, a: q * e + a + 1
    cnf = []
    for e in range(len(edges)):
        cnf.append(tuple(lit(e, a) for a in range(q)))
        cnf += [(-lit(e, a), -lit(e, b)) for a, b in combinations(range(q), 2)]
    for row, c in eqs.values():
        es = sorted(row)
        for vals in product(range(q), repeat=len(es)):
            if sum(row[e] * a for e, a in zip(es, vals)) % q != c:
                cnf.append(tuple(-lit(e, a) for e, a in zip(es, vals)))
    nv = q * len(edges)
    perm = list(range(1, nv + 1))
    rng.shuffle(perm)
    sign = {x: rng.choice((1, -1)) for x in range(1, nv + 1)}
    cnf = [tuple(sign[abs(l)] * perm[abs(l) - 1] * (1 if l > 0 else -1) for l in c) for c in cnf]
    rng.shuffle(cnf)
    return cnf, consistent(list(eqs.values()), q)


def onehots(cnf, q):
    cset = {frozenset(c) for c in cnf}
    return [frozenset(c) for c in cnf if len(c) == q and all(frozenset((-a, -b)) in cset for a, b in combinations(c, 2))]


def affine_reps(q):
    aff = {tuple((a * x + b) % q for x in range(q)) for a in range(1, q) for b in range(q)}
    reps, seen = [], set()
    for p in permutations(range(q)):
        if p in seen:
            continue
        reps.append(p)
        for f in aff:
            seen.add(tuple(p[f[x]] for x in range(q)))
    return reps


class Rec:
    def __init__(self, cnf, q):
        self.q = q
        ohs = onehots(cnf, q)
        self.oh_of = {l: s for s in ohs for l in s}
        skip = set(ohs) | {frozenset((-a, -b)) for s in ohs for a, b in combinations(s, 2)}
        self.groups = defaultdict(set)
        for c in cnf:
            if frozenset(c) in skip:
                continue
            key = frozenset(self.oh_of.get(-l) for l in c)
            if None in key or len(key) != len(c):
                continue
            self.groups[key].add(frozenset(c))
        self.label = {}                                    # one-hot set -> list of literals, position = value

    def table(self, key, order):
        """Allowed tuples (as value / literal choices) of a group: tuple of literals per edge in `order`."""
        bad = self.groups[key]
        out = []
        for lits in product(*[sorted(s) for s in order]):
            if frozenset(-l for l in lits) not in bad:
                out.append(lits)
        return out

    def derive(self, key, last, known):
        """Label `last` from a group whose other edges `known` are labelled; True on success."""
        q = self.q
        order = list(known) + [last]
        allowed = self.table(key, order)
        if len(allowed) != q ** (len(order) - 1):
            return False
        val = [{l: i for i, l in enumerate(self.label[s])} for s in known]
        pts = [(tuple(val[i][l] for i, l in enumerate(t[:-1])), t[-1]) for t in allowed]
        for coefs in product(range(1, q), repeat=len(known) - 1):
            a = (1,) + coefs
            m = {}
            ok = True
            for v, l in pts:
                s = sum(x * y for x, y in zip(a, v)) % q
                if m.setdefault(s, l) != l:
                    ok = False
                    break
            if ok and len(set(m.values())) == q and len(m) == q:
                self.label[last] = [m[s] for s in range(q)]
                return True
        return False

    def seed(self, key):
        """Label the unlabelled edges of a group with exactly two unlabelled ones (or a 3-edge group with none labelled):
        brute-force one edge (over affine coset representatives if nothing in the group is labelled yet, else over all
        bijections) and derive the other; the linearity test pins each to its affine class."""
        un = sorted((s for s in key if s not in self.label), key=lambda s: min(map(abs, s)))
        kn = [s for s in key if s in self.label]
        if len(un) == 3 and not kn:
            a = un[0]
            sa = sorted(a)
            for r in affine_reps(self.q):
                self.label[a] = [sa[r[i]] for i in range(self.q)]
                if self.seed(key):
                    return True
            self.label.pop(a, None)
            return False
        if len(un) != 2:
            return False
        b, c = un
        sb = sorted(b)
        perms = affine_reps(self.q) if not kn else list(permutations(range(self.q)))
        for p in perms:
            self.label[b] = [sb[p[i]] for i in range(self.q)]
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
                    un = [s for s in key if s not in self.label]
                    if len(un) == 1 and self.derive(key, un[0], [s for s in key if s in self.label]):
                        progress = True
            cand = sorted((k for k in keys if sum(s not in self.label for s in k) == 2 and any(s in self.label for s in k)), key=len)
            cand += [k for k in keys if len(k) == 3 and all(s not in self.label for s in k)]
            if not any(self.seed(k) for k in cand):
                return

    def equation(self, key):
        q = self.q
        order = sorted(key, key=lambda s: min(map(abs, s)))
        if any(s not in self.label for s in order):
            return None
        val = [{l: i for i, l in enumerate(self.label[s])} for s in order]
        allowed = [tuple(val[i][l] for i, l in enumerate(t)) for t in self.table(key, order)]
        d = len(order)
        if len(allowed) != q ** (d - 1):
            return None
        t0 = allowed[0]
        rows = [[(x - y) % q for x, y in zip(t, t0)] for t in allowed[1:]]
        a = nullvec(rows, d, q)
        if a is None:
            return None
        c = sum(x * y for x, y in zip(a, t0)) % q
        if any(sum(x * y for x, y in zip(a, t)) % q != c for t in allowed):
            return None
        return dict(zip(order, a)), c


def nullvec(rows, d, q):
    """A nonzero vector orthogonal to all rows (the rows must span a (d-1)-dimensional space)."""
    M = [r[:] for r in rows]
    piv_cols, r = [], 0
    for col in range(d):
        p = next((i for i in range(r, len(M)) if M[i][col]), None)
        if p is None:
            continue
        M[r], M[p] = M[p], M[r]
        f = inv(M[r][col], q)
        M[r] = [x * f % q for x in M[r]]
        for i in range(len(M)):
            if i != r and M[i][col]:
                g = M[i][col]
                M[i] = [(x - g * y) % q for x, y in zip(M[i], M[r])]
        piv_cols.append(col)
        r += 1
    free = [c for c in range(d) if c not in piv_cols]
    if len(free) != 1:
        return None
    fc = free[0]
    v = [0] * d
    v[fc] = 1
    for i, pc in enumerate(piv_cols):
        v[pc] = (-M[i][fc]) % q
    return v


def recover(cnf, q):
    R = Rec(cnf, q)
    R.label_all()
    eqs = []
    for key in R.groups:
        e = R.equation(key)
        if e:
            eqs.append((e[0], e[1], key))
    sid = {s: i for i, s in enumerate(R.label)}
    piv = {}
    for k, (row, c, _) in enumerate(eqs):
        r = {sid[s]: a for s, a in row.items()}
        comb = {k: 1}
        while r:
            p = min(r)
            if p not in piv:
                f = inv(r[p], q)
                piv[p] = ({x: v * f % q for x, v in r.items()}, c * f % q, {x: v * f % q for x, v in comb.items()})
                break
            pr, pc, pcomb = piv[p]
            f = r[p]
            for x, v in pr.items():
                r[x] = (r.get(x, 0) - f * v) % q
                if not r[x]:
                    del r[x]
            c = (c - f * pc) % q
            for x, v in pcomb.items():
                comb[x] = (comb.get(x, 0) - f * v) % q
                if not comb[x]:
                    del comb[x]
        else:
            if c:
                cited = sorted(comb.items())
                used = {s for kk, _ in cited for s in eqs[kk][0]}
                return R, eqs, dict(q=q, labels={sid[s]: R.label[s] for s in used},
                                    groups=[dict(clauses=sorted(sorted(cl) for cl in R.groups[eqs[kk][2]]),
                                                 coefs={sid[s]: a for s, a in eqs[kk][0].items()}, const=eqs[kk][1], mult=m) for kk, m in cited])
    return R, eqs, None


def check(cnf, tr):
    q = tr['q']
    cset = {frozenset(c) for c in cnf}
    lab = tr['labels']
    for i, ls in lab.items():
        if len(set(ls)) != q or frozenset(ls) not in cset or any(frozenset((-a, -b)) not in cset for a, b in combinations(ls, 2)):
            return False, 'cited set is not one-hot in the source'
    total, const = defaultdict(int), 0
    for g in tr['groups']:
        m = g['mult']
        if not 1 <= m < q:
            return False, 'multiplier out of range'
        cl = {frozenset(c) for c in g['clauses']}
        if any(c not in cset for c in cl):
            return False, 'cited clause not in source'
        ids = sorted(g['coefs'])
        if any(i not in lab for i in ids):
            return False, 'coefficient on an unlabelled set'
        want = set()
        for vals in product(range(q), repeat=len(ids)):
            if sum(g['coefs'][i] * v for i, v in zip(ids, vals)) % q != g['const']:
                want.add(frozenset(-lab[i][v] for i, v in zip(ids, vals)))
        if want != cl:
            return False, 'group is not the claimed equation under the cited labelling'
        for i in ids:
            total[i] = (total[i] + m * g['coefs'][i]) % q
        const = (const + m * g['const']) % q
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
    for q, ns in ((3, (10, 20)), (5, (10, 20, 40))):
        for n in ns:
            for s in range(3):
                for kind in ('verbatim', 'rowequiv', 'flipped'):
                    cnf, truth = instance(n, q, f'x147:{q}:{n}:{s}:{kind}', kind)
                    t0 = time.process_time()
                    R, eqs, tr = recover(cnf, q)
                    rec = time.process_time() - t0
                    r = dict(q=q, n=n, seed=s, kind=kind, truth_sat=truth, clauses=len(cnf), groups=len(R.groups), labelled=len(R.label),
                             equations=len(eqs), recover_cpu=round(rec, 3), recovered_unsat=tr is not None, cited=len(tr['groups']) if tr else 0)
                    if tr:
                        t1 = time.process_time()
                        ok, why = check(cnf, tr)
                        r.update(check_ok=ok, check_reason=why, check_cpu=round(time.process_time() - t1, 3))
                        ctrl = dict(drop_one=check(cnf, dict(tr, groups=tr['groups'][1:]))[0])
                        g2 = copy.deepcopy(tr)
                        g2['groups'][0]['mult'] = g2['groups'][0]['mult'] % (q - 1) + 1
                        ctrl['change_multiplier'] = check(cnf, g2)[0]
                        g3 = copy.deepcopy(tr)
                        k0 = sorted(g3['labels'])[0]
                        g3['labels'][k0][0], g3['labels'][k0][1] = g3['labels'][k0][1], g3['labels'][k0][0]
                        ctrl['swapped_labels'] = check(cnf, g3)[0]
                        g4 = copy.deepcopy(tr)
                        g4['groups'][-1]['clauses'] = g4['groups'][-1]['clauses'][:-1]
                        ctrl['group_missing_clause'] = check(cnf, g4)[0]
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
                controls_rejected={k: sum(r['controls_accepted'][k] is False for r in u) for k in ('drop_one', 'change_multiplier', 'swapped_labels', 'group_missing_clause')},
                by_q={q: dict(inputs=sum(r['q'] == q for r in rows), correct=sum(r['answer_correct'] for r in rows if r['q'] == q),
                              max_recover_cpu=max(r['recover_cpu'] for r in rows if r['q'] == q)) for q in (3, 5)},
                cdcl_timeouts_on_unsat=sum(r['cdcl'] == 'timeout' for r in u))
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, summary=summ), indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
