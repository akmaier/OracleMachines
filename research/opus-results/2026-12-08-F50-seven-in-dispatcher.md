# F50: seven groups inside the dispatcher

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F48.

* **Base revision:** `370055e0`.
* **Replay command (~50 CPU min):** `python3 -m experiments.claude_f50_seven_in_dispatcher`
* **Code:** [`experiments/claude_f50_seven_in_dispatcher.py`](../../experiments/claude_f50_seven_in_dispatcher.py).
* **Output:** [`run.jsonl`](../../experiments/results/claude-f50-seven-in-dispatcher/run.jsonl),
  [`run.json`](../../experiments/results/claude-f50-seven-in-dispatcher/run.json).

## Setup

* **Dispatch.** F43's dispatch (`F42.variant_route`), with three changes:
  * F47's discovery-scan reuse is active for the whole route;
  * F48's replay-scan reuse is active for the whole route;
  * `F16.SPLIT_CAP` is raised from 64 to 128.
* **Budget and checks.** The budget stays at 10 CPU s. `trial()` asserts
  every verdict against the oracle and checks every model, so the run
  completing means **0 wrong.**
* **Inputs.**
  * F46's 40 g = 7 inputs, regenerated with seed 20261215. Their truth is
    re-checked against F46's rows.
  * F43's 1,049, with hashes asserted against F43's rows.
* **Fallback.** For F43's inputs, F43's recorded status. The 40 g = 7
  inputs got fresh fallback runs.

## Results

| | inputs | decided | UNSAT decided | max decided CPU |
|---|---:|---:|---:|---:|
| seven_groups (new) | 40 | **40** | **11 / 11** (split, 128 kernels each) | 6.78 s |
| F43's 1,049 | 1,049 | 944 (same as F43) | 194 | 6.78 s overall |

* **g = 7 is decided inside the dispatcher.**
  * SAT 29 / 29 by the joint state.
  * UNSAT 11 / 11 by the split, at 6.14–6.78 s each. F48 projected 5.32 s
    for the group step alone; the rest is the steps before it.
  * F43's dispatch (cap 64, no reuse) declined all 11 UNSAT inputs (F46).
  * The previous portfolio decides none of the 40.
* **Against F43 on 1,049 identical hashes: 0 gained, 0 lost, 0 step
  changes.** There are 21 budget stops, the same as F43's (random 3-CNF
  residue).
* **Speed.** On the inputs both decide, CPU drops from 693 s to 489 s
  (1.42×). On the g = 6 panels the slowest split refutation falls from
  7.47 s to 3.26 s (F25: 143.9 → 93.5 s; F32 clean: 199.5 → 110.7 s; F32 hit: 58.6 → 34.3 s).

## Union (1,089 inputs)

| | direct-only (SAT + UNSAT) | overlap | fallback-only | unknown |
|---|---:|---:|---:|---:|
| F43 (1,049) | 327 + 157 | 423 + 37 | 0 | 74 + 31 |
| **F50 (1,089)** | **356 + 168** | 423 + 37 | 0 | 74 + 31 |

## Reading

* The reuse caches change no step and no verdict on 1,049 inputs, and the
  cap of 128 brings g = 7 inside the budget with about 3.2 s to spare (6.78 s max).
* g = 8 would need 256 kernels, about 12.5 s at F48's 0.037 s/kernel: over
  budget. F52 (per-group memoization) is the lever for that.
* **Follow-ups.**
  * F53 certifies the 11 g = 7 split refutations.
  * F54 freezes this dispatch as the ninth union.
