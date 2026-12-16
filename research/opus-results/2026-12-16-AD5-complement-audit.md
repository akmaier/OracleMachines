# AD5 (claim half true): The frozen union (v7k23) decides 99.07 % of AC16's W6 remainder (3,205 / 3,235), but not through three fallbacks. The top three routes cover only 79.1 %, and five routes are needed for ≥ 95 %. 30 remainder sources stay undecided (16 SAT / 14 UNSAT), all timeouts and listed explicitly. No duplicated byte hashes

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AD5.

## Method (`experiments/claude_ad5_complement_audit.py`; no new solver runs)

**Inputs:**
* AC16's cell per W6 source;
* v7k23's decision per W6 source from X251's W6 run: arm label `v7k17` = v7k23, 10 s CPU, certificates replayed there.

**Claim tested:** the union decides ≥ 95 % of the remainder (C7) through at most three routes.

**Results file:** `run.json` `8f20d232…`, which includes the full undecided list.

## Result

**Per AC16 cell (W6), decided by v7k23 / sources:**

| cell | SAT | UNSAT |
|---|---|---|
| C3 ordering | — | 15 / 15 |
| C6 capacity structure | 80 / 80 | 159 / 170 |
| **C7 remainder** | **1,853 / 1,869** | **1,352 / 1,366** |

**Routes deciding the remainder (3,205 decisions):**

| route | decisions | cumulative share of the remainder |
|---|---|---|
| v67 (shape / class-proof portfolio) | 1,105 | 34.2 % |
| probsat | 947 | 63.4 % |
| cdcl | 506 | **79.1 %** (top 3) |
| cdcl_first (X257) | 292 | 88.1 % |
| w8 | 231 | **95.3 %** (5 routes) |
| transcript_parity / onehot3 / onehot5 | 45 / 38 / 6 | |
| hall_csp | 22 | |
| pair_first_pair / drop_pred_direct | 7 / 6 | |

* **The "≤ 3 fallbacks" claim is false.** Three routes reach 79.1 %; ≥ 95 % needs five (v67, probsat, cdcl, cdcl_first, w8).
* **The "≥ 95 % decided" claim is true:** 99.07 %.
* **Duplicated byte hashes in the remainder:** 0. W6 is deduplicated by bytes, so no logical alias inflates these counts.

**Undecided remainder (30 sources, all timeouts at 10 s), grouped by generator family:**

| truth | families (count) |
|---|---|
| SAT (16) | random_sat / random_sat_renamed (4), exact4_sat (3), sat_400 shaped Hall (2), wphp_*_sat at n = 64 (adder 2, sinz, bubble, order, subset: 6), lin5_planted (1) |
| UNSAT (14) | random 3-CNF n = 200–250 (3), rand5_50 (1), sched / sched_subset / sched_adder at 200–400 (4), wphp_subset n = 4–5 (2), complete_q5 (2), a240_k3 (1), v47_d12 (1) |

* **Sizes:** from 852 clauses / 11.8 KB (random_200_2) to 336,320 clauses / 7.9 MB (wphp_adder_sat_4_64). The full list with IDs, sizes and truth is in `run.json`.

**C6 (capacity structure):** 11 UNSAT sources are not decided. Those are capacity-route frontiers (X246 / X256), not remainder sources.

## Reading

* **The remainder is not "a few search fallbacks".** It is a long tail of eleven routes, five of them needed for 95 %. Coverage there rests on generic search (v67's class proofs, probSAT, CDCL), not on recognition.
* **The 30 undecided sources are the explicit open list for W6.**
  * Random 3- / 5-CNF near the threshold (AC1's proof-length frontier).
  * Large wphp SAT instances at n = 64: no SAT route reaches them in 10 s, while their UNSAT siblings are handled by capacity routes.
  * Scheduling capacity instances and complete_q5 (UNSAT).
  * They are the natural targets for AD2-style SAT recovery and AD3-style refutations.

## Files

* Code: `experiments/claude_ad5_complement_audit.py`
* Results: `experiments/results/ad5-complement-audit/run.json`
