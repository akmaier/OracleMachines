# F41: the flip threshold on the coupled group, predicted from the base pair sizes

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F40.

* **Base revision:** `8ad3f5af`.
* **Command (a few minutes):** `python3 -m experiments.claude_f41_coupled_threshold`
* **Code:** [`experiments/claude_f41_coupled_threshold.py`](../../experiments/claude_f41_coupled_threshold.py).
* **Output:** [`experiments/results/claude-f41-coupled-threshold/run.json`](../../experiments/results/claude-f41-coupled-threshold/run.json).

## Setup

This mirrors F40 with the y end on the **R4 coupled** group:
`base(2)` and k copies of `[x_1, y_0, y_0]`, for k = 0…8 and all 16
(x, y).

**Prediction from the k = 0 capture only.** The threshold for y is the
smallest k with (size of y's pair) + 2k > (anchor pair's size).

## Result: prediction exact on all 16 (x, y)

| y | y's pair at k = 0 | anchor pair | predicted threshold | measured (every x) | covers before / after |
|---|---:|---:|---:|---:|---|
| a0 | 2 | 8 | 4 | 4 | 2 / **3** |
| a1 | 2 | 8 | 4 | 4 | 2 / **3** |
| N | 3 | 8 | **3** | **3** | 2 / **4** |
| P | 3 | 8 | **3** | **3** | 2 / **4** |

* **On the coupled group, N and P flip at 3 tables, not 4.** Their pair
  already has 3 members in the base, where the A3 group's has 1 (F40).
  After the flip, the cover counts are the same as F36's: 3 for a0/a1 and
  4 for N/P.
* **The general rule is the pair-size comparison.** F30's fixed "four"
  is that comparison specialized to the A3 group. In F18's generator the
  coupled group is always group 0, which is never a y end (i < j), so the
  lower threshold never showed up there.
* **For F39.** A table-based admission predictor should compare pair sizes
  per group, using the base sizes 1 or 2 or 3 and 8, rather than a fixed
  four.
