# X21: census of the 81 sources still open under one clock

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task X21.

## Inputs and command

* **The 81 sources:** W6 sources that W6's ledger left open and that X1's w6order policy (one 10 s clock) also did not certify. 28 are SAT and 53 UNSAT. Bytes come from W6's prepared directory, and every row records its sha256.
* **Recorded per source:**
  * truth, size and family alias;
  * recognizer evidence: W84's pigeon family size, exactly-one groups (V96), and V74's dry-pass hole components with CPU;
  * explicit constructions, where the alias names a generator family **and the generator reproduces the source's bytes exactly**:
    * W42 Sinz, W93 totalizer and W112 adder (UNSAT);
    * X6's matching model for the adder SAT siblings;
    * W78's generic proof for bubble / commander / order / subset, capped at 200,000 predicted lines.
* **Checking.** Each certificate or model is checked by the standalone verifier on the source's bytes, in-process, with the CPU recorded. Anything left gets V89 CDCL for 60 s.
* **Command:** `python3 -m experiments.claude_x21_open_census W6DIR [PREVIOUS_LOG]`
* **Version note.** The first run used a 2,000,000-line W78 cap. It was stopped after 41 sources, because a single W78 verification would take hours. It was resumed under the 200,000 cap, and no row that was already done was affected.

## Result

| outcome | SAT | UNSAT | total | sources |
|---|---|---|---|---|
| **explicit construction, checked, within 10 s** (construction + check) | 7 | 26 | **33** | Sinz k = 2–5, n = 32–64 (7); totalizer k = 2–5 (7); adder UNSAT k = 2–4 (5); **adder SAT k = 2–4 by matching (7)**; bubble 2_64, commander 2_64, order 2_32 / 2_64 / 3_16; subset_4_4 |
| explicit construction, checked, over 10 s | 0 | 3 | 3 | bubble_3_32 (133 s to verify), order_3_32 (152 s), subset_5_4 (70 s) |
| CDCL decides in 60 s (not in 10 s) | 5 | 3 | 8 | random_200 (2), sat_400_0.25 (2), ordering_drop_pred_60, exact4_sat_renamed_84, complete_q5_11 and its renaming |
| **still open** | 16 | 21 | **37** | see below |

Every one of the 36 explicit results was generated with bytes identical to the source and accepted by the standalone verifier. None was rejected.

## The residual (37), by family, with the reason no construction applies

* **Encoded weak PHP at k ≥ 3, where W78's generic proof is too large (10 UNSAT).** bubble 3_64, 4_32, 4_64; commander 3_64, 4_32, 4_64; order 3_64, 4_16, 4_32, 4_64.
  * W78 predicts 0.6 M – 175 M lines (O(m^k / k!)).
  * These encodings are prefix chains, but no linear construction like W70 (commander) has been written for bubble / order at k ≥ 3 with this generator. W63 / W70 used a different commander generator, and the bytes would differ.
  * This is the largest group that a new construction could close.
* **Plain weak PHP with the binomial encoding (v61: wphp_2_12, 3_8, 4_5; 3 UNSAT)** and **scheduling (sched_4_200, 4_400, sched_subset_4_400; 3 UNSAT).** No construction exists for these encodings. V74 finds the holes (5–34 components), but the capacity search does not finish in the clock.
* **The ordering principle at n = 60 (2 UNSAT, original and renamed; 208,920 clauses).** V95's ordering proof exists, but it does not fit the clock at this size (W6 / X1 timeouts), and CDCL at 60 s fails.
* **Random 3-SAT / 5-SAT UNSAT (3):** random_250 (2) and rand5_50. Unstructured.
* **Unstructured SAT (16):**
  * `sat_200_2` (2) and `sat_400_*` (10, at ratios 0.5–4), from V54;
  * `exact4_sat` 164 and its renaming;
  * `random_sat` 120 / 198 and their renamings (4).
  * These have many exactly-one groups (84–198) but no counting structure. CDCL at 60 s fails, which points to X28's local search.

**On the recognizer evidence.** W84's "pigeon family" heuristic (longest clauses on disjoint variables) also fires on random instances: 50–400 "pigeons" on random_* and sat_*. So the label in `run.json` ("structure recognized, no construction applies") overstates structure for those rows. The family grouping above is the reliable classification.

## Consequences

* **36 of the 81 one-clock-open sources are certified by the explicit constructions built today** (W112, W93, W42, X6 matching, W78 at small k), 33 of them within 10 s. A one-clock policy with a "recognize generator family → explicit construction" step would raise X1's w6order from 3,415 toward about **3,448**, if recognition worked from the clauses. Here the alias was used, so this is an upper bound. W116 / X14 test recognition.
* The residual splits into:
  * a constructive gap: encoded PHP at k ≥ 3 for bubble / order / commander, 10 sources;
  * a search gap: v61 binomial, scheduling, ordering at n = 60, 8 sources;
  * an unstructured remainder: 19 sources, random and SAT.

## Files

* Code: `experiments/claude_x21_open_census.py`
* Result: `experiments/results/x21-open-census/run.json` (one row per source: evidence, construction, verify CPU, CDCL, label, sha256)
