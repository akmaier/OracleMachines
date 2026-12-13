"""X144: row-operation transcripts mod 3 (AA9's certificate beyond q = 2), blind recovery and a standalone checker.

Instances: Tseitin mod 3 on a random connected 3-regular graph with n vertices. Edge (u, w), u < w, carries x_e in Z_3,
oriented + at u and - at w; vertex v: sum of s_e x_e = c_v (mod 3); total charge != 0 makes it UNSAT.
  verbatim   the vertex equations
  rowequiv   a random matching of adjacent pairs (v, u): v's equation replaced by v + k u (k in {1, 2} random), u's kept
             (an invertible row operation; supports of 4 or 5 edges, coefficients in {1, 2})
  flipped    rowequiv with one constant changed by +1
Encoding: x_e one-hot over three literals (at-least-one clause and the three at-most-one pairs); each equation by one
clause per violating value combination (not[x_1 = a_1] v ... v not[x_d = a_d]); variables renamed and sign-flipped,
clauses shuffled (seed 'x144:<n>:<s>:<kind>'). Truth: Z_3 elimination on the generator's own equations.
Recovery with the map withheld:
  1. one-hot triples: literal triples (l1, l2, l3) with the clause (l1 v l2 v l3) and (-li v -lj) for all pairs
  2. each triple gets an arbitrary labelling literal -> value (its order); every bijection of Z_3 is affine, so every
     linear constraint stays linear under it
  3. other clauses are grouped by the set of triples they touch; a group is an equation iff its clauses are exactly the
     violating combinations of some sum a_i x_i = c with a_i in {1, 2} (tried exhaustively: 2^d * 3 candidates)
  4. Z_3 elimination over the recovered equations: a combination with multipliers in {1, 2} whose variable part
     vanishes and whose constant is nonzero is the transcript (groups, labellings of the triples used, multipliers)
Checker (standalone): every cited triple is one-hot in the source (all four clauses present); every cited group's
clauses are source clauses and are exactly the violating combinations of the claimed equation under the cited
labellings; the multiplier-weighted sum has zero coefficients and a nonzero constant.
Controls on every UNSAT transcript: one cited equation dropped, one uncited added, one multiplier changed, one cited
group missing a clause: each must be rejected. Comparator: V89 CDCL with a 10 s slice.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x144_mod3_transcript
Written by Opus (Claude Opus 5.5) for todo.md task X144.
"""
from collections import defaultdict
from itertools import combinations, product
import json
from pathlib import Path
import random
import time

OUT = Path('experiments/results/x144-mod3-transcript')


def regular3(n, rng):
    import networkx as nx
    while True:
        G = nx.random_regular_graph(3, n, seed=rng.randrange(10 ** 9))
        if nx.is_connected(G):
            return G


def consistent(system):
    """Z_3 elimination; system = list of ({var: coef}, const)."""
    pivots = {}
    for row, c in system:
        row = {k: v % 3 for k, v in row.items() if v % 3}
        c %= 3
        while row:
            p = min(row)
            if p not in pivots:
                inv = 1 if row[p] == 1 else 2
                pivots[p] = ({k: v * inv % 3 for k, v in row.items()}, c * inv % 3)
                break
            prow, pc = pivots[p]
            f = row[p]
            for k, v in prow.items():
                row[k] = (row.get(k, 0) - f * v) % 3
                if not row[k]:
                    del row[k]
            c = (c - f * pc) % 3
        else:
            if c:
                return False
    return True


