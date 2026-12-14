# X180: both X179 levers are small: on a cache hit, ordering already takes one descent per hole and 64–70 % of it is the graph build and initial refinement, and a second trim shortens the stored class proofs by 0.37 %; no extra X168 group would fit the 10 s clock

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task X180.

## Setup (`experiments/claude_x180_cached_levers.py`, base `19875ca2`)

Inputs: X179's n = 48 / 56 inputs (renaming t3 of each X168 group), with X174's final cache (12 class files).

* **(a) Ordering.** Per input, X103 ordering (first-largest) of every hole with the cached pre-walk forms as the known set, exactly as the cached query does. Measured:
  * CPU, refinements, leaves and known-form hits;
  * the same calls cut right after the graph build and initial colour refinement (LEAVES = 0). This is the part that any refinement-based invariant hash or matching (the X180 proposal) would still pay.
* **(b) Proofs.** A second X54 trim pass over every stored (already trimmed) class proof.
* **Results file:** `run.json` (`ed69fb11…`).

The matching implementation itself was not built: (a) shows that its possible saving is bounded by the descent alone.

## Result

**(a) Ordering:**

| input | holes | order CPU (s) | build + initial refine (s) | descent (s) | initial share | refines / hole | known hits | max leaves |
|---|---|---|---|---|---|---|---|---|
| S1 n48 | 48 | 3.67 | 2.51 | 1.16 | 68 % | 46.2 | 48 / 48 | 1 |
| S2 n48 | 48 | 5.21 | 3.33 | 1.88 | 64 % | 38.7 | 48 / 48 | 1 |
| S1 n56 | 56 | 5.42 | 3.81 | 1.61 | 70 % | 51.0 | 56 / 56 | 1 |
| S2 n56 | 56 | 7.86 | 5.06 | 2.80 | 64 % | 41.4 | 56 / 56 | 1 |

* **With the cached forms, every hole stops at its first leaf** (one leaf, a known-form hit). Without them, X179's S1 n = 48 probe reached 117 leaves and 11,260 refinements in 8.3 s.
* **The search is already minimal.** What remains is one individualize-and-refine descent (39–51 refinements per hole) and, mostly, building each hole's literal / clause graph and its initial refinement.

**(b) Second trim:** the 12 stored proofs go from 30,202 to 30,089 lines (**−0.37 %**; per class 0–1.2 %), at 0.6–4.4 s per class.

## Bounds on X179's query totals

Assuming the matching lever removed all of the descent:

| | X179 total | descent removed |
|---|---|---|
| S1 n48 | 8.45 s | 7.3 s (already under 10 s) |
| S2 n48 | 12.45 s | 10.6 s |
| S1 n56 | 13.77 s | 12.2 s |
| S2 n56 | 17.99 s | 15.2 s |

* **No further group fits the 10 s clock.** Re-trimming does not change the RUP cost measurably.

## Consequence

* **The class-cache line is now bounded by per-hole graph work** (build + initial refinement: 2.5–5.1 s at n = 48 / 56) **and v4's RUP check.**
* **Remaining options are constant-factor engineering, not new search strategy:**
  1. a faster colour refinement (array-based, incremental, or native) that gives identical orders;
  2. building each hole graph once and sharing it between the split test, ordering and the walk.

  Whether 2–3× there brings S2 n = 48 and S1 n = 56 under 10 s is **X181**.

## Files

* Code: `experiments/claude_x180_cached_levers.py`
* Results: `experiments/results/x180-cached-levers/run.json`
