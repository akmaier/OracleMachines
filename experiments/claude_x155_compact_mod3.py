"""X155: Z_3 row-operation transcripts with a compact (two-bit) value encoding (after X144 / X147).

Instances: X144's Tseitin mod 3 (random connected 3-regular graph; verbatim / rowequiv / flipped), but each edge value
x_e in Z_3 is two bits (b0, b1) = (v & 1, v >> 1) with the pattern 11 forbidden by one binary clause (not b0 v not b1);
each equation by one clause per violating value tuple, negating the tuple's bit patterns (width 2d); renamed,
sign-flipped, shuffled. Truth: elimination mod 3 on the generator's equations (X144.consistent).
Recovery with the map withheld:
  1. edge pairs: the binary clauses (the only binary clauses; equation clauses have width >= 6); the pair's forbidden
     pattern is the clause's negation, its three allowed patterns get an arbitrary labelling 0, 1, 2 (every bijection
     of Z_3 is affine, X144)
  2. each other clause is read as one negated pattern per edge pair whose two variables it contains (it must contain
     both or neither) and grouped by the set of pairs
  3. a group is an equation iff its clauses are exactly the violating value tuples of some sum a_i x_i = k (a_i in
     {1, 2}, k in Z_3), tried exhaustively
  4. elimination mod 3 with multipliers: the transcript (groups, multipliers, the labellings of the pairs used)
Checker (standalone): each cited pair's forbid clause is a source clause and its labelling lists exactly the three
other patterns; each cited group's clauses are source clauses and exactly the violating tuples of the re-fitted
equation; the weighted sum is 0 = nonzero. Controls: drop one, change a multiplier, swap two labels of a pair,
remove a clause from a cited group. Comparator: V89 CDCL with a 10 s slice.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x155_compact_mod3
Written by Opus (Claude Opus 5.5) for todo.md task X155.
"""
from collections import defaultdict
from itertools import product
import json
from pathlib import Path
import random
import time

import experiments.claude_x144_mod3_transcript as X144

OUT = Path('experiments/results/x155-compact-mod3')


def instance(n, seed, kind):
    """X144's equations, two-bit values."""
    rng = random.Random(seed)
    G = X144.regular3(n, rng)
    edges = sorted(tuple(sorted(e)) for e in G.edges())
    charge = {v: rng.randrange(3) for v in G.nodes()}
    if sum(charge.values()) % 3 == 0:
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
    bit = lambda e, i: 2 * e + i + 1
    cnf = [(-bit(e, 0), -bit(e, 1)) for e in range(len(edges))]
    for row, c in eqs.values():
        es = sorted(row)
        for vals in product(range(3), repeat=len(es)):
            if sum(row[e] * a for e, a in zip(es, vals)) % 3 != c:
                cl = []
                for e, a in zip(es, vals):
                    for i in (0, 1):
                        cl.append(-bit(e, i) if (a >> i) & 1 else bit(e, i))
                cnf.append(tuple(cl))
    nv = 2 * len(edges)
    perm = list(range(1, nv + 1))
    rng.shuffle(perm)
    sign = {x: rng.choice((1, -1)) for x in range(1, nv + 1)}
    cnf = [tuple(sign[abs(l)] * perm[abs(l) - 1] * (1 if l > 0 else -1) for l in c) for c in cnf]
    rng.shuffle(cnf)
    return cnf, X144.consistent(list(eqs.values()))


def pair_patterns(forbid):
    """Allowed patterns of a pair whose forbid clause is `forbid` = (l1, l2): the forbidden pattern is (-l1, -l2)."""
    l1, l2 = forbid
    pats = [(s1 * abs(l1), s2 * abs(l2)) for s1 in (1, -1) for s2 in (1, -1)]
    return [p for p in pats if p != (-l1, -l2)]


def fit(group, pairs, label):
    """(coefs by pair, constant) if the group is exactly the violating set of a linear equation, else None."""
    ps = sorted(pairs, key=lambda p: min(map(abs, p)))
    got = {frozenset(c) for c in group}
    if len(got) != len(group):
        return None
    for coefs in product((1, 2), repeat=len(ps)):
        for k in range(3):
            want = set()
            for vals in product(range(3), repeat=len(ps)):
                if sum(a * v for a, v in zip(coefs, vals)) % 3 != k:
                    want.add(frozenset(-l for p, v in zip(ps, vals) for l in label[p][v]))
            if want == got:
                return dict(zip(ps, coefs)), k
    return None


