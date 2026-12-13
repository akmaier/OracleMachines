# Y4: v7's W6 complement: 11 lost to budget splitting, 31 unrecognized, 4 search timeouts

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task Y4 (December 12 review; X16).

## Inputs and arms (`experiments/claude_y4_complement.py`)

* **Inputs.** The 46 W6 sources v7 (X105) did not certify, 25 SAT and 21 UNSAT, starting with the review's `random_200_1` and `random_200_2`.
* **Standalone arms.** Each is its own cold process with **RLIMIT_CPU = 10 s for the whole arm** (parse, search, certificate, check):

| arm | what it does |
|---|---|
| cdcl | V89 on the whole CNF (model, or a RUP refutation as oracle-cert-1 `rup`) |
| tree | W116 with X98's recovery |
| binary | X90 |
| shape | X73's tree-counter shape classes |
| pair | X53 pair-first ('pair', then 'any') |
| hole | X88 |
| ref | V89 without the 10 s clock, in a child process capped at 120 s wall |

* **Checking.** Every model and certificate is checked by the standalone verifiers on the source bytes.
* **X53 raises on inputs without a pigeon family** (`random.sample` on a too-small population). v7 calls it only behind its sat-shape gate, so the pair arm's `error` is counted as a precondition decline.
* **Run.** 3 jobs, load about 5, about 45 min.
* **Results files:**
  * `run.jsonl` sha256 `8a2376f7…7246`;
  * `run.json` sha256 `016ac08f…656b`. This summary was recomputed from `run.jsonl` after a key-type error in the first summary write; no rows were rerun.

## Result: 0 wrong; the union of the standalone arms certifies 11 / 46 within 10 s each

| class (checked in this order) | SAT | UNSAT | sources |
|---|---|---|---|
| **a standalone arm certifies within its own 10 s**, so v7 lost it by splitting one clock across steps | 9 | 2 | listed below |
| **recognition**: every structural arm (tree, binary, shape, hole) declines | 16 | 15 | random / planted 3-SAT and 3-CNF, `ordering_*`, `sched_*`, `wphp_subset_*`, `complete_q5`, `exact4_sat_164` |
| **search timeout**: a structural arm recognises but runs out of clock in its search | 0 | 4 | `wphp_4_5`, `wphp_{bubble, commander, order}_4_64` (shape) |
| certificate cost: built but not checked in time | 0 | 0 | — |

* **Certified by a single arm within 10 s:**

| arm | sources | CPU |
|---|---|---|
| cdcl (8 SAT) | `random_200_1` | 0.8 s |
| | `sat_400_0.25_0` / `_1`, `wphp_bubble_sat_4_64` | 2.2 s |
| | `ordering_drop_pred_30` / `40` / `60` | 0.7 / 1.3 / 7.8 s |
| | `exact4_sat_renamed_84` | 6.9 s |
| pair / hole | `wphp_bubble_sat_4_64`, `wphp_adder_sat_4_64` (pair also `exact4_sat_renamed_84`) | — |
| shape | `wphp_3_8` (UNSAT) | 9.1 s |
| binary | `wphp_adder_4_64` (UNSAT) | — |

  * v7 reaches its CDCL slice only after the structural steps, through X1's `w6order` plan. So a source that plain CDCL solves in 0.8 s can time out under v7. These 11 sources are the **single-budget scheduling** part of the complement.
* **Checked witnesses and proofs from the 120 s reference:**
  * **8 SAT models:** the cdcl eight, at 0.7–7.3 s;
  * **2 UNSAT refutations:** `complete_q5_11` and `complete_q5_renamed_11`, RUP proofs of 2,539 and 2,725 lines, checked, at 19.0 and 19.1 s.
  * Every other source stays undecided by CDCL within 120 s. That includes all three random 3-CNF UNSAT (`random_200_2`, `random_250_1`, `random_250_2`), `rand5_50` and all `ordering_{40, 60}` refutations.
* **The recognition class is where X16's coverage gap is:**
  * random and planted 3-SAT (16 SAT: planted `sat_*`, `random_sat_*`, `exact4_sat_164`);
  * random UNSAT (no short resolution proofs, X16 / Z2);
  * ordering principles (short resolution proofs exist, but CDCL does not find them in 120 s here, and no recognizer exists);
  * scheduling and subset PHP.

## Consequence

* **11 / 46 of v7's W6 complement is a scheduling artefact, not a coverage limit.** A policy that gives CDCL a short early slice (as v2's raw-first slice did before v3 removed it, X85), or that runs CDCL in parallel accounting, would certify them within one clock.
  * The single-budget union of v7 plus these 11 is 3,465 / 3,500 on W6, but only as a sum of independent budgets. **This is not a single-budget result until a frozen policy achieves it.**
* **4 / 46 are recognized families beyond the clock** (`wphp_*_4_64`, `wphp_4_5`): faster shape builds (X100) and canonical search (X103 / Z1).
* **31 / 46 need either a new recognizer** (ordering principles, scheduling, subset PHP) **or a different proof system or witness search** (random UNSAT: Z2; random and planted SAT: local search).
* **Follow-up (added as X106):** a frozen v8-style policy with a 1 s raw CDCL slice before the structural steps, measured paired on W6 and the held-out panels. This tests whether the 11 can be recovered without losing structural certifications.

## Files

* Code: `experiments/claude_y4_complement.py`
* Results: `experiments/results/y4-complement/run.jsonl`, `run.json`
