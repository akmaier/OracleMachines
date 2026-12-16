# AH2 (one of three recovered): Of AG1's three offline-only SAT sources, only exact4_sat_renamed_84 (W6 03116) is found within 10 s by a checked route: V89 CDCL on the clauses as parsed, 6.79 s, plus 2 of 5 shuffled-order seeds at 4.8 / 7.3 s. probSAT, plain or adaptive, finds none of the three in 15 runs each. random_sat_120 and its renamed twin, which z3 solved in 12.2 / 2.4 s, are not recovered by any route. No portfolio change is proposed without a paired run

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AH2.

## Method (`experiments/claude_ah2_sat_recovery.py`)

**Sources.** W6 03116 exact4_sat_renamed_84, 03171 random_sat_120 and 03189 random_sat_renamed_120. Each sha256 was checked against AG1's ledger, which records z3 models of 0.2 / 12.2 / 2.4 s wall.

**Routes.** Each runs alone in its own process under one 10 s CPU clock, set before reading:

| route | what it runs | seeds |
|---|---|---|
| `probsat` | X160's probSAT, unit weights, 9.5 s slice | 5 |
| `probsat_adapt` | X160's adaptive clause weights | 5 |
| `cdcl` | V89 CDCL on the clauses as parsed | 1 (deterministic) |
| `cdcl_shuffle` | V89 on a seeded clause and literal shuffle | 5 |

Every model is checked by verify_model on the original bytes.

**Host.** Load 3.8–6.7.

**Results files:** `run.jsonl` `98e9a7fb…`, `run.json` `61f14211…`.

| source | probsat | probsat_adapt | cdcl (as parsed) | cdcl_shuffle |
|---|---|---|---|---|
| 03116 exact4_sat_renamed_84 | 0 / 5 | 0 / 5 | **1 / 1, 6.79 s** | **2 / 5**, 4.80 / 7.34 s |
| 03171 random_sat_120 | 0 / 5 | 0 / 5 | 0 / 1 (timeout) | 0 / 5 (timeout) |
| 03189 random_sat_renamed_120 | 0 / 5 | 0 / 5 | 0 / 1 (timeout) | 0 / 5 (timeout) |

All 3 found models were accepted by verify_model. No route claimed UNSAT.

## Reading

* **03116 is a routing and order effect.** V89 on the clauses as parsed finds the model in 6.8 s, but the frozen portfolio timed out on it in AG1. Its CDCL runs after other slices, on a physically normalised order (AG3). Shuffled orders succeed on 2 of 5 seeds, so the order matters; as-parsed happens to be a good one here.
* **random_sat_120 / _renamed_120 resist our Python search.** These are 360 variables and 4,904 clauses, with exactly-one blocks over groups of 9 plus random noise. probSAT stalls (`none` after 9.5 s), and CDCL times out under every order. z3 needs 2.4–12.2 s, so these sit beyond our engines' 10 s reach and remain offline-only SAT with checked z3 models.
* **Next step.** An as-parsed CDCL slice in the portfolio (AG3's change, AH5) would plausibly pick up 03116. That claim belongs to AH5's paired panel and is not made here.

## Files

* Code: `experiments/claude_ah2_sat_recovery.py`
* Results: `experiments/results/ah2-sat-recovery/run.jsonl`, `run.json`
