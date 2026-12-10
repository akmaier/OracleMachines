# X26: held-out encodings for the SAT matching witnesses

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task X26 (a test on untouched inputs, after X3).

## Setup

* **Background.** In X3, all 21 structural-only SAT witnesses came from the matching model, on renamed encoded weak-PHP siblings (Sinz, totalizer, bubble, commander, adder).
* **New inputs.** Tight SAT siblings PHP(kn, n), with exactly the available capacity, under encodings X3 never saw. Each is in its original form and one signed renaming (V88, fresh seed `x26`), giving 78 sources.
  * **At-most-one (k = 1)**, n = 16, 32, 64: binary, product, bimander (W66); bimander3, bimander4, product2, binary_xor (W68).
  * **At-most-k (k = 2, 3):**
    * W72's sorting and selection networks, n = 8, 16, 32;
    * W111's modulo totalizer (p = 2), n = 16, 32, 64.
  * The task named bimander / product / binary / ladder at k = 2, 3. In this repository those exist only as at-most-one encodings, so k = 2, 3 is covered by networks and the modulo totalizer instead.
* **Arms:** X3's four cold arms (lift, match, cdcl, dispatch), each **one process** under RLIMIT_CPU = 10 s, with the model check on the original bytes. W34's manifest hashes were checked before the run.
* **Commands:**
  * `python3 -m experiments.claude_x26_heldout_sat_encodings prepare WORKDIR`
  * `… run WORKDIR 3`

## Result (312 processes; 0 invalid models, 0 wrong, 0 errors)

| presentation | n | lift | **match** | cdcl | dispatch | **structural-only** | dispatch loses to cdcl | union |
|---|---|---|---|---|---|---|---|---|
| original | 39 | **39** | **39** | 39 | 32 | 0 | 7 | 39 |
| renamed | 39 | **0** | **39** | 32 | 30 | **7** | 2 | 39 |
| **all** | 78 | 39 | **78** | 71 | 62 | 7 | 9 | **78** |

**Per family:**

* **At-most-one (42 sources).** Every arm certifies everything, except:
  * binary_xor: the dispatch misses 1 original and 1 renaming;
  * CDCL misses 1 binary_xor renaming, which is a structural-only witness.
  * Lift certifies every original and no renaming.
* **Networks (24 sources).**
  * Match: 24 / 24.
  * CDCL: originals 12 / 12, renamings 10 / 12.
  * Dispatch: 17 / 24.
  * 2 structural-only witnesses, one sorting and one selection renaming.
* **Modulo totalizer (12 sources).**
  * Match: 12 / 12.
  * CDCL: originals 6 / 6, renamings **2 / 6**.
  * Dispatch: originals 4 / 6, renamings 1 / 6.
  * **4 structural-only witnesses**, all renamings.

## Findings

* **The matching model's coverage carries over to untouched encodings: 78 / 78**, including every renaming, and at k = 2, 3 for networks and the modulo totalizer.
* **The structural-only witnesses again come only from renamings.**
  * There are 7: 4 modulo totalizer, 1 binary_xor, 1 sorting network, 1 selection network.
  * On originals, CDCL certifies all 39, so structure adds nothing there.
  * As in X3, the signed renaming is what defeats CDCL on these families.
* **W5's lift fails on every renaming (0 / 39).** It needs positively signed pigeon clauses. The matching model takes the occupying literals as they appear, so it is sign-agnostic.
* **The frozen dispatch never beats CDCL here either.** It loses 9 sources and wins 0, mostly networks and modulo totalizer at the larger n, where its structural steps spend the clock (as in X3).

## Files

* Code: `experiments/claude_x26_heldout_sat_encodings.py` (reuses X3's worker)
* Result: `experiments/results/x26-heldout-sat-encodings/run.json` (per source and arm)
