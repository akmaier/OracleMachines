# AF5 (claim falsified): Plain V89 CDCL with a 60 s budget decides 5 of the 18 W6 sources still undecided after AE5 / AF6, short of the claimed half. The 5 are complete_q5 ×2, random_200_2 (UNSAT) and lin5_planted, exact4_sat_renamed_84 (SAT), all with checked models or RUP proofs. The other 13 time out at 60 s, so they are not merely budget-bound at 10 s, and most of the remainder needs more than a 6× budget

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AF5.

## Method (`experiments/claude_af5_cdcl_budget.py`)

**Sources:** AD5's undecided list minus the 12 that AE3 / AE5 / AF6 certify; 18 sources.

**Run:** V89 CDCL with a 60 s CPU slice per source (V93), three in parallel.
* SAT models are checked on every clause.
* UNSAT learned-clause proofs are checked by check_rup on the source, with the check capped at 300 s.

**Load:** host load fell from ≈ 19 to 5–7 during the run, so the conditions were mixed.

**Harness bug, corrected from the recorded CPU.** V93.run_slice returns None on expiry, and the first harness unpacked that value. The resulting TypeError marked 13 sources as "error" at 60.1–60.4 s. They are relabelled as timeouts in `run.json`, and the harness is fixed. No source was rerun.

**Results file:** `run.json` `61e4d0d8…`.

## Result

| W6 id | source | truth | CDCL at 60 s | CPU | check |
|---|---|---|---|---|---|
| 02186 | random_200_2 | UNSAT | **UNSAT** | 49.0 s | RUP ✓ (44,130 lines, 134 s) |
| 03201 | complete_q5_11 | UNSAT | **UNSAT** | 6.0 s | RUP ✓ (2,539 lines, 13 s) |
| 03231 | complete_q5_renamed_11 | UNSAT | **UNSAT** | 5.8 s | RUP ✓ (2,725 lines, 14 s) |
| 03446 | lin5_planted_renamed_80_1.0 | SAT | **SAT** | 2.3 s | model ✓ |
| 03116 | exact4_sat_renamed_84 | SAT | **SAT** | 6.6 s | model ✓ |
| 02188, 02189 | random_250_1 / _2 | UNSAT | timeout | 60 s | — |
| 02235 | rand5_50 | UNSAT | timeout | 60 s | — |
| 02298 | v47_d12_60_0 | UNSAT | timeout | 60 s | — |
| 02776 | a240_k3_n1_0_0 | UNSAT | timeout | 60 s | — |
| 02401, 02403 | sat_400_2_1 / 4_0 (shaped Hall) | SAT | timeout | 60 s | — |
| 03080, 03118 | exact4_sat_164 / renamed_164 | SAT | timeout | 60 s | — |
| 03171, 03172, 03189, 03190 | random_sat 120 / 198 (± renamed) | SAT | timeout | 60 s | — |

**Decided and checked: 5 / 18** (3 UNSAT, 2 SAT). The claim needed ≥ 9.

## Reading

* **Most of the remainder is not budget-bound at 6× the clock.**
  * The 4 random-SAT and 2 exact4_sat_164 sources call for local search: probSAT is the union's SAT route, and it also timed out in the panels.
  * The 2 shaped-Hall SAT sources call for X241 / AC6's Hall CSP (AF3).
  * The 5 random / structured UNSAT sources call for proofs far longer than 60 s of CDCL produces (AC1: 11–153 s with checking).
* **The decided five were near the 10 s clock** (complete_q5 at 6 s, exact4_84 at 6.6 s, lin5 at 2.3 s), except random_200_2 at 49 s. They are clock or variance cases in the union, not structural gaps.

## Files

* Code: `experiments/claude_af5_cdcl_budget.py` (fixed)
* Results: `experiments/results/af5-cdcl-budget/run.json` (relabelled)
