"""Y7: scope of the boundary lower bound: Bryant's Theorem 2 versus a direct HWB evaluator with an explicit map.

Bryant 1991 (IEEE Trans. Computers 40(2), p. 11), Theorem 2: "Any OBDD representation of HWB requires Omega(1.14^n)
vertices." The proof (n a multiple of 10) builds, for every variable order, an OBDD fooling set of size
C(n/5, n/10) = Omega(2^(n/5) / sqrt(n)), and Lemma 2 turns a fooling set A into at least |A| - 2 distinct vertices.
So the concrete statement is: for every order and every n divisible by 10, |OBDD| >= C(n/5, n/10) - 2. X19 compared
with 2^(b/5), which the theorem does not state.
Here, for X19's residual family H_b o pi (boundary labels permuted, all members isomorphic):
  map        recover pi from the clauses alone: the unit y's long clause lists the selection gates t_k; each t_k has
             (-t, e) and (-t, x) with x a boundary variable; each e_k has (-e, s_k) and, for k < b, (-e, -s_(k+1));
             e_b is the one without the second, and the chain s_(k+1) -> e_k orders the rest; pi(k) = x of t_k
  evaluator  answer a query x by HWB(x o pi) in O(b) (weight, then one look-up)
  checks     recovered pi equals the generator's; evaluator agrees with solving the residual (V89 with the boundary
             fixed) on Q sampled queries per b (all 2^b for b <= 10); a wrong map (positions 1 and 2 swapped) is
             rejected by an explicit distinguishing assignment (weight 1 on pi(1)), checked on the residual
  costs      residual clauses, map-recovery CPU, evaluator CPU per query, residual-solve CPU per query, and the
             exact OBDD bound C(b/5, b/10) - 2 next to X19's measured OBDD sizes
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_y7_hwb_map
Written by Opus (Claude Opus 5.5) for todo.md task Y7.
"""
from collections import Counter, defaultdict
from math import comb
import json
from pathlib import Path
import random
import time

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_x19_hwb_residuals as X19

OUT = Path('experiments/results/y7-hwb-map')
BS = (8, 10, 12, 14, 16, 18, 20)
Q = 200


def member(b, pi):
    """H_b with boundary label k replaced by pi[k] (1-based positions -> 1-based labels)."""
    f = {k: pi[k - 1] for k in range(1, b + 1)}
    return [tuple((1 if l > 0 else -1) * f.get(abs(l), abs(l)) for l in c) for c in X19.hwb_residual(b)]


def recover(cnf, b):
    units = [c[0] for c in cnf if len(c) == 1]
    y = units[0]
    ts = next(c for c in cnf if -y in c and len(c) > 2)
    ts = [l for l in ts if l != -y]
    by = defaultdict(list)
    for c in cnf:
        if len(c) == 2:
            for l in c:
                by[l].append(c)
    gate = {}
    for t in ts:
        xs = [m for c in by[-t] for m in c if m != -t]
        x = next(m for m in xs if 1 <= abs(m) <= b)
        e = next(m for m in xs if abs(m) > b)
        gate[e] = x
    link = {}
    for e in gate:
        pos = [m for c in by[-e] for m in c if m != -e and m > 0 and m not in gate]
        neg = [m for c in by[-e] for m in c if m != -e and m < 0]
        link[e] = (pos[0] if pos else None, -neg[0] if neg else None)
    last = next(e for e, (s, s1) in link.items() if s1 is None)
    order = [last]
    while len(order) < b:                                  # e_k is the gate whose -s_(k+1) is e_(k+1)'s s_(k+1)
        order.insert(0, next(e for e, (s, s1) in link.items() if s1 == link[order[0]][0]))
    return [abs(gate[e]) for e in order]


def hwb_pi(x, pi):
    w = sum(x[v - 1] for v in pi)
    return w > 0 and x[pi[w - 1] - 1] == 1


def residual_sat(cnf, x):
    st, _ = V89.cdcl(cnf + [((i + 1) if xi else -(i + 1),) for i, xi in enumerate(x)], Counter())
    return st == 'SAT'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for b in BS:
        rng = random.Random(f'y7:{b}')
        pi = list(range(1, b + 1))
        rng.shuffle(pi)
        t0 = time.process_time()
        cnf = member(b, pi)
        build = time.process_time() - t0
        t0 = time.process_time()
        rec = recover(cnf, b)
        map_cpu = time.process_time() - t0
        qs = [[(i >> j) & 1 for j in range(b)] for i in range(1 << b)] if b <= 10 else \
             [[rng.randint(0, 1) for _ in range(b)] for _ in range(Q)]
        t0 = time.process_time()
        direct = [hwb_pi(x, rec) for x in qs]
        q_direct = (time.process_time() - t0) / len(qs)
        t0 = time.process_time()
        solved = [residual_sat(cnf, x) for x in qs]
        q_solve = (time.process_time() - t0) / len(qs)
        wrong = list(rec)
        wrong[0], wrong[1] = wrong[1], wrong[0]
        d = [0] * b
        d[rec[0] - 1] = 1                                  # weight 1 on pi(1): HWB = 1 under pi, 0 under the swapped map
        dist = dict(assignment_true_vars=[rec[0]], under_map=hwb_pi(d, rec), under_wrong_map=hwb_pi(d, wrong), residual=residual_sat(cnf, d))
        bound = comb(b // 5, b // 10) - 2 if b % 10 == 0 else None
        rows.append(dict(b=b, clauses=len(cnf), variables=max(abs(l) for c in cnf for l in c), build_cpu=round(build, 5),
                         map_recovered_equals_generator=rec == pi, map_cpu=round(map_cpu, 5), queries=len(qs),
                         evaluator_agrees=sum(a == s for a, s in zip(direct, solved)), query_cpu_direct=q_direct, query_cpu_residual=q_solve,
                         distinguishing=dist, wrong_map_rejected=dist['under_wrong_map'] != dist['residual'] and dist['under_map'] == dist['residual'],
                         bryant_exact_bound_vertices=bound, bryant_asymptotic='Omega(1.14^n) = Omega(2^(n/5)/sqrt(n))'))
        print(json.dumps(rows[-1]), flush=True)
    x19 = {r['b']: r for r in json.load(open('experiments/results/x19-hwb-residuals/run.json'))['rows']} if Path('experiments/results/x19-hwb-residuals/run.json').exists() else {}
    for r in rows:
        r['x19_obdd_min_sampled'] = (x19.get(r['b']) or {}).get('obdd_min_sampled')
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main()
