# X33: decision rules at the 10 s budget edge

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task X33 (a negative control, after W67 / W74).

## Data and rules (no new route runs; `python3 -m experiments.claude_x33_repeat_rule`)

**Data.**

* **pair:** W34's own frozen run against W67's w34 arm. That is the same route on the same 4,682 inputs, asserted equal by source, name and sha256, run at different times and loads.
* **W74:** 60 edge inputs (recorded 7–10 s) and 60 fast inputs, each with 3 repeats at 1, 6 and 12 concurrent jobs.

**Rules.**

* **raw:** an input counts as decided if the route answered within 10 s.
* **margin m:** decided only if the answer took at most 10 − m s of CPU, for m = 0.5, 1, 2, 3.
* **2-of-3 (W74 only):** decided if at least 2 of the 3 repeats answered, optionally combined with a 1 s margin.
* **Not evaluated:** a 12 s certificate budget for edge rows. That needs new runs above 10 s, which neither data set has.

## Result: paired runs of the same route

| rule | decided, run A / run B | flips between runs (up / down) | decided in both | coverage lost vs raw |
|---|---|---|---|---|
| raw | 4,178 / 4,210 | **86** (59 / 27) | 4,151 | — |
| margin 0.5 s | 4,155 / 4,188 | 107 (70 / 37) | 4,118 | 33 |
| margin 1 s | 4,137 / 4,168 | 115 (73 / 42) | 4,095 | 56 |
| margin 2 s | 3,964 / 4,056 | 156 (124 / 32) | 3,932 | 219 |
| margin 3 s | 3,821 / 3,890 | 161 (115 / 46) | 3,775 | 376 |

## Result: W74 (inputs whose decision differs across the 1 / 6 / 12-job levels)

| rule | edge decided at 1 / 6 / 12 jobs | edge inputs flipping across levels | fast inputs flipping | CPU factor |
|---|---|---|---|---|
| single run, raw | 60 / 60 / 54 | 6 | 0 | 1 |
| single run, margin 1 s | 59 / 57 / 51 | 8 | 0 | 1 |
| 2-of-3 | 60 / 59 / 53 | 7 | 0 | 3 |
| 2-of-3, margin 1 s | 58 / 56 / 51 | 7 | 0 | 3 |

## Findings

* **No per-run rule removes the cross-run flips. Margins make them worse.**
  * A margin moves the decision boundary from 10 s down to 10 − m s, but there are just as many decisions near the new boundary.
  * Between the paired runs, the CPU shift is systematic: the later, less loaded run was about 0.6× as slow on edge rows (W74). So every boundary is crossed by a band of inputs.
  * Flips rise from 86 to 161 while coverage falls by up to 376 decisions.
* **Repeating does not help either.** 2-of-3 majority leaves 7 edge inputs flipping across load levels (against 6 for a single run) at 3× the CPU.
  * Within one load level, repeats rarely disagree: 0–2 inputs in W74. The variance is between load conditions, not within them.
* **Recommended rule for future freeze comparisons.**
  1. Compare arms **paired and interleaved in one process** (W67, X17). Then both arms see the same load, and the systematic shift cancels in the totals: W67's w34 / w67 / w67cap3 totals agree within 2 on the 4,682 inputs, against a net +32 between two runs of one route.
     * This does **not** remove row-level edge noise. Inside W67, w34 and w67 still differ on 65 inputs (30 / 35), all of them budget stops at 8–10 s, and code differences and noise cannot be separated there.
     * So per-row claims in the load-sensitive band remain unreliable even when paired.
  2. When totals from separate runs must be compared, report the number of decisions in the **load-sensitive band** (recorded CPU above about 7 s, W74) as the uncertainty of the difference.
  3. Record the load average with every run.
  4. Not tested here: normalizing the CPU budget by a fixed calibration workload measured at the start of each run.

## Files

* Code: `experiments/claude_x33_repeat_rule.py`
* Result: `experiments/results/x33-repeat-rule/run.json`
