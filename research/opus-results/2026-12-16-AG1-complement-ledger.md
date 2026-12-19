# AG1: The 41-row ledger of W6's complement of the frozen portfolio (11 C6 + 30 C7 timeouts from the frozen X251 run), rebuilt from original bytes at load ≈ 5–7. One-clock portfolio: 15 / 41 decided by some arm (13 by v7k23, 12 by v7k23t, 13 by v7k25), every artifact replayed ok, no wrong answer. 13 of the 15 are decided by the frozen v7k23 itself at 2.6–9.9 s; X251's frozen run timed them out, apparently under heavier load. Only 2 need a new route: wphp SAT via v7k25's matching model. 26 remain; isolated routes add 2 more that no arm decides in one clock. Offline z3 decides 9 that nothing in the portfolio touches

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AG1.

## Method (`experiments/claude_ag1_complement_ledger.py`)

**Sources.**
* The 41 complement sources: the noon review's `audit.json` `partition.w6_unresolved`. Each sha256 was checked against the original bytes before any run.
* SAT control: 00582 c3_exhaustive_8365. C6 has no decided wphp SAT source.
* UNSAT control: 02484 wphp_2_3.

**Columns.** Each column runs in its own process; CPU is the child's user + system time.

| column | what | counts as |
|---|---|---|
| offline | z3, 120 s wall, original CNF. SAT models are checked by verify_model; UNSAT is z3's verdict. | reference only: SAT checked; **UNSAT unchecked**, labelled so |
| isolated | each route alone under one 10 s CPU clock (RLIMIT before reading): ordering (AE11), drop_pred (AD2), matching (AE3), totalizer (AF12's structural stage), hall (AE5), hall_csp_pm seeds 0, 1, 2 (AF3 / AC6) | only with a checked artifact (verify_model, v4, v10) |
| portfolio | v7k23 (frozen, X257), v7k23t (X251's php table), v7k25 (AF12), one 10 s CPU clock each | a decision only if verifier v11 replays the artifact; **only this column counts as a gain** |

**Host.** Load was 5.0 at the start and 5.7 at the end; it touched 9 mid-run.

**Results files:** `ledger.jsonl` `f1875191…`, `summary.json` `24aab7b1…`.

## Summary

| cell | n | offline decided | isolated (any checked route) | v7k23 | v7k23t | v7k25 | any arm |
|---|---|---|---|---|---|---|---|
| C6 (UNSAT) | 11 | 1 | 0 | 5 | 5 | 4 | 5 |
| C7 | 30 | 12 (5 SAT checked, 7 UNSAT unchecked) | 9 | 8 | 7 | 9 | 10 |
| **all 41** | 41 | 13 | 9 | 13 | 12 | 13 | **15** (7 SAT, 8 UNSAT) |

* **Wrong answers:** none. Every returned artifact replayed `cert:ok` or `model:ok`.
* **Controls:** both are decided by all three arms (0.45–0.49 s). The UNSAT control is also certified by the isolated hall route.

## The 41 rows

`—` = no checked artifact (timeout or decline). Offline times are z3 wall seconds.

| id | name | cell | truth | offline | isolated | v7k23 | v7k23t | v7k25 |
|---|---|---|---|---|---|---|---|---|
| 02186 | random_200_2 | C7 | UNSAT | UNSAT 1.2 (unchecked) | — | — | — | — |
| 02188 | random_250_1 | C7 | UNSAT | UNSAT 9.5 (unchecked) | — | — | — | — |
| 02189 | random_250_2 | C7 | UNSAT | UNSAT 6.3 (unchecked) | — | — | — | — |
| 02235 | rand5_50 | C7 | UNSAT | UNSAT 2.1 (unchecked) | — | — | — | — |
| 02298 | v47_d12_60_0 | C7 | UNSAT | unknown | — | v67 9.89 | v67 9.67 | v67 9.98 |
| 02401 | sat_400_2_1 | C7 | SAT | unknown | hall_csp_pm ×3 seeds | hall_csp 5.74 | — | — |
| 02403 | sat_400_4_0 | C7 | SAT | unknown | hall_csp_pm ×3 seeds | — | — | — |
| 02498 | wphp_3_8 | C6 | UNSAT | unknown | — | — | — | — |
| 02502 | wphp_4_5 | C6 | UNSAT | unknown | — | — | — | — |
| 02524 | sched_4_200 | C7 | UNSAT | unknown | — | — | — | — |
| 02526 | sched_4_400 | C7 | UNSAT | unknown | — | — | — | — |
| 02532 | wphp_subset_4_4 | C7 | UNSAT | unknown | — | — | — | — |
| 02534 | wphp_subset_5_4 | C7 | UNSAT | unknown | — | — | — | — |
| 02535 | wphp_subset_sat_5_4 | C7 | SAT | SAT 0.5 | matching | — | — | — |
| 02542 | sched_subset_4_400 | C7 | UNSAT | unknown | — | — | — | — |
| 02582 | wphp_sinz_5_64 | C6 | UNSAT | unknown | — | family_shape 6.76 | family_shape 5.86 | family_shape 9.19 |
| 02583 | wphp_sinz_sat_5_64 | C7 | SAT | unknown | matching | cdcl_first 2.64 | cdcl_first 2.67 | matching_model 2.58 |
| 02774 | a240_k3_n0_1_0 | C6 | UNSAT | UNSAT 2.6 (unchecked) | — | v67 6.36 | v67 6.30 | v67 6.36 |
| 02776 | a240_k3_n1_0_0 | C7 | UNSAT | UNSAT 5.8 (unchecked) | — | v67 6.11 | v67 6.04 | v67 6.21 |
| 02798 | wphp_bubble_3_64 | C6 | UNSAT | unknown | — | construct 8.58 | construct 8.99 | construct 9.92 |
| 02806 | wphp_bubble_4_64 | C6 | UNSAT | unknown | — | — | — | — |
| 02807 | wphp_bubble_sat_4_64 | C7 | SAT | unknown | matching | — | — | **matching_model 2.79** |
| 02830 | wphp_commander_3_64 | C6 | UNSAT | unknown | — | construct 6.92 | construct 7.68 | construct 8.13 |
| 02838 | wphp_commander_4_64 | C6 | UNSAT | unknown | — | — | — | — |
| 02870 | wphp_order_4_64 | C6 | UNSAT | unknown | — | family_shape 7.98 | family_shape 8.28 | — (AF12's structure cost) |
| 02871 | wphp_order_sat_4_64 | C7 | SAT | unknown | matching | cdcl_first 3.05 | pair_first_pair 8.54 | matching_model 3.05 |
| 02894 | wphp_adder_3_64 | C6 | UNSAT | unknown | — | — | — | — |
| 02895 | wphp_adder_sat_3_64 | C7 | SAT | unknown | matching | pair_first_pair 7.98 | pair_first_pair 7.80 | matching_model 2.86 |
| 02902 | wphp_adder_4_64 | C6 | UNSAT | unknown | — | — | — | — |
| 02903 | wphp_adder_sat_4_64 | C7 | SAT | unknown | matching | — | — | **matching_model 3.45** |
| 02910 | sched_adder_4_400 | C7 | UNSAT | unknown | hall | v67 8.94 | v67 8.97 | v67 8.93 |
| 03080 | exact4_sat_164 | C7 | SAT | unknown | — | — | — | — |
| 03116 | exact4_sat_renamed_84 | C7 | SAT | SAT 0.2 | — | — | — | — |
| 03118 | exact4_sat_renamed_164 | C7 | SAT | unknown | — | — | — | — |
| 03171 | random_sat_120 | C7 | SAT | SAT 12.2 | — | — | — | — |
| 03172 | random_sat_198 | C7 | SAT | unknown | — | — | — | — |
| 03189 | random_sat_renamed_120 | C7 | SAT | SAT 2.4 | — | — | — | — |
| 03190 | random_sat_renamed_198 | C7 | SAT | unknown | — | — | — | — |
| 03201 | complete_q5_11 | C7 | UNSAT | UNSAT 0.8 (unchecked) | — | — | — | — |
| 03231 | complete_q5_renamed_11 | C7 | UNSAT | UNSAT 0.8 (unchecked) | — | — | — | — |
| 03446 | lin5_planted_renamed_80_1.0 | C7 | SAT | SAT 0.2 | — | cdcl 9.32 | cdcl 9.39 | cdcl 9.30 |

## Reading

* **The complement's size depends on the host.** 13 of the 15 one-clock decisions are by the frozen v7k23 itself:
  * 02298, 02401, 02582, 02583, 02774, 02776, 02798, 02830, 02870, 02871, 02895, 02910 and 03446;
  * 02401 is the seed-sensitive one (see below);
  * 10 of these sit at 6–10 s.

  X251's frozen W6 run timed them out. The noon review's 41 are therefore "41 at that run's load", and a whole-W6 claim should state the load or use a repeated-run rule. Applying AD9's ×1.17–1.47 inflation to these times explains the frozen timeouts.
* **Real new-route gains in the portfolio: 2.** v7k25's matching model decides 02807 and 02903, which no frozen arm decides here. Its matching route also decides 02583, 02871 and 02895 faster, but v7k23 decides those too at this load.
* **Seed and edge effects.**
  * 02401: only v7k23's Hall CSP decides it, at 5.74 s; the other two arms time out. This is AF3's seed sensitivity.
  * 02870: lost by v7k25 to the cost of its pre-route structure stage (AF12).
* **Isolated route, no portfolio decision.**
  * 02403 (hall_csp_pm, all 3 seeds): AF3 found it decided at root propagation.
  * 02535 (matching): its lines are short, so v7k25's gate never fires.

  Both are routing gaps, not method gaps.
* **Offline-only (9).** z3 decides four random UNSAT, two complete_q5 UNSAT (both unchecked), and three SAT with checked models (03116, 03171, 03189), all in 0.2–12 s. No portfolio arm or isolated route touches them. These are the clearest targets for a stronger generic engine; the unchecked UNSAT verdicts would need DRAT-style proofs to count.
* **Hard remainder (15).** Neither z3 in 120 s nor any route decides:
  * capacity-hard wphp at width 4 / 64 (02498, 02502, 02806, 02838, 02894, 02902) and wphp_subset_4_4 / 5_4;
  * scheduling (02524, 02526, 02542);
  * large exact4 / random SAT (03080, 03118, 03172, 03190).

  Separately, 02298 is decided only by v67, at the clock's edge (9.7–10.0 s), so it would likely flip under load.

## Files

* Harness: `experiments/claude_ag1_complement_ledger.py`
* Results: `experiments/results/ag1-complement-ledger/ledger.jsonl`, `summary.json`

## Corrections (D17-12 / R19-24, 2026-12-19)

The findings above are unchanged. These statements are re-worded to state their denominator ([D17-12](2026-12-19-D17-12-coverage-statements.md)).

- **Quoted** title: "15 / 41 decided by some arm". **Corrected:** "15 / 41 decided by at least one of three separately run frozen arms; the best single frozen policy decides 13 / 41 (v7k23 or v7k25). No single policy reproduces 15 (D17-03)."
- **Quoted** title: "every artifact replayed ok". **Corrected:** "every artifact returned in this run (load 5–7) replayed ok". At load 22–29 the v7k23-only decisions 02401 and 02870 were not reproduced (D17-01).
- **Quoted** line 32: "Wrong answers: none". **Corrected:** "Wrong answers: none among replayed artifacts. The 7 z3-only UNSAT labels in the offline column are unverified."
