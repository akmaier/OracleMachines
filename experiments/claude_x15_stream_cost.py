"""X15: representation and query cost on a stream (built on X7's verified composition).

Components (X7's families, one size larger): A = Tseitin mod 3 (V117; v = 8,
d = 3), SAT and UNSAT; B = W111's modulo totalizer, weak PHP(9, 4) (UNSAT)
and the tight sibling PHP(8, 4) (SAT). A query is F = A ⋈ B through s = 2
shared variables (X7.compose); its answer is a whole-source model or RUP
certificate checked by the standalone verifier on F's bytes.
Strategies, every query answered and checked:
  cold      X7's per-sigma solving with a fresh cache per query (rebuild)
  compiled  one persistent cache: a component + separator seen for the first
            time is compiled (all 2^s conditionings solved and checked);
            later queries are exact lookups; closure (gluing / lifting) and
            the whole-source check are paid per query
  direct    V89 CDCL on F, its model or RUP trace written and checked
Streams (seed 15015), 40 queries each:
  reusable  each component has ONE fixed separator; queries pick (A, B) at
            random from the 2 x 2 pool
  fresh     every query draws a new random separator, so no cached state is
            reusable (negative lookups only)
Reported per strategy and stream: cumulative CPU, compile (preprocessing)
CPU, lookup CPU (hits and misses separately), closure and check CPU,
stored bytes, and the break-even query count of compiled vs direct and
vs cold.

Run from the repository root (scratchpad venv's Python):
  python3 -m experiments.claude_x15_stream_cost            (B: n = 4, A: v = 8)
  python3 -m experiments.claude_x15_stream_cost 5 10       (B: n = 5, A: v = 10)
Written by Opus (Claude Opus 5.5) for todo.md task X15.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import time

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v105_tseitin_mod3 as V105
import experiments.claude_v118_fast_local as V118
import experiments.claude_x7_compose as X7

OUT = Path('experiments/results/x15-stream-cost')
S = 2
Q = 40


class Cache(X7.Solver):
    def __init__(self, d):
        super().__init__(d)
        self.t = Counter()

    def solve(self, tag, comp, shared, sigma, struct):
        t0 = time.process_time()
        key = (hashlib.sha256(json.dumps(comp).encode()).hexdigest(), tuple(shared), sigma)
        hit = key in self.cache
        self.t['key_cpu'] += time.process_time() - t0
        t0 = time.process_time()
        r = super().solve(tag, comp, shared, sigma, None)    # structural certificates are not needed for closure
        self.t['hit_cpu' if hit else 'miss_solve_cpu'] += time.process_time() - t0
        self.t['hits' if hit else 'misses'] += 1
        return r

    def stored_bytes(self):
        return sum(len(json.dumps({k: v for k, v in r.items() if k in ('model', 'rup')}, default=str)) for r in self.cache.values())


def answer(F, shared_F, shared_B, A, B, fB, pairs, cache, d, name):
    from itertools import product
    per = {}
    for sigma in product((0, 1), repeat=S):
        ra = cache.solve('A', A, shared_F, sigma, None)
        sb = tuple(x if sg > 0 else 1 - x for x, (_, _, sg) in zip(sigma, pairs))
        rb = cache.solve('B', B, shared_B, sb, None)
        per[sigma] = (ra, rb, fB)
    t0 = time.process_time()
    verdict, ok, why, _ = X7.closure(F, shared_F, per, d, name)
    return verdict, ok, time.process_time() - t0


def direct(F, d, name):
    st, out = V89.cdcl(F, Counter())
    t0 = time.process_time()
    if st == 'SAT':
        ok, _ = X7.write(d, name, F, model=out)
    else:
        ok, _ = X7.write(d, name, F, cert=dict(kind='rup', proof_lines=[list(c) for c in out]))
    return ('SAT' if st == 'SAT' else 'UNSAT'), ok, time.process_time() - t0


def main(n_b=4, v_a=8):
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / f'files_{n_b}_{v_a}'
    d.mkdir(exist_ok=True)
    saved_n = X7.N_B
    X7.N_B = n_b
    saved = V105.allowed_tuples
    V105.allowed_tuples = V118.fast_allowed
    try:
        rng = random.Random(15015)
        As = {sat: X7.comp_a(rng, sat) if False else [tuple(c) for c in X7.V117.tseitin_q(rng, v_a, 3, 3, sat)] for sat in (False, True)}
        Bs = {sat: X7.comp_b(sat) for sat in (False, True)}
        avars = {k: sorted({abs(l) for c in A for l in c}) for k, A in As.items()}
        bvars = {k: sorted({v for p in B[1] for v in p}) for k, B in Bs.items()}
        fixed_a = {k: rng.sample(v, S) for k, v in avars.items()}
        fixed_b = {k: (rng.sample(v, S), [rng.choice((1, -1)) for _ in range(S)]) for k, v in bvars.items()}
        streams = {}
        for sname in ('reusable', 'fresh'):
            qs = []
            for _ in range(Q):
                sa, sb = rng.choice((False, True)), rng.choice((False, True))
                if sname == 'reusable':
                    av, (bv, sg) = fixed_a[sa], fixed_b[sb]
                else:
                    av, bv, sg = rng.sample(avars[sa], S), rng.sample(bvars[sb], S), [rng.choice((1, -1)) for _ in range(S)]
                qs.append((sa, sb, [(a, b, s) for a, b, s in zip(av, bv, sg)]))
            streams[sname] = qs
        res = {}
        for sname, qs in streams.items():
            comp = Cache(d)
            cum = {'cold': [], 'compiled': [], 'direct': []}
            acc = Counter()
            closure_cpu = Counter()
            verdicts = Counter()
            for i, (sa, sb, pairs) in enumerate(qs):
                A, (B, _, _) = As[sa], Bs[sb]
                F, fB = X7.compose(A, B, pairs)
                shared_F, shared_B = [a for a, _, _ in pairs], [b for _, b, _ in pairs]
                t0 = time.process_time()
                v1, ok1, c1 = answer(F, shared_F, shared_B, A, B, fB, pairs, Cache(d), d, f'{sname}_{i}_cold')
                acc['cold'] += time.process_time() - t0
                closure_cpu['cold'] += c1
                t0 = time.process_time()
                v2, ok2, c2 = answer(F, shared_F, shared_B, A, B, fB, pairs, comp, d, f'{sname}_{i}_comp')
                acc['compiled'] += time.process_time() - t0
                closure_cpu['compiled'] += c2
                t0 = time.process_time()
                v3, ok3, c3 = direct(F, d, f'{sname}_{i}_direct')
                acc['direct'] += time.process_time() - t0
                closure_cpu['direct'] += c3
                assert v1 == v2 == v3 and ok1 and ok2 and ok3, (sname, i, v1, v2, v3, ok1, ok2, ok3)
                verdicts[v1] += 1
                for k in cum:
                    cum[k].append(round(acc[k], 4))
            be = lambda a, b: next((i + 1 for i in range(Q) if cum[a][i] < cum[b][i] and all(cum[a][j] < cum[b][j] for j in range(i, Q))), None)
            res[sname] = dict(queries=Q, verdicts=dict(verdicts), all_checked=True,
                              total_cpu={k: round(v, 3) for k, v in acc.items()},
                              per_query_cpu={k: round(v / Q, 4) for k, v in acc.items()},
                              closure_and_check_cpu={k: round(v, 3) for k, v in closure_cpu.items()},
                              compiled_cache=dict(states=len(comp.cache), hits=comp.t['hits'], misses=comp.t['misses'],
                                                  miss_solve_cpu=round(comp.t['miss_solve_cpu'], 3),
                                                  hit_cpu=round(comp.t['hit_cpu'], 4), key_cpu=round(comp.t['key_cpu'], 4),
                                                  stored_bytes=comp.stored_bytes()),
                              break_even_compiled_vs_direct=be('compiled', 'direct'),
                              break_even_compiled_vs_cold=be('compiled', 'cold'),
                              cumulative=cum)
            print(json.dumps({k: v for k, v in res[sname].items() if k != 'cumulative'}), flush=True)
    finally:
        X7.N_B = saved_n
        V105.allowed_tuples = saved
    (OUT / ('run.json' if (n_b, v_a) == (4, 8) else f'run_{n_b}_{v_a}.json')).write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    import sys
    main(*map(int, sys.argv[1:3]))
