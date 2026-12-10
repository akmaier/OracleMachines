# W57: fixed larger capacity slice

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W57.

* **Code:** [`experiments/claude_w57_capacity_slice.py`](../../experiments/claude_w57_capacity_slice.py)
* **Output:** [`run.json`](../../experiments/results/w57-capacity-slice/run.json)

## Setup

**Variants of V85's route:**

* `cap3`: the capacity slice raised to 3 s;
* `cap4`: the capacity slice raised to 4 s;
* `cap_first`: the capacity step (2 s) moved before the 2 s CDCL slice.

**Inputs:** all 1,596 capacity-gated V85 inputs, plus 500 others sampled
with seed 57.

**Comparator: V85's recorded run.**

## Results

| set | n | V85 (recorded) | cap3 | cap4 | cap_first | CPU V85 / cap3 / cap4 / cap_first |
|---|---|---|---|---|---|---|
| capacity-gated | 1,596 | 1,452 | 1,421 | 1,408 | 1,367 | 3,828 / 4,344 / 4,418 / 6,051 s |
| sample | 500 | 494 | 389 | 374 | 380 | 1,050 / 1,839 / 1,919 / 1,919 s |

## The comparison with V85 is not valid

* **The sample decides it.** On the 500 sampled non-capacity inputs, the
  capacity step never runs differently, yet every variant loses 105–120
  decisions. CPU is about 1.75 times V85's.
* **That is machine load, not the slice.** This run shared the machine
  with 8–12 other jobs for about 5 hours. V85's recorded run did not. The
  same effect appears in W58, W62 and W65, here at its largest.
* **Only the variants are comparable with each other.** They ran in the
  same process, interleaved per input.
  * On capacity-gated inputs: cap3 (1,421) ≥ cap4 (1,408) > cap_first
    (1,367).
  * cap_first also costs 37 % more CPU.
  * So moving the capacity step forward hurts, and a 4 s slice is no
    better than 3 s.

## Recommendation

* **Do not change the capacity slice on this evidence.**
* For W67, compare 2 s against 3 s **in-process**, interleaved per input,
  in the freeze run itself.
* W74, which measures load sensitivity, should run first, on a quiet
  machine, to set the noise floor.
