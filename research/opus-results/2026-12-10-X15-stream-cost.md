# X15: representation and query cost on a stream

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task X15 (built on X7).

## Setup

* **Queries.** Each query is a composition F = A ⋈ B through s = 2 shared variables (X7.compose).
  * A is Tseitin mod 3 (V117, d = 3), SAT or UNSAT.
  * B is W111's modulo totalizer: weak PHP(2n + 1, n) (UNSAT) or the tight PHP(2n, n) (SAT).
* **Answers.** Every query's answer is a whole-source model or RUP certificate, **checked by the standalone verifier on F's bytes**, for every strategy. All three strategies gave the same verdict on every query, and every answer was checked (asserted in the run).
* **Strategies:**
  * **cold:** X7's per-σ solving with a fresh cache per query, i.e. a rebuild every time;
  * **compiled:** one persistent cache. The first time a (component, separator) appears, it is compiled: all 2^s conditionings are solved and checked. Later queries are exact lookups. Closure (gluing or lifting) and the whole-source check are paid per query;
  * **direct:** V89 CDCL on F, then its model or RUP trace is written and checked.
* **Streams** (seed 15015, 40 queries each):
  * **reusable:** each component has one fixed separator, and queries draw (A, B) from the 2 × 2 pool;
  * **fresh:** every query draws a new separator, so **no cached relation is reusable** (the control).
* **Command:** `python3 -m experiments.claude_x15_stream_cost [n_B v_A]`

## Result

| size | stream | queries (UNSAT / SAT) | cold total | compiled total | direct total | compiled: states / hits / misses | compile CPU (misses) | lookup CPU (hits; key hashing) | closure + check CPU (cold / compiled / direct) | stored | break-even compiled vs cold | compiled vs direct |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A v = 8, B n = 4 | reusable | 29 / 11 | 10.1 s | **2.27 s** | 2.14 s | 16 / 304 / 16 | 0.60 s | 0.023 s; 0.026 s | 1.64 / 1.63 / 1.25 s | 112 kB | **2 queries** | **never** |
| | fresh | 28 / 12 | 12.6 s | 12.5 s | **4.31 s** | 316 / 4 / 316 | 9.63 s | 0.0003 s; 0.033 s | 2.85 / 2.86 / 2.54 s | 1.95 MB | 31 | never |
| A v = 12, B n = 4 | reusable | 29 / 11 | 17.8 s | 5.71 s | **3.57 s** | 16 / 304 / 16 | 0.80 s | 0.026 s; 0.030 s | 4.94 / **4.84** / 1.98 s | 159 kB | **1** | never |
| | fresh | 25 / 15 | 16.5 s | 16.2 s | **5.14 s** | 320 / 0 / 320 | 11.04 s | 0; 0.038 s | 5.24 / 5.15 / 2.89 s | 2.28 MB | 3 | never |

* A third size (A v = 10, B n = 5) did not finish within 50 minutes, and the run was stopped. The per-σ CDCL solves of the larger modulo totalizer (PHP(11, 5)), which the RUP closure needs, are too slow.

## Findings

* **Compiling beats rebuilding almost at once when components recur.**
  * Break-even against cold is 1–2 queries on the reusable stream. Over 40 queries, 16 states are compiled and 304 lookups are hits.
  * Exact lookups are nearly free: 0.02–0.03 s in total, including key hashing.
* **Compiling never beats solving the query directly at these sizes.** The bottleneck is **proof lifting and checking, not solving**.
  * The compiled strategy still builds the lifted RUP certificate for F (every σ-refutation weakened by ¬σ, plus 2^s − 1 lines) and checks it on F's bytes for every query.
  * At v = 12 that is 4.84 of its 5.71 s. Direct CDCL's own trace is shorter and is checked in 1.98 s in total.
  * The lookup saves the component solves (0.8 s compiled once), but not the per-query closure.
* **Negative lookups and the no-reuse stream.**
  * Misses cost a hash of the component bytes (0.03–0.04 s in total over 320 lookups) plus the full solve.
  * When nothing recurs, compiling equals cold rebuilding (12.5 vs 12.6 s; 16.2 vs 16.5 s), stores 2 MB of unusable proofs, and is 3× slower than direct.
* **Model lifting** (SAT) is cheap: gluing two stored models and one model check per query. Nearly all closure cost is on the UNSAT side.

## What would change the break-even

* **A verifier kind that checks "split on Sep, then a per-σ certificate"** (X7's proposal) would remove the per-query lifting. A cached per-σ certificate could then be referenced instead of copied into a whole-source RUP proof, and the per-query cost would fall to the lookups plus a check of the split.
* **Harder components.** The advantage appears only when direct solving of F costs more than the closure. At v ≤ 12 and n = 4, CDCL solves F in about 0.09–0.13 s per query, so there is no room. The next size (n = 5) makes the per-σ RUP solves themselves the obstacle. In other words, the RUP closure ties the cache to CDCL's cost on the components.

## Files

* Code: `experiments/claude_x15_stream_cost.py`
* Results: `experiments/results/x15-stream-cost/run.json` (v = 8) and `run_4_12.json` (v = 12), with cumulative CPU per query and strategy
