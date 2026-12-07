# F18: three to five repaired groups

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F16.

* **Base revision:** `31c78867`.
* **Command (617 s wall):** `python3 -m experiments.claude_f18_many_groups`.
* **Code:** [`experiments/claude_f18_many_groups.py`](../../experiments/claude_f18_many_groups.py).
* **Output:** [`experiments/results/claude-f18-many-groups/run.jsonl`](../../experiments/results/claude-f18-many-groups/run.jsonl).

## Setup

* **Bases.** Disjoint unions of g = 3, 4 or 5 groups. Group 0 is an R4
  coupled group, whose orientation is forced. The rest are A3 single-edge
  groups.
* **Cross tables.** Each table has the form `[x_i, y_j, y_j]` with i < j and
  x, y ∈ {a0, a1, N, P}. Each base gets 60 random sets of g − 1 to 2g cross
  tables (seed 20261210).
* **Route.** F16's group step, inside one ten-second trial:
  * if a joint state exists, force it and let the router decide;
  * otherwise run the clash-certified split, where the router's terminal
    decides each strong kernel and at most 64 joint covers are allowed.
* **Truth.** Z3.

## Results (180 inputs, 0 wrong)

| g | SAT decided | UNSAT decided (split) | declined | max split kernels | max CPU when decided | cap hits / budget stops |
|---:|---|---|---:|---:|---:|---|
| 3 | 46 / 47 | **13 / 13** | 1 SAT | 8 | 0.44 s | 0 / 0 |
| 4 | 45 / 45 | **15 / 15** | 0 | 32 | 2.95 s | 0 / 0 |
| 5 | 40 / 41 | **19 / 19** | 1 SAT | 48 | 5.78 s | 0 / 0 |

**Every SAT decision** comes from a joint state. **Every UNSAT decision**
comes from the split.

### Where it binds

* **Cost.** The split's kernel count is the product of the per-group
  minimal-cover counts: 2 per free group and 3 for the coupled group in
  this construction. CPU grows with it: 0.44 → 2.95 → 5.78 s.
* **Limits.** At g = 6 the expected 96 joint choices exceed the 64-choice
  cap. Extrapolating CPU per kernel, g = 6 would also exceed the 10 s budget.
  **g = 5 is the last size handled** in this family. This is consistent with
  F9: the split is exponential in the number of groups.

### Two SAT declines (one at g = 3, one at g = 5)

* **Correction (F20):** the guess below is wrong. Discovery aborted with no
  certificate before all groups were captured, so neither the joint-state
  search nor the split ran. See [F20](2026-12-07-F20-split-lift.md).
* **Original guess — cause.** No joint state passed the state search. The split then found a
  strong kernel that is **not** UNSAT, so it correctly made no claim.
* **Why the state search missed it.** Its `kept_ok` test is coarser than the
  strong kernel. It asks each table for a kept eligible type of the right
  orientation, using only intra tables to filter states.
* **Fix and conjecture.** When the split finds a satisfiable strong kernel,
  force that cover and let the router lift a model. Prediction: this decides
  both declines with checked models and loses nothing.

**Correction (F25).** The g = 6 extrapolation above assumed 3 minimal
covers for the coupled group. At g = 6, 12 of 13 UNSAT inputs have 2 covers
in every group, so 64 joint covers, decided in at most 6.24 s. One input
has 128 and takes 12.6 s. The bound is the product of the per-group cover
counts, not g. See [F25](2026-12-07-F25-six-groups.md).
