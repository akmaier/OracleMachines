# AA15: on a one-boundary-bit-per-query stream the compiled cache breaks even after 26–33 queries; on a stream of unrelated components it never does (warm costs 93× cold)

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task AA15.

## Setup (`experiments/claude_aa15_stream_reuse.py`, base `4b6860d5`)

* **Shared stream (frozen).**
  * One component A = Y10 `component(fam, 5, 'sat')` for fam = F1, F2, F3 (three runs).
  * Boundary: the first literal of the first four pigeon clauses (4 variables).
  * Query = A plus the units of one boundary assignment σ. σ walks the 4-bit Gray code, so **exactly one boundary condition changes per query**: the 16 distinct boundaries, then the same walk again, 32 queries in all.
* **Unrelated stream (frozen).** 12 queries, each a different component (F1–F3 × n = 4, 5 × sat / unsat) with a seeded random boundary assignment (seed `aa15:unrelated`).
* **Cold arm:** V89 CDCL per query, then the answer is checked on the query (model against every clause, or the CDCL trace RUP-checked).
* **Warm arm:** compiles each component once (V89 on A + σ for all 16 σ, every cached model / trace checked once). Each query then looks up σ and re-checks the cached answer on the query itself. A component change invalidates the cache and recompiles.
* **Charged to warm:** compilation, invalidations and the per-query checks.
* **Measurement:** CPU by `process_time`, wall by `perf_counter`, peak memory by `tracemalloc`; one process, this machine (CPython 3.15.1 x86_64, about 1.8–2× slower than the reviewer's).
* **Command:** `python3 -m experiments.claude_aa15_stream_reuse`.
* **Results file:** `experiments/results/aa15-stream-reuse/run.json`, sha256 `72587106…cae1`.

## Results

| stream | queries | cold CPU | warm CPU (incl. compile) | compile CPU | compiles / invalidations | cold / query | warm / query after compile | break-even k* | peak mem cold / warm |
|---|---|---|---|---|---|---|---|---|---|
| shared F1 | 32 | 0.179 s | 0.172 s | 0.093 s | 1 / 0 | 5.6 ms | 2.4 ms | **29.7** | 172 / 266 KB |
| shared F2 | 32 | 0.397 s | 0.354 s | 0.199 s | 1 / 0 | 12.4 ms | 4.8 ms | **26.3** | 362 / 398 KB |
| shared F3 | 32 | 0.188 s | 0.192 s | 0.096 s | 1 / 0 | 5.9 ms | 3.0 ms | **33.2** | 134 / 226 KB |
| unrelated | 12 | 1.60 s | 149.2 s | 148.4 s | 12 / 11 | 133 ms | 68 ms | none in the stream | 11.8 / 52.8 MB |

Wall time matches CPU within 1 % in every row.

* **Every answer is checked, and the cold and warm verdicts agree on all 108 queries.** The shared streams have 22 SAT queries of 32 each; the unrelated stream has 3 SAT of 12.
* **Shared stream: reuse just about pays at the stream's length.**
  * k* = compile / (cold − warm per query) = 26–33 queries. The 32-query stream ends right at break-even: warm is 4 % and 11 % cheaper on F1 and F2, and 2 % dearer on F3.
  * Compiling costs about 16 cold solves, since it enumerates the 16 boundaries. The cached answer still has to be re-checked on every query, which costs about half a cold query. That bounds the saving to roughly 2×.
  * The cache pays only when each boundary recurs about twice or more, i.e. on streams longer than about 2 × 2^|boundary|.
* **Unrelated stream: no break-even exists.**
  * Each component is used exactly once, so each compile is invalidated after a single query (11 invalidations).
  * Compilation enumerates every boundary of each component, including hard UNSAT boundary cases that the stream never asks for. It costs 148 s against 1.6 s cold: **warm is 93× dearer, with a 4.5× higher memory peak.**
  * Break-even would need about 191 queries per component; the stream provides one. This is the verified "no break-even" interval for this stream (1 query per component).

## Consequence

* **Compile-per-component reuse should be gated on the expected repeats per boundary.** With 2^|B| boundaries per component, enabling it is worth it only when about 2 × 2^|B| or more queries are expected on the same component.
* **Lazy caching would avoid the unrelated-stream blow-up.** That means solving only the σ actually asked for and memoising it: it never solves an unqueried boundary. On the shared stream its cost would be 16 cold solves plus 32 checks. Not measured here.
* **What was not measured:** X121's separators themselves (this uses Y10 components with a 4-variable pigeon boundary as the stand-in), and lazy caching.

## Files

* Code: `experiments/claude_aa15_stream_reuse.py`
* Results: `experiments/results/aa15-stream-reuse/run.json`
