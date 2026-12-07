# F51: after reuse, per-group replay checks and normalization dominate

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F48.

* **Base revision:** `44d1aeb9`.
* **Command (415 s wall):** `python3 -m experiments.claude_f51_cost_after_reuse`
* **Code:** [`experiments/claude_f51_cost_after_reuse.py`](../../experiments/claude_f51_cost_after_reuse.py).
* **Output:**
  * [`run.json`](../../experiments/results/claude-f51-cost-after-reuse/run.json)
  * [`profile.txt`](../../experiments/results/claude-f51-cost-after-reuse/profile.txt)

## Phase breakdown with F47 and F48 active

The panel is F29's 12 g = 6 split refutations, 768 kernels.

| phase | per kernel before reuse (F37) | per kernel after reuse | share after |
|---|---:|---:|---:|
| `discover` (per-group bounds) | 0.048 s | **0.0128 s** | 34.6 % |
| `replay` (per-group checks, strong/weak build) | 0.051 s | **0.0197 s** | 53.0 % |
| `selector_route` | 0.0009 s | 0.0009 s | 2.4 % |
| rest | — | about 0.004 s | 10 % |
| **total** | 0.104 s | **0.0371 s** | |

## The largest remaining self-times

These come from a cProfile of one input (64 kernels, 5.6 s under the
profiler).

1. **The body of `cached_replay`: 0.99 s.**
   * It holds the per-group checks and the strong/weak build.
   * It includes the forbidden-singleton check
     `any(((zero - {s}) | {-s}) in table ...)`, 0.12 s. That check reads
     only blocks and table rows, so **it does not depend on the cover** and
     can be cached like F48's scan.
2. **`bounds_from_demands`: 0.88 s self, 1.91 s cumulative.** This is the
   forced template work, which really differs per cover.
3. **`cnf_residual_dag.normalize`: 0.57 s self, 1.01 s cumulative.** This
   is `physical_normalize` of the strong and weak kernels, about 105
   clauses each. It is per cover, but on a small input.
4. **`checked_bounds`: 0.24 s.** This is per group and per cover.

## What remains to gain

* **Cover-independent work that can still be cached.** The singleton-row
  check is the next piece, about 2 % of total.
* **Per-group work that repeats (hypothesis).** Each joint cover changes
  the forced ports of every group. If each discovery component lies inside
  one repaired group, a component's bounds and checks depend only on that
  group's forced ports. Across 64 covers each group then sees only 2
  distinct forcings, so per-group memoization of `bounds_from_demands` and
  of the per-group replay checks could remove most of the remaining
  `discover` and `replay` time. F52 must first verify that components do
  not span groups. This differs from F37's failed kernel
  factorization: it memoizes per-group discovery and checking results, not
  kernel clauses.
* **It is not needed for g = 7** (projected 5.3 s), only for g = 8 and
  beyond. Added as F52.