def recover(cnf):
    forb = [tuple(sorted(c, key=abs)) for c in cnf if len(c) == 2]
    pair_of = {}
    for f in forb:
        for l in f:
            if abs(l) in pair_of:
                return [], None
            pair_of[abs(l)] = f
    label = {f: pair_patterns(f) for f in forb}
    groups = defaultdict(list)
    for c in cnf:
        if len(c) == 2:
            continue
        ps = {pair_of.get(abs(l)) for l in c}
        if None in ps or any(sum(abs(l) in map(abs, p) for l in c) != 2 for p in ps):
            continue
        groups[frozenset(ps)].append(c)
    eqs = []
    for key, g in groups.items():
        e = fit(g, key, label)
        if e:
            eqs.append((e[0], e[1], g))
    pid = {f: i for i, f in enumerate(forb)}
    piv = {}
    for k, (row, c, _) in enumerate(eqs):
        r = {pid[p]: a for p, a in row.items()}
        comb = {k: 1}
        while r:
            p = min(r)
            if p not in piv:
                f = 1 if r[p] == 1 else 2
                piv[p] = ({x: v * f % 3 for x, v in r.items()}, c * f % 3, {x: v * f % 3 for x, v in comb.items()})
                break
            pr, pc, pcomb = piv[p]
            f = r[p]
            for x, v in pr.items():
                r[x] = (r.get(x, 0) - f * v) % 3
                if not r[x]:
                    del r[x]
            c = (c - f * pc) % 3
            for x, v in pcomb.items():
                comb[x] = (comb.get(x, 0) - f * v) % 3
                if not comb[x]:
                    del comb[x]
        else:
            if c:
                cited = sorted(comb.items())
                used = {p for kk, _ in cited for p in eqs[kk][0]}
                return eqs, dict(pairs={pid[p]: dict(forbid=list(p), labels=[list(x) for x in label[p]]) for p in used},
                                 groups=[dict(clauses=[list(cl) for cl in eqs[kk][2]], mult=m) for kk, m in cited])
    return eqs, None


def check(cnf, tr):
    cset = {frozenset(c) for c in cnf}
    label, by_var = {}, {}
    for i, e in tr['pairs'].items():
        f = tuple(e['forbid'])
        if len(f) != 2 or frozenset(f) not in cset:
            return False, 'cited pair has no forbid clause in the source'
        labs = [tuple(x) for x in e['labels']]
        if sorted(labs) != sorted(pair_patterns(f)) or len(set(labs)) != 3:
            return False, 'labelling is not the three allowed patterns'
        label[f] = labs
        for l in f:
            by_var[abs(l)] = f
    total, const = defaultdict(int), 0
    for g in tr['groups']:
        m = g['mult']
        if m not in (1, 2):
            return False, 'multiplier not in {1, 2}'
        cl = [tuple(c) for c in g['clauses']]
        if any(frozenset(c) not in cset for c in cl):
            return False, 'cited clause not in source'
        ps = {by_var.get(abs(l)) for c in cl for l in c}
        if None in ps:
            return False, 'clause on an uncited pair'
        e = fit(cl, ps, label)
        if e is None:
            return False, 'cited group is not a linear equation under the cited labelling'
        for p, a in e[0].items():
            total[p] = (total[p] + m * a) % 3
        const = (const + m * e[1]) % 3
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
    for n in (10, 20, 40, 60):
        for s in range(3):
            for kind in ('verbatim', 'rowequiv', 'flipped'):
                cnf, truth = instance(n, f'x155:{n}:{s}:{kind}', kind)
                t0 = time.process_time()
                eqs, tr = recover(cnf)
                rec = time.process_time() - t0
                r = dict(n=n, seed=s, kind=kind, truth_sat=truth, clauses=len(cnf), equations=len(eqs), recover_cpu=round(rec, 3),
                         recovered_unsat=tr is not None, cited=len(tr['groups']) if tr else 0)
                if tr:
                    t1 = time.process_time()
                    ok, why = check(cnf, tr)
                    r.update(check_ok=ok, check_reason=why, check_cpu=round(time.process_time() - t1, 3))
                    ctrl = dict(drop_one=check(cnf, dict(tr, groups=tr['groups'][1:]))[0])
                    t2_ = copy.deepcopy(tr)
                    t2_['groups'][0]['mult'] = 3 - t2_['groups'][0]['mult']
                    ctrl['change_multiplier'] = check(cnf, t2_)[0]
                    t3 = copy.deepcopy(tr)
                    k0 = sorted(t3['pairs'])[0]
                    L = t3['pairs'][k0]['labels']
                    L[0], L[1] = L[1], L[0]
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
                controls_rejected={k: sum(r['controls_accepted'][k] is False for r in u) for k in ('drop_one', 'change_multiplier', 'swapped_labels', 'group_missing_clause')},
                max_recover_cpu=max(r['recover_cpu'] for r in rows), max_check_cpu=max(r.get('check_cpu', 0) for r in rows),
                max_clauses=max(r['clauses'] for r in rows), cdcl_timeouts_on_unsat=sum(r['cdcl'] == 'timeout' for r in u))
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, summary=summ), indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
