# X3: which original SAT sources benefit from structure?

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task X3.

## Setup

**Sources.** All 356 are satisfiable with checked truth. Their bytes are in the prepared directory, and the sha256 values are in its `sources.json`.

* **w24:** W24's SAT panel, 226 sources.
* **w5_open:** the 58 unique SAT presentations that V67 left unresolved, taken from W5's classification and re-derived from V67.items() by normalized hash (58 / 58 found).
* **w5_near:** W5's growing-family SAT near-misses, 72 sources. These are weak PHP(kn, n) under Sinz / totalizer / bubble, k = 2, 3, n = 8–64, each original, signed-renamed and clause-shuffled (seed 5005, as in W5).

**Arms.** Each arm is **one cold process per source**: RLIMIT_CPU = 10 s, covering import, search and the model check on the original bytes. The budgets are therefore identical.

* **lift:** W5's structural model lift.
* **match:** X6's matching model (pigeon family, hole components, capacity probe, max flow, per-hole auxiliary solve).
* **cdcl:** V89 CDCL alone.
* **dispatch:** W34's frozen route. Its manifest hashes were checked before the run.

**Commands:**

* `python3 -m experiments.claude_x3_sat_structure prepare W24DIR WORKDIR`
* `… run WORKDIR 3`

## Result (1,424 cold processes; 0 wrong, 0 errors, **0 invalid proposed models**)

| group | n | lift | match | cdcl | dispatch | **structural-only** | union | dispatch loses to cdcl | cdcl loses to dispatch |
|---|---|---|---|---|---|---|---|---|---|
| w24 | 226 | 36 | 82 | **204** | 183 | **10** | 214 | 21 | 0 |
| w5_open | 58 | 36 | 40 | 38 | 6 | **6** | 44 | 32 | 0 |
| w5_near | 72 | 47 | **72** | 67 | 48 | **5** | **72** | 19 | 0 |
| **all** | 356 | 119 | 194 | **309** | 237 | **21** | **330** | **72** | **0** |

"Structural-only" means certified by lift or match, and by neither cdcl nor dispatch.

* **Structural-only witnesses: 21, all certified by the matching model (X6).** Lift alone adds none.
  * w24 (10): **signed renamings** of encoded weak-PHP SAT siblings at n = 24–48. Four encodings appear: Sinz, totalizer, bubble and commander, with k = 2–4. Example: `sinz_3_48_1_renamed`.
  * w5_open (6): the adder SAT siblings `wphp_adder_sat_{2,3}_{32,64}`, `_4_16` and `_4_32`.
  * w5_near (5): renamed Sinz / totalizer / bubble at n = 32–64.
  * In every case CDCL and the dispatch time out at 10 s, while the matching model finishes within the clock (at most 9.05 s, including the check).
* **Failed lifts.**
  * **lift** declined 202 and timed out 35. It never proposed an invalid model, so there is no falsified clause to record.
  * **match** declined 156, mostly sources with no pigeon family (random, planted and scheduling instances), and timed out 6. It proposed no invalid model.
  * The safety of both comes from the final check.
* **Source-level losses of the frozen dispatch.**
  * The dispatch loses **72** SAT sources that CDCL alone certifies, and wins none against CDCL.
  * 71 of the 72 time out in search: the structural steps in front of CDCL spend the clock (W5's "ordering loss", now measured on the original panels).
  * By family: 30 W5-unresolved weak PHP, 23 near-miss Sinz / totalizer / bubble, 15 W24 encoded PHP, and a few random 3-SAT and scheduling instances.
* **Still open: 26.**
  * w24 (12): renamed random 3-SAT at n = 300, planted 3-SAT at n = 600 (six), and adder / order at n ≈ 200 (five).
  * w5_open (14): random instances at n = 200–400, and `wphp_adder_sat_4_64`.

## Answer

* **Structure pays on the SAT side exactly where CDCL meets a counting structure under a renaming or a large adder:**
  * renamed encoded PHP siblings at n ≥ 24 (15 sources);
  * adder SAT siblings (6 sources).
  * Each of these 21 witnesses comes from the matching model.
* **Elsewhere, structure costs.**
  * The frozen dispatch is strictly worse than CDCL alone on these SAT sources: 237 against 309, with 72 losses and 0 gains.
  * A SAT-oriented policy under one clock would run CDCL first, with a slice, and the matching model second. That is consistent with X22's proposal.
  * Union of all four arms: **330 / 356**.

## Files

* Code: `experiments/claude_x3_sat_structure.py`
* Results: `experiments/results/x3-sat-structure/run.jsonl` (per source and arm: result, CPU, stage, any falsified clause) and `run.json` (summary)
