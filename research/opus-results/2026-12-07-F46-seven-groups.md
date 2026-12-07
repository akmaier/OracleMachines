# F46: seven groups need a 1.55× faster split

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F42.

* **Base revision:** `1d4025fe`.
* **Command (530 s wall):** `python3 -m experiments.claude_f46_seven_groups`
* **Code:** [`experiments/claude_f46_seven_groups.py`](../../experiments/claude_f46_seven_groups.py).
* **Output:** [`experiments/results/claude-f46-seven-groups/run.json`](../../experiments/results/claude-f46-seven-groups/run.json).

## Setup

* **Inputs.** 40 g = 7 inputs from F18's generator, seed 20261215.
* **Template rule.** F42's both-sides rule.
* **Two arms.**
  * Unbounded: the group step with a split cap of 128 and a 300 s CPU
    limit.
  * Production: F23's dispatcher with F42's rule (cap 64, 10 s).
* **Truth.** Z3.

## Results (40 inputs, 0 wrong)

| | SAT (29) | UNSAT (11) |
|---|---|---|
| covers per group (all 280 groups) | 2 | 2 |
| unbounded | 29 / 29 decided, by joint state | **11 / 11 refuted**, 128 kernels each, **14.2–14.7 s** |
| production | 29 / 29 decided | 0 / 11: over the cap, then budget in the router |

* **The prediction holds, at a slightly higher cost.**
  * Predicted: 2⁷ = 128 joint covers at about 0.1 s each, 13 s.
  * Measured: 128 kernels and a median of 14.5 s, about 0.113 s per
    kernel.
* **The speedup needed is 1.55×.** That is the slowest refutation (14.74 s)
  against the 9.5 s usable budget. It applies to the per-kernel cost; the
  cap would also have to rise to 128.
* **SAT stays cheap at g = 7.** The joint state does not depend on the
  split.

## Consequence

Under F42's rule the split's cost is exactly 2^g kernels. g = 6 (64
kernels, about 6–7 s) fits the 10 s budget, and g = 7 does not.

F47 tests the obvious lever: reuse the parts of discovery that do not depend
on the forced cover. F37 records how the per-kernel time divides between
`discover` and `replay`. Any reuse must keep the kernel hashes identical,
so that F17's certificates still replay.
