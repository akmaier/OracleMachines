# F56: where the split's time goes after F52's per-group memo

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F52.

* **Base revision:** `f7c38193`.
* **Replay command (~1 CPU min):** `python3 -m experiments.claude_f56_cost_after_memo`
* **Code:** [`experiments/claude_f56_cost_after_memo.py`](../../experiments/claude_f56_cost_after_memo.py).
* **Output:** [`run.json`](../../experiments/results/claude-f56-cost-after-memo/run.json),
  [`profile.txt`](../../experiments/results/claude-f56-cost-after-memo/profile.txt).

## Setup

* **Method.** F51's timers, wrapped at `claude_cycle_repair.ORIGINAL` for
  `discover` and `replay`, plus timers on `selector_route` and the router's
  `physical_normalize`.
* **Configuration.** F52's memo is active: F47 + F48 scan reuse plus
  per-group memoization. The rule is F42's, with split cap 128.
* **Inputs.** F46's 11 g = 7 refutations, 128 kernels each.
* **Profile.** A cProfile of g7_0 gives the self-time ranking.

## Phase breakdown (1,408 kernels, 29.5 CPU s; 2.45–2.89 s per input)

| phase | s / kernel | share |
|---|---:|---:|
| replay (whole) | 0.0158 | 75.5 % |
| of which kernel `physical_normalize` (strong + weak) | 0.0050 | 23.8 % |
| discover | 0.0016 | 7.5 % |
| selector_route | 0.0009 | 4.1 % |
| rest (capture, covers, step logic) | 0.0027 | 12.8 % |
| **total** | **0.0210** | |

`physical_normalize` is called 257 times per input: 128 strong and 128 weak
kernel builds, plus one source normalization. It is the only `normalize`
caller in this path.

## Self-time ranking (g7_0, profiled)

Profiler overhead inflates the absolute numbers. The ranking is what matters.

1. **The cached replay's own body, 24 %.** This is mostly cover-independent
   work redone per kernel:
   * validating the certificate's blocks and group membership;
   * building `terms`;
   * the strong/weak build loop over every table.
2. **Kernel normalization (`cnf_residual_dag.normalize`), 28 % cumulative.**
3. **F48's scan hit path, 10 %.** It copies `demands` (`list(v)` per
   selector) on every reuse, because the returned `Layer` exposes it.
4. **The forbidden-singleton and all-disabled-row checks, about 5 %.**
   These are the generator expressions at the checks inside the
   strong/weak loop. They read only the CNF and the blocks.
5. **F52's `group_step` key building and replay, 6.5 %.**

## Reading

* Per-group work is gone: discover is down to 7.5 %, and the per-group
  checks no longer show up.
* **Remaining cover-independent work** (items 1 partly, 3 and 4) is about
  35–40 % of the time:
  * the block and group validation;
  * the demands copy;
  * the singleton and all-disabled checks.
  It depends only on the CNF, the blocks and the group ids, which are
  identical across covers. Hoisting it would give roughly 1.5×.
* **The truly per-kernel work** is building the strong/weak clause lists
  from `diagonal`, normalizing them, and the selector refutation. That is
  about half the time and sets the floor at roughly 0.01 s/kernel.
* **Do we need more speed?** At the current 0.021 s/kernel, g = 8 (256
  kernels) fits the budget (F55 smoke test: 6.6–6.7 s). g = 9 (512 kernels)
  would need about 10.8 s for the group step alone, so a 1.5× hoist would
  bring it to about 7 s plus the front steps.
* **F58** is added for the hoist, bounded to identical kernel hashes and
  CPU per kernel.
