"""AA15: does cross-query reuse repay its compilation cost on a genuine stream?

Streams, frozen here (order and boundary values fixed by the seeds below):
  shared     one component A = Y10.component(fam, 5, 'sat') (fam = F1, F2, F3 in three runs); boundary variables = the
             first literal of pigeons 0..3 (4 variables); query q = A + the units of a boundary assignment sigma_q; sigma
             walks the 4-bit Gray code (exactly one boundary condition changes per query), 16 distinct assignments, then
             the same walk again (32 queries)
  unrelated  12 queries, each a different component (Y10 families F1-F3 x n = 4, 5 x sat / unsat) with a seeded random
             boundary assignment: nothing can be reused
Arms (one process, CPU by time.process_time, wall by time.perf_counter, peak memory by tracemalloc):
  cold       per query: V89 CDCL on the query, then the answer checked (model against every query clause, or the CDCL
             trace RUP-checked on the query)
  warm       compile once per component: V89 on A + sigma for all 2^4 boundary assignments, caching each model or RUP trace
             (compilation includes checking every cached trace once); per query: look up sigma, then check the cached
             answer on the query itself (model check or RUP check: A + sigma's units are exactly the query's clauses); a
             component change invalidates the cache (recompile), counted
Reported: per-query CPU for both arms, compilation CPU and cache size, the break-even query count
k* = compile / (cold per query - warm per query) when warm is cheaper per query, or the verified interval with no
break-even; every answer checked, cold and warm verdicts compared.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aa15_stream_reuse
Written by Opus (Claude Opus 5.5) for todo.md task AA15.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import random
import time
import tracemalloc

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_y10_cross_encodings as Y10

import sys
sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/aa15-stream-reuse')


def boundary(A):
    pig = [c for c in A if all(l > 0 for l in c) and len(c) > 2][:4]
    return [c[0] for c in pig]


def gray(k):
    return [tuple((i ^ (i >> 1)) >> b & 1 for b in range(k)) for i in range(2 ** k)]


def solve_checked(cnf):
    st, res = V89.cdcl([tuple(c) for c in cnf], Counter())
    if st == 'SAT':
        ok = all(any(res.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
        return st, res, ok
    ok, _ = VC.check_rup(VC.normalize([list(c) for c in cnf]), [list(c) for c in res])
    return st, res, ok


def check_cached(cnf, st, res):
    if st == 'SAT':
        return all(any(res.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
    ok, _ = VC.check_rup(VC.normalize([list(c) for c in cnf]), [list(c) for c in res])
    return ok


def run_stream(queries):
    """queries: list of (component key, A, sep, sigma). Returns per-arm accounting."""
    out = dict(cold=dict(cpu=0.0, wall=0.0, answers=[]), warm=dict(cpu=0.0, wall=0.0, compile_cpu=0.0, compiles=0, invalidations=0, answers=[]))
    tracemalloc.start()
    for key, A, sep, sig in queries:                     # cold
        q = [tuple(c) for c in A] + [(v if b else -v,) for v, b in zip(sep, sig)]
        t, w = time.process_time(), time.perf_counter()
        st, res, ok = solve_checked(q)
        out['cold']['cpu'] += time.process_time() - t
        out['cold']['wall'] += time.perf_counter() - w
        out['cold']['answers'].append((st, ok))
    cold_peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.reset_peak()
    cache, cur = {}, None
    for key, A, sep, sig in queries:                     # warm
        t, w = time.process_time(), time.perf_counter()
        if key != cur:
            if cur is not None:
                out['warm']['invalidations'] += 1
            tc = time.process_time()
            cache = {}
            for s in product((0, 1), repeat=len(sep)):
                q = [tuple(c) for c in A] + [(v if b else -v,) for v, b in zip(sep, s)]
                cache[s] = solve_checked(q)
            out['warm']['compile_cpu'] += time.process_time() - tc
            out['warm']['compiles'] += 1
            cur = key
        st, res, _ = cache[sig]
        q = [tuple(c) for c in A] + [(v if b else -v,) for v, b in zip(sep, sig)]
        ok = check_cached(q, st, res)
        out['warm']['cpu'] += time.process_time() - t
        out['warm']['wall'] += time.perf_counter() - w
        out['warm']['answers'].append((st, ok))
    warm_peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    n = len(queries)
    cold_q = out['cold']['cpu'] / n
    warm_q = (out['warm']['cpu'] - out['warm']['compile_cpu']) / n
    comp = out['warm']['compile_cpu'] / max(1, out['warm']['compiles'])
    agree = all(a[0] == b[0] for a, b in zip(out['cold']['answers'], out['warm']['answers']))
    checked = all(a[1] for a in out['cold']['answers']) and all(b[1] for b in out['warm']['answers'])
    be = comp / (cold_q - warm_q) if cold_q > warm_q else None
    return dict(queries=n, cold_cpu=round(out['cold']['cpu'], 3), warm_cpu=round(out['warm']['cpu'], 3), cold_wall=round(out['cold']['wall'], 3),
                warm_wall=round(out['warm']['wall'], 3), compile_cpu=round(out['warm']['compile_cpu'], 3), compiles=out['warm']['compiles'],
                invalidations=out['warm']['invalidations'], cold_per_query=round(cold_q, 4), warm_per_query_after_compile=round(warm_q, 4),
                break_even_queries=round(be, 2) if be else None, peak_mem_cold_kb=cold_peak // 1024, peak_mem_warm_kb=warm_peak // 1024,
                verdicts_agree=agree, all_checked=checked, sat=sum(a[0] == 'SAT' for a in out['cold']['answers']))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    for fam in ('F1', 'F2', 'F3'):
        A, _ = Y10.component(fam, 5, 'sat')
        sep = boundary(A)
        walk = gray(len(sep))
        queries = [(fam, A, sep, s) for s in walk + walk]
        res[f'shared_{fam}'] = run_stream(queries)
        print(fam, json.dumps(res[f'shared_{fam}']), flush=True)
    rng = random.Random('aa15:unrelated')
    queries = []
    for fam in ('F1', 'F2', 'F3'):
        for n in (4, 5):
            for truth in ('sat', 'unsat'):
                A, _ = Y10.component(fam, n, truth)
                sep = boundary(A)
                queries.append((f'{fam}{n}{truth}', A, sep, tuple(rng.randrange(2) for _ in sep)))
    res['unrelated'] = run_stream(queries)
    print('unrelated', json.dumps(res['unrelated']), flush=True)
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
