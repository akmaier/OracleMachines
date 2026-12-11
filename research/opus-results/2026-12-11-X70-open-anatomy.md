# X70: anatomy of W6's 44 sources open after X59

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X70 (after X59).

## Design (`experiments/claude_x70_open_anatomy.py`)

* **Sources.** The 44 W6 sources that neither arm of X59's paired run certified (23 SAT, 21 UNSAT), with bytes unchanged.
* **Structure** (one probe process): clause and variable counts, clause-length profile, X57 sat-shape, X56 P0, X47 pre-filter, and the number of X60 shape classes.
* **Routes without the 10 s clock,** each in its own cold process with RLIMIT_CPU = 120 s:
  * **pair:** X53 pair → any, only if sat-shaped.
  * **shape:** X66 classes + counter choice + trim, only if the pre-filter passes; v4-checked.
  * **cdcl:** V89 CDCL. A SAT model is checked by `verify_model`; an UNSAT trace by the standalone verifier.
* **Command:** `python3 -m experiments.claude_x70_open_anatomy W6DIR`

## Result: 0 wrong, every decided answer checked

| blocker | sources | which |
|---|---|---|
| **decided by CDCL in ≤ 30 s** | 8 | **random_200_1 (SAT, 0.7 s)**, **sat_400_0.25 ×2 (SAT, 2.0 s)**, **wphp_bubble_sat_4_64 (SAT, 1.7 s)**, exact4_sat_renamed_84 (SAT, 7.0 s), ordering_drop_pred_60 (SAT, 7.2 s), complete_q5_11 / _renamed (UNSAT, 17.6–19.4 s) |
| decided by shape in ≤ 30 s | 2 | wphp_adder_3_64 (10.7 s), wphp_commander_4_64 (22.2 s) |
| decided by shape in 30–120 s | 4 | wphp_4_5 (31.6 s), wphp_adder_4_64 (32.5 s), wphp_totalizer_5_64 (41.9 s), wphp_bubble_4_64 (112 s) |
| decided by pair-first in ≤ 30 s | 1 | wphp_adder_sat_4_64 (7.8 s) |
| **none in 120 s** | **29** | random 3-SAT UNSAT (random_200_2, random_250 ×2, rand5_50), planted / structured SAT (sat_200_2 ×2, sat_400_{0.5,1,2,4} ×2, exact4_sat_164 ×2, random_sat_{120,198} ×4), scheduling UNSAT (sched_4 ×2, sched_subset_4_400), ordering UNSAT (ordering_{40,60} plain and renamed), wphp_subset_{4,5}_4 |

* **15 of the 44 fall to a known route with more time.** 4 of them are **fast in isolation but lost the one-clock race:**
  * `random_200_1` (0.7 s), `sat_400_0.25_0` / `_1` (2.0 s) and `wphp_bubble_sat_4_64` (1.7 s) are decided by V89 CDCL alone.
  * Under X59's policy they spent 1.5 s on w8 and 4.5 s on v67 (or 6.5 s on pair-first) first. The final CDCL route then did not finish in the remaining ~4 s.
  * Whether X1's final CDCL route is slower than V89 on these sources is not established here. It is a candidate cause alongside the clock spent before it.
* **The 6 PHP-UNSAT sources need the shape route with 11–112 s.** These are the large k ≥ 4, n = 64 holes and `wphp_4_5`. They are build-bound (X66).
* **The 29 undecided in 120 s** are random and planted 3-SAT, scheduling, ordering, and the subset encodings `wphp_subset_{4,5}_4`.
  * The subset encodings fail the pre-filter. With n = 4 holes of C(m, k + 1) clauses, they are structurally PHP but very large.
  * None of this week's routes targets these 29.
* **The structure probe explains the routing.**
  * Only the two `wphp_*_sat_4_64` sources pass sat-shape.
  * Only the six PHP-UNSAT sources pass the pre-filter.
  * Everything else has 1–21 shape classes but fails the pigeon-structure tests, so it goes straight to X1's routes.

## Consequence

* **A cheap next gain is ordering.** Run a short CDCL slice (for example 1 s, like X22's interleave) **before** v67 for sources that fail every structure test.
  * The 4 fast CDCL sources suggest that this recovers some open SAT sources at little cost. It needs a paired run, because X22 lost SAT late-CDCL rescues with interleaving.
* **The real frontier is the 29 sources with no structure this week's routes can use:** random / planted 3-SAT, scheduling and ordering.

## Files

* Code: `experiments/claude_x70_open_anatomy.py`
* Result: `experiments/results/x70-open-anatomy/run.json`
