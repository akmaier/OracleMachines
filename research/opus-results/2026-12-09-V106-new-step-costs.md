# V106: cost of the new certificate steps

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V106.

* **Code:** [`experiments/claude_v106_new_step_costs.py`](../../experiments/claude_v106_new_step_costs.py).
* **Output:** [`run.json`](../../experiments/results/claude-v106-new-step-costs/run.json)
  and `run.jsonl`, one row per input.
* **Replay:** `python3 -m experiments.claude_v106_new_step_costs`.

## Setup

Each step runs alone, with a 10 CPU s cap, before it enters a freeze. This
is the V48 lesson.

* **Steps:**
  * ordering (V95);
  * eo_xor with V98's RUP pre-pass;
  * ek_xor (V99);
  * eo_modq (V101, q = 3).
* **Inputs:** V38's 2,178 controls and V67's 3,023 frozen inputs.

## Results (0 SAT decided by any step)

| step | inputs | decided | over 1 s | max | total CPU |
|---|---|---|---|---|---|
| ordering | V38 | 0 | 351 | 2.6 s | 574 s |
| ordering | V67 | 4 | 390 | **4.0 s** | 721 s |
| **eo_xor, pre-pass** | V38 | 246 | **840** | **10.1 s** | **5,158 s** |
| **eo_xor, pre-pass** | V67 | 281 | **959** | **10.4 s** | **6,005 s** |
| ek_xor | V38 | 0 | 168 | 2.4 s | 421 s |
| ek_xor | V67 | 9 | 232 | 6.0 s | 670 s |
| eo_modq | V38 | 2 | 73 | 1.3 s | 139 s |
| eo_modq | V67 | 26 | 97 | 2.5 s | 205 s |

## Where the cost comes from

The slow inputs are concentrated in F114's multi-group panels:
`many_groups`, `six_groups`, `ten_groups` and the `family*_g7/8`
families.

The decisions come from:

* **eo_xor:** 281 decided, from `many_groups` 39, `two_group_unsat` 28,
  V57's targeted inputs 18, portstar and chains.
* **eo_modq:** mutilated chessboard, onto-PHP, unbalanced tiling.

## Findings

* **The RUP pre-pass is the most expensive recognizer by far.** On V67's inputs it costs
  about 3.8× the other three steps combined (6,005 s against 1,596 s), with 959 inputs over 1 s and a
  10.4 s maximum. It must be budgeted; V85 caps it, and W8 / W8b run it
  last in a 1 s slice. W16 measures cheaper variants.
* **Ordering detection is not free.** 390 inputs take over 1 s, up to 4.0 s.
  W8 and W8b run it **unbudgeted** as their first step. That is part of
  their control cost. The next freeze should put it in a slice, or gate it
  on clause shape: the ordering principle has n(n−1)/2 antisymmetry
  clauses.
* ek_xor and eo_modq cost up to 6.0 s and 2.5 s, which fits 1–2 s slices
  with few losses.
* No step decides any SAT input, as required.
