# F37: discovery and replay are 95 % of the split's cost, and kernels do not factor

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F25.

* **Base revision:** `86ef9bed`, with the timer fix in `68c00bb2`.
* **Command (563 s wall):** `python3 -m experiments.claude_f37_kernel_cost`
* **Code:** [`experiments/claude_f37_kernel_cost.py`](../../experiments/claude_f37_kernel_cost.py).
* **Output:** [`experiments/results/claude-f37-kernel-cost/run.json`](../../experiments/results/claude-f37-kernel-cost/run.json).

## Phase breakdown

The panel is F29's 12 g = 6 split refutations: 768 kernels, 79.7 s CPU in
the group step.

| phase | CPU | share | calls per input |
|---|---:|---:|---:|
| `discover`, whole CNF under the forced cover, plus the recursive pass on the strong kernel | 37.2 s | **46.6 %** | 129 |
| `replay`, whole CNF | 38.9 s | **48.8 %** | 64 |
| `selector_route`, on a strong kernel of about 105 clauses | 0.71 s | 0.9 % | 64 |
| rest (capture, covers, clash checks) | about 3 s | about 4 % | — |

* **The cost per kernel is 0.104 s.**
* **Almost all of it is spent rebuilding the layer for the whole CNF**,
  about 1,800–2,400 variables, for each joint cover.
* **Solving the small strong kernel is negligible.**

**Instrumentation note.** The repair patch calls the router through
`claude_cycle_repair.ORIGINAL`. My first run wrapped `R.discover` and
therefore timed 0 s; the timers now wrap the `ORIGINAL` entries.

## Kernels do not factor by group

Per-group caching would be sound only if a group's part of the strong
kernel depended on that group's own cover alone. I rebuilt all 64 strong
kernels per input, using F17's `strong_kernel` under the tie-break.

* **Factorization fails on 12 / 12 inputs.** With its own cover fixed, a
  group's part takes up to **5** distinct forms across the other groups'
  covers.
* **Kernel sizes are 105–107 clauses.** One cover per input yields a
  1-clause kernel, the empty clause.

## Consequence

The 1.55× speedup that g = 7 needs (F46) cannot come from assembling
per-group kernels. It has to come from making discovery and replay cheaper
per joint cover. Their inputs are identical across covers except for the
forced template choices, so caching the cover-independent parts of
discovery (normalization, classes, demand index) is the remaining
candidate. That is F47, which must keep every kernel hash identical.
