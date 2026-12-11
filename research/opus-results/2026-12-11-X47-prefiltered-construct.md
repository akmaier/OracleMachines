# X47: construct behind a linear pre-filter (frozen, paired with X1): +32 net

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X47 (after X44 / X50 / X51).

## Policy (frozen at `8432a91b`, `experiments/results/x47-prefiltered-construct/manifest.json`)

* **Pre-filter.** A single pass after W84's pigeon family and the component union-find:
  * **P1:** n ≥ 2, n divides m − 1, and k = (m − 1)/n ≤ 8.
  * **P2:** every pigeon clause has exactly n literals, one per component.
  * **P3:** every component holds m pigeon literals and the same number of non-pigeon clauses.
* **Why X44 failed.** X44's structure test let large non-PHP CNFs through with n = 2 and k in the hundreds. X46 then regenerated every family at that k.
* **Then:** if the source passes, construct (X46 / X41, oracle-cert-4, v4 check) runs with a 5.0 s slice; X1 w6order follows on the same 10 s RLIMIT clock.
* **Deviation from the row's sketch** (construct after w8 at 1.0 s). On W6, construct needs up to 4.2 s (X44), and only PHP-shaped sources now reach it.
* **Pre-check before freezing.** The filter passes 77 / 77 of X44's construct certificates and declines 92 / 108 of its slices. The other 16 are PHP-named.
* **Paired design.** Each source runs X47 and X1 w6order back to back, with the arm order alternating, 3 sources in parallel (X33 rule).
* **Command:** `python3 -m experiments.claude_x47_prefiltered_construct run W6DIR`

## Result (W6's 3,500)

| | X1 w6order (paired, same load) | **X47** | X44 (unpaired) |
|---|---|---|---|
| certified | 3,386 | **3,418** | 3,369 |
| only this arm | 3 | **35** | — |
| wrong / errors | 0 / 0 | 0 / 0 | 0 / 0 |

* **Net +32 over X1 under equal load. The exact sign test (35 : 3) gives p < 10⁻⁷.**
  * All 35 gains are construct certificates on weak-PHP sources.
  * X47 also exceeds X1's earlier unpaired 3,415 (X1 run alone, lighter load).
* **The pre-filter.**
  * 128 sources pass, all UNSAT; **no SAT source passes**. Of the 128, construct certifies 84, v67 31, and 13 time out.
  * Pre-filter CPU: median 0.017 s, 99th percentile 0.28 s, maximum 1.17 s.
  * Construct hit its 5 s slice on 9 sources, against 108 in X44.
* **The 3 X1-only sources** are SAT siblings (`wphp_subset_sat_5_4`, `wphp_sinz_sat_4_64`, `wphp_bubble_sat_3_64`).
  * X1 certifies them at 9.75–9.9 s.
  * X47's pre-filter declined them, but only after 0.27–0.68 s: it builds W84's pigeon family and the union-find on large CNFs.
  * That time pushes CDCL past the clock. This is the residual cost of the pre-filter.
* **Construct certificates:** 84, of which X1 also certifies 49 (by v67 or CDCL). The maximum construct total is 7.7 s.
* **Still open in both arms:** 79.

## Consequence

* **The recognize-and-construct step is now a net gain under one clock.** The certified total is 3,418 under paired load, and X44's slice losses are gone.
* The remaining cost is the pre-filter on large CNFs (3 SAT edge losses).
* A cheaper P0 would remove it. P0 would reject when the number of clauses of length n is not m, counting clause lengths without building W84's pigeon family. That is a candidate refinement.

## Files

* Code: `experiments/claude_x47_prefiltered_construct.py`
* Manifest: `experiments/results/x47-prefiltered-construct/manifest.json`
* Results: `experiments/results/x47-prefiltered-construct/run.jsonl`, `run.json`
