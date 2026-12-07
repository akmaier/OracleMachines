# F32: F30's cover rule predicts cover counts and split outcomes at g = 6

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F30.

* **Base revision:** `13bde0dd`.
* **Command (651 s wall):** `python3 -m experiments.claude_f32_rule_predictor`
* **Code:** [`experiments/claude_f32_rule_predictor.py`](../../experiments/claude_f32_rule_predictor.py).
* **Output:** [`experiments/results/claude-f32-rule-predictor/run.json`](../../experiments/results/claude-f32-rule-predictor/run.json).

## Setup

All inputs use g = 6, F18's base and seed 20261214. The predictions were
fixed in the module docstring before the run.

* **Clean (60).** F18's generator, rejection-sampled so that no port is the
  y end of 4 or more cross tables.
* **Hit (20).** Exactly one such port: 4 tables on one random (j ≥ 1, y),
  plus random tables.
* **Prediction.** 2 covers for each clean group, and 3 or 4 for the hit
  group. The joint-cover count is their product.
* **Run.** F23's dispatcher at production settings: split cap 64 and a
  10 s budget. Verdicts are checked against Z3 by `trial()`.

## Results (80 inputs, 0 wrong)

| set | rule correct (all groups) | joint covers | SAT decided | UNSAT decided |
|---|---|---|---|---|
| clean | **60 / 60** | 64 on all 60 | 38 / 38 | **22 / 22** by the split |
| hit | **20 / 20** | 96 (12), 128 (8) | 14 / 14 | 1 / 6 |

* **The rule is exact again.** All 480 groups get the predicted kind of
  cover count: 2 for an unhit group, more than 2 for the hit group.
  Together with F30, that makes 1,560 groups with 0 exceptions. Hit
  groups split 12 with 3 covers and 8 with 4.
* **The clean set decides completely.**
  * SAT by a joint state.
  * UNSAT by the split at 64 covers, taking at most 6.96 s.
* **The hit UNSAT inputs stay outside the split.**
  * **Over the cap:** all 6 exceed it, as predicted, so the split never
    runs on them.
  * **Router fallback:** it then decides 1 (hit_0, 3.1 s) and runs out of
    budget on the other 5.
  * **My prediction was too narrow:** I wrote "declined", but the router
    fallback can still decide.
* **SAT is unaffected by hits.** All 34 hit and clean SAT inputs are
  decided by a joint state.

## Consequence

The split's reach at g = 6 is predictable from the cross tables alone,
before running. Every UNSAT input with no port hit 4 times is refuted
within budget. A hit adds a factor of 3/2 or 2 to the joint-cover count
and pushes g = 6 over the cap. F33 tests whether a cost-aware cap
recovers these inputs.
