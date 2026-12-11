# X40: exact-cover search with randomized ties and restarts (mostly negative)

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X40 (SAT witnesses, after X34).

## Setup

* **Model.** X34's exact-cover model: columns are the exactly-one groups and rows are literals. The instance must be a pure exact cover, which is checked; otherwise the arm declines.
* **Search.** Algorithm X with:
  * **random tie-breaking** among the minimum-size columns;
  * **random row order** within the chosen column;
  * **Luby restarts:** run budgets of 1, 1, 2, 1, 1, 2, 4, … × 2,000 nodes, until the cold 10 s clock (RLIMIT_CPU, with the model check on the original bytes inside). The seed is crc32 of the source id.
* **Inputs:**
  * X34's 10 open sources: X21's exact4_164 and random_sat_198 with their renamings, plus fresh exact4_164 × 3, random_sat_198 × 2 and random_sat_120 seed 2;
  * 12 new fresh instances at the hard sizes: V98.exact4 at n = 164 and V101.random_family at n = 198, seed 40040, 6 each.
* **Comparator:** X34's deterministic Algorithm X, rerun on the 12 fresh instances.
* **Command:** `python3 -m experiments.claude_x40_exact_cover_restarts run X34DIR WORKDIR 2`

## Result (34 cold processes; 0 invalid models)

| inputs | arm | certified | timeout | declined (not pure exact cover) |
|---|---|---|---|---|
| X34's 10 open | restarts | **1** (random_sat_120 seed 2: 39 restarts, 188k nodes, 2.9 s) | 9 | 0 |
| 12 fresh (exact4_164 × 6, random_sat_198 × 6) | restarts | 0 | 10 | 2 |
| 12 fresh | deterministic Algorithm X | 0 | 10 | 2 |

## Findings

* **Restarts help only at the margin.** They solved the one n = 120 instance that the deterministic order had missed within 10 s. They solve none of the 18 instances at n = 164 / 198: 8 of X34's open plus 10 fresh pure exact-cover instances.
* **At these sizes the planted exact cover is beyond a Python Algorithm X in 10 s**, with or without randomization. These instances have 164–198 groups, each variable lies in 3–4 groups, and the sets have size 3–4. The search tree grows too fast for a node budget that resets on every restart.
* **2 of the 6 fresh random_sat_198 instances are not pure exact cover** (some clause lies outside every group). Both arms decline them; X34 saw the same with one instance.
* **The SAT residual stays open:** exact4 at n = 164 and random_sat at n = 198. A stronger exact-cover engine (dancing links in a compiled language, or a SAT solver on the exact-cover encoding with good branching) would be the next attempt. It is not done here.

## Files

* Code: `experiments/claude_x40_exact_cover_restarts.py`
* Result: `experiments/results/x40-exact-cover-restarts/run.json`
