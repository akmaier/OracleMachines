# X223: planted 3-CNF stays easy for local search at every density (probSAT ≤ 0.22 s at clause ratios 4.5–8, n ≤ 600); v7k14 certifies 33 / 36, losing the three n = 600, ratio 8 sources although probSAT alone needs ≤ 0.04 s; raw CDCL fails from n = 400 except at ratio 8

Written by Opus (Claude Opus 5.5) on 2026-12-15 for todo.md task X223.

## Setup (`experiments/claude_x223_planted_dense.py`, base `4475ad3b`)

**Instances.** X120's planting rule (a hidden assignment; random 3-clauses kept iff it satisfies them) at clause ratios 4.5, 5, 6, 8 (X120's default is 4.2) and n = 200, 400, 600, 3 seeds each: 36 sources, all SAT by construction.

**Arms:**

* v7k14: one cold process, 10 s CPU, X207's v8 replay (0 failures);
* X219's solo adaptive probSAT and raw V89 CDCL, 60 s cap each, every model checked (0 bad models).

**Results files:** `run.jsonl` (`85a16b97…`), `run.json` (`bd6dc848…`).

## Result

| n / ratio | v7k14 (route, CPU) | probSAT alone | raw CDCL |
|---|---|---|---|
| 200 / 4.5, 5, 6 | 9 / 9 by v67, 3.1–5.2 s | ≤ 0.12 s | 0.06–0.69 s |
| 200 / 8 | 3 / 3 by probsat, 5.25–5.27 s | 0.01 s | 0.09–0.29 s |
| 400 / 4.5–8 | 12 / 12 by probsat, 5.28–5.49 s | ≤ 0.22 s | none in 60 s (ratio 8: 6.0–15.6 s) |
| 600 / 4.5–6 | 9 / 9 by probsat, 5.35–5.50 s | ≤ 0.07 s | none in 60 s |
| **600 / 8** | **0 / 3 (timeout)** | 0.02–0.04 s | none in 60 s |

**Why the policy is slow and loses n = 600 / ratio 8:**

* X125's random-CNF gate only accepts ratios within ±25 % of the threshold (3.2–5.3 for width 3). It declines every source at ratio 6 and 8 (checked on 200 / 8, 400 / 8, 600 / 6, 600 / 8).
* The sources that reach probSAT do so late (5.3–5.5 s), after the w8 and v67 slices.
* At n = 600, ratio 8, nothing before the clock finds the model. X220's probSAT-first step would not help here either, since it only fires when the random gate fires.

## Reading

* **Planted 3-CNF is a SAT witness that is easy for local search at every density tested.** The policy's cost is entirely route order.
* **The gap:** X125's ratio window excludes over-constrained planted formulas, so they wait for v67 / CDCL. A density-independent "random-like" test (clause width and variable occurrence statistics, no ratio window) for the probSAT-first slot would close it. It needs its own W6 run, because high-density non-random families exist on W6.

## Files

* Code: `experiments/claude_x223_planted_dense.py`
* Results: `experiments/results/x223-planted-dense/run.jsonl`, `run.json`
