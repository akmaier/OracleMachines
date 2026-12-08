# F62: nine groups (measurement only)

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F58.

* **Base revision:** `8c5b920f`.
* **Replay command (~15 min wall):** `python3 -m experiments.claude_f62_nine_groups`
* **Code:** [`experiments/claude_f62_nine_groups.py`](../../experiments/claude_f62_nine_groups.py).
* **Output:** [`run.json`](../../experiments/results/claude-f62-nine-groups/run.json).
* **Load:** about 4–6 from other users; this was the only job of mine.

## Setup

* **Inputs.** 40 g = 9 inputs from F18's base and F30's cross-table
  generator, seed 20261217.
* **Correctness.** `trial()` checks every verdict against the oracle.
* **Group-step arm.** F42's group step under `F58.hoisted()` (F47 + F48 +
  F52 + F58), split cap 512, 60 s limit.
* **Production arm.** F59's route with the cap raised from 256 to 512, at
  the 10 s budget.

## Results

* **Covers.** All 40 inputs have 2 minimal covers per group (360 groups),
  so the split needs 512 joint covers.
* **SAT 30 / 30**, decided by the joint state in both arms. The production
  maximum is 2.04 s.
* **UNSAT, group-step arm: 10 / 10 refuted**, at 512 kernels each, in
  **7.35–9.48 s** (median 7.90). That is 0.0158 s per kernel, against
  0.0142 at g = 8.
* **UNSAT, production arm: 9 / 10 decided**, in **8.14–9.52 s** (median
  9.25). **g9_39 stops on the budget** (10.03 s); its group step alone takes
  9.48 s.
* **No wrong verdicts.**

| | g = 7 (F59) | g = 8 (F59) | **g = 9 (F62)** |
|---|---:|---:|---:|
| kernels | 128 | 256 | 512 |
| s / kernel (group step) | 0.0128 | 0.0142 | 0.0158 |
| max UNSAT CPU in the dispatcher | 2.85 s | 6.11 s | 9.52 s (decided), 1 budget stop |

## Reading

* F58's projection (group step 7.3–8 s, about 9 s in total) holds. g = 9 sits
  at the edge of the 10 s budget, with no margin for load (F61: +25 % at
  high load). It should not be frozen into the union with the current cost.
* **Why per-kernel cost rises with g.** Each kernel's strong and weak lanes
  contain clauses from all g groups, so building, normalizing and
  refuting a kernel grows roughly linearly in g. Total cost therefore
  grows as g · 2^g, not 2^g.
* **Next lever.**
  * F63 checks whether many joint covers give the same strong kernel. If
    so, a kernel-hash memo on the selector verdict saves normalization and
    refutation.
  * Beyond that, the per-kernel floor would need incremental kernel
    construction: changing one group's cover changes only that group's
    clauses.