def instance(n, seed, kind):
    rng = random.Random(seed)
    G = regular3(n, rng)
    edges = sorted(tuple(sorted(e)) for e in G.edges())
    charge = {v: rng.randrange(3) for v in G.nodes()}
    tot = sum(charge.values()) % 3
    if tot == 0:
        charge[0] = (charge[0] + 1) % 3
    eqs = {v: ({i: (1 if e[0] == v else 2) for i, e in enumerate(edges) if v in e}, charge[v]) for v in G.nodes()}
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
            k = rng.choice((1, 2))
            rv, cv = eqs[v]
            ru, cu = eqs[u]
            row = dict(rv)
            for e, a in ru.items():
                row[e] = (row.get(e, 0) + k * a) % 3
            eqs[v] = ({e: a for e, a in row.items() if a}, (cv + k * cu) % 3)
    if kind == 'flipped':
        v0 = min(eqs)
        eqs[v0] = (eqs[v0][0], (eqs[v0][1] + 1) % 3)
    lit = lambda e, a: 3 * e + a + 1
    cnf = []
    for e in range(len(edges)):
        cnf.append(tuple(lit(e, a) for a in range(3)))
        cnf += [(-lit(e, a), -lit(e, b)) for a, b in combinations(range(3), 2)]
    for row, c in eqs.values():
        es = sorted(row)
        for vals in product(range(3), repeat=len(es)):
            if sum(row[e] * a for e, a in zip(es, vals)) % 3 != c:
                cnf.append(tuple(-lit(e, a) for e, a in zip(es, vals)))
    nv = 3 * len(edges)
    perm = list(range(1, nv + 1))
    rng.shuffle(perm)
    sign = {x: rng.choice((1, -1)) for x in range(1, nv + 1)}
    cnf = [tuple(sign[abs(l)] * perm[abs(l) - 1] * (1 if l > 0 else -1) for l in c) for c in cnf]
    rng.shuffle(cnf)
    return cnf, consistent(list(eqs.values()))


def onehots(cnf):
    cset = {frozenset(c) for c in cnf}
    out = []
    for c in cnf:
        if len(c) == 3 and all(frozenset((-a, -b)) in cset for a, b in combinations(c, 2)):
            out.append(tuple(sorted(c, key=lambda l: (abs(l), l))))
    return out


def equation_of(group, trip_of, label):
    """(coefficients by triple, constant) if the group is exactly the violating set of a linear equation, else None."""
    ts = sorted({trip_of[-l] for c in group for l in c if -l in trip_of})
    if any(len(c) != len(ts) or any(-l not in trip_of for l in c) or len({trip_of[-l] for l in c}) != len(ts) for c in group):
        return None
    got = {frozenset(c) for c in group}
    if len(got) != len(group):
        return None
    for coefs in product((1, 2), repeat=len(ts)):
        for k in range(3):
            want = set()
            for vals in product(range(3), repeat=len(ts)):
                if sum(a * v for a, v in zip(coefs, vals)) % 3 != k:
                    want.add(frozenset(-label[t][v] for t, v in zip(ts, vals)))
            if want == got:
                return dict(zip(ts, coefs)), k
    return None


def recover(cnf):
    trips = onehots(cnf)
    trip_of = {l: t for t in trips for l in t}
    label = {t: list(t) for t in trips}                  # arbitrary labelling: position = value
    oh = {frozenset(t) for t in trips} | {frozenset((-a, -b)) for t in trips for a, b in combinations(t, 2)}
    groups = defaultdict(list)
    for c in cnf:
        if frozenset(c) in oh:
            continue
        key = frozenset(trip_of.get(-l) for l in c)
        groups[key].append(c)
    eqs = []
    for key, g in groups.items():
        if None in key:
            continue
        e = equation_of(g, trip_of, label)
        if e:
            eqs.append((e[0], e[1], g))
    tid = {t: i for i, t in enumerate(trips)}
    pivots = {}
    for k, (row, c, _) in enumerate(eqs):
        r = {tid[t]: a for t, a in row.items()}
        comb = {k: 1}
        while r:
            p = min(r)
            if p not in pivots:
                inv = 1 if r[p] == 1 else 2
                pivots[p] = ({q: v * inv % 3 for q, v in r.items()}, c * inv % 3, {q: v * inv % 3 for q, v in comb.items()})
                break
            prow, pc, pcomb = pivots[p]
            f = r[p]
            for q, v in prow.items():
                r[q] = (r.get(q, 0) - f * v) % 3
                if not r[q]:
                    del r[q]
            c = (c - f * pc) % 3
            for q, v in pcomb.items():
                comb[q] = (comb.get(q, 0) - f * v) % 3
                if not comb[q]:
                    del comb[q]
        else:
            if c:
                cited = sorted(comb.items())
                used = sorted({t for q, _ in cited for t in eqs[q][0]}, key=lambda t: tid[t])
                return eqs, dict(groups=[(eqs[q][2], m) for q, m in cited], labels={tid[t]: list(t) for t in used})
    return eqs, None


