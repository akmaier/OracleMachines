"""X141: lazy boundary caching for query streams (measured alternative to AA15's compile-all reuse).

AA15 (experiments/claude_aa15_stream_reuse.py, unchanged and imported): compiling all 2^4 boundaries of a component
breaks even after 26-33 queries on a shared component and costs 93x cold on unrelated components. Lazy arm: a memo of
answered boundaries per component, solve (V89 + check, exactly AA15's solve_checked) on first request, re-check the
cached answer on the query itself on every later request (AA15's check_cached); a component change drops the memo.
Streams (AA15's, frozen there): shared F1-F3 (Gray walk of 16 boundaries twice, 32 queries), unrelated (12 components);
plus shared4: the same Gray walk four times (64 queries; 4 requests per boundary). Arms per stream, interleaved in one
process: cold (AA15), compile-all (AA15), lazy. CPU by process_time, wall by perf_counter, peak memory by tracemalloc.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x141_lazy_cache
Written by Opus (Claude Opus 5.5) for todo.md task X141.
"""
import json
from pathlib import Path
import random
import time
import tracemalloc

import experiments.claude_aa15_stream_reuse as AA15
import experiments.claude_y10_cross_encodings as Y10

OUT = Path('experiments/results/x141-lazy-cache')


def lazy(queries):
    tracemalloc.start()
    memo, cur, cpu, wall, answers, solves, drops = {}, None, 0.0, 0.0, [], 0, 0
    for key, A, sep, sig in queries:
        t, w = time.process_time(), time.perf_counter()
        if key != cur:
            if cur is not None:
                drops += 1
            memo, cur = {}, key
        q = [tuple(c) for c in A] + [(v if b else -v,) for v, b in zip(sep, sig)]
        if sig in memo:
            st, res = memo[sig]
            ok = AA15.check_cached(q, st, res)
        else:
            st, res, ok = AA15.solve_checked(q)
            memo[sig] = (st, res)
            solves += 1
        cpu += time.process_time() - t
        wall += time.perf_counter() - w
        answers.append((st, ok))
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return dict(cpu=round(cpu, 3), wall=round(wall, 3), solves=solves, invalidations=drops, peak_mem_kb=peak // 1024,
                all_checked=all(a[1] for a in answers)), [a[0] for a in answers]


def streams():
    out = {}
    for fam in ('F1', 'F2', 'F3'):
        A, _ = Y10.component(fam, 5, 'sat')
        sep = AA15.boundary(A)
        walk = AA15.gray(len(sep))
        out[f'shared_{fam}'] = [(fam, A, sep, s) for s in walk * 2]
        out[f'shared4_{fam}'] = [(fam, A, sep, s) for s in walk * 4]
    rng = random.Random('aa15:unrelated')                      # AA15's unrelated stream, same seed and order
    q = []
    for fam in ('F1', 'F2', 'F3'):
        for n in (4, 5):
            for truth in ('sat', 'unsat'):
                A, _ = Y10.component(fam, n, truth)
                sep = AA15.boundary(A)
                q.append((f'{fam}{n}{truth}', A, sep, tuple(rng.randrange(2) for _ in sep)))
    out['unrelated'] = q
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    for name, queries in streams().items():
        base = AA15.run_stream(queries)                        # cold and compile-all, as in AA15
        lz, verdicts = lazy(queries)
        n = len(queries)
        r = dict(queries=n, cold_cpu=base['cold_cpu'], compile_all_cpu=base['warm_cpu'], lazy_cpu=lz['cpu'],
                 lazy_solves=lz['solves'], lazy_invalidations=lz['invalidations'], lazy_peak_mem_kb=lz['peak_mem_kb'],
                 cold_peak_mem_kb=base['peak_mem_cold_kb'], compile_all_peak_mem_kb=base['peak_mem_warm_kb'],
                 lazy_vs_cold=round(lz['cpu'] / base['cold_cpu'], 3), lazy_vs_compile_all=round(lz['cpu'] / base['warm_cpu'], 3),
                 lazy_checked=lz['all_checked'], cold_and_compile_checked=base['all_checked'] and base['verdicts_agree'])
        res[name] = r
        print(name, json.dumps(r), flush=True)
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