def check(cnf, transcript):
    cset = {frozenset(c) for c in cnf}
    labels = transcript['labels']
    trip_of, label = {}, {}
    for i, t in labels.items():
        if len(t) != 3 or frozenset(t) not in cset or any(frozenset((-a, -b)) not in cset for a, b in combinations(t, 2)):
            return False, 'cited triple is not one-hot in the source'
        tt = tuple(t)
        label[tt] = list(t)
        for l in t:
            trip_of[l] = tt
    total, const = defaultdict(int), 0
    for group, m in transcript['groups']:
        if m not in (1, 2):
            return False, 'multiplier not in {1, 2}'
        if any(frozenset(c) not in cset for c in group):
            return False, 'cited clause not in source'
        e = equation_of(group, trip_of, label)
        if e is None:
            return False, 'cited group is not a linear equation under the cited labelling'
        for t, a in e[0].items():
            total[t] = (total[t] + m * a) % 3
        const = (const + m * e[1]) % 3
    if any(total.values()) or const == 0:
        return False, 'weighted sum is not 0 = nonzero'
    return True, None


def main():
    from collections import Counter as C
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for n in (10, 20, 40, 70, 100):
        for s in range(3):
            for kind in ('verbatim', 'rowequiv', 'flipped'):
                cnf, truth = instance(n, f'x144:{n}:{s}:{kind}', kind)
                t0 = time.process_time()
                eqs, tr = recover(cnf)
                rec = time.process_time() - t0
                r = dict(n=n, seed=s, kind=kind, truth_sat=truth, clauses=len(cnf), equations=len(eqs), recover_cpu=round(rec, 4),
                         recovered_unsat=tr is not None, cited=len(tr['groups']) if tr else 0)
                if tr:
                    t1 = time.process_time()
                    ok, why = check(cnf, tr)
                    r.update(check_ok=ok, check_reason=why, check_cpu=round(time.process_time() - t1, 4))
                    g = tr['groups']
                    ctrl = dict(drop_one=check(cnf, dict(tr, groups=g[1:]))[0])
                    cited = {id(x[0]) for x in g}
                    extra = next((e for e in eqs if id(e[2]) not in cited), None)
                    if extra:
                        extra_labels = dict(tr['labels'])
                        tid = {tuple(v): k for k, v in tr['labels'].items()}
                        for t in extra[0]:
                            if t not in tid:
                                extra_labels[f'x{len(extra_labels)}'] = list(t)
                        ctrl['add_one'] = check(cnf, dict(groups=g + [(extra[2], 1)], labels=extra_labels))[0]
                    else:
                        ctrl['add_one'] = None
                    ctrl['change_multiplier'] = check(cnf, dict(tr, groups=[(g[0][0], 3 - g[0][1])] + g[1:]))[0]
                    ctrl['not_linear'] = check(cnf, dict(tr, groups=g[:-1] + [(g[-1][0][:-1], g[-1][1])]))[0]
                    r['controls_accepted'] = ctrl
                t2 = time.process_time()
                try:
                    res = V93.run_slice(lambda: V89.cdcl([tuple(c) for c in cnf], C()), 10)
                    st = res[0] if res else 'timeout'
                except (V93.Slice, TimeoutError):
                    st = 'timeout'
                r.update(cdcl=st, cdcl_cpu=round(time.process_time() - t2, 3), answer_correct=(tr is None) == truth)
                rows.append(r)
                print(json.dumps(r), flush=True)
    u = [r for r in rows if r['recovered_unsat']]
    summ = dict(inputs=len(rows), correct=sum(r['answer_correct'] for r in rows), unsat=len(u), checked=sum(r.get('check_ok', False) for r in u),
                controls_rejected={k: sum(r['controls_accepted'][k] is False for r in u) for k in ('drop_one', 'add_one', 'change_multiplier', 'not_linear')},
                add_one_na=sum(r['controls_accepted']['add_one'] is None for r in u),
                max_recover_cpu=max(r['recover_cpu'] for r in rows), max_check_cpu=max(r.get('check_cpu', 0) for r in rows),
                cdcl_timeouts_on_unsat=sum(r['cdcl'] == 'timeout' for r in u))
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, summary=summ), indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
