# F109: unit propagation before the selector

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F104.

* **Base revision:** `27b58563`.
* **Replay command (~15 min):** `python3 -m experiments.claude_f109_unit_propagation`
* **Code:** [`experiments/claude_f109_unit_propagation.py`](../../experiments/claude_f109_unit_propagation.py).
* **Output:** [`run.json`](../../experiments/results/claude-f109-unit-propagation/run.json).

## Setup

* **Inputs.** F102's 30 dense third-family and F80's 14 family-2 UNSAT
  inputs.
* **Kernels.** Their surviving covers after pruning and class collapse, up
  to 200 per input (seed 20261224). Each kernel is assembled,
  deduplicated and normalized (F97/F98).
* **Two refutations per kernel:**
  * **unit propagation** from the empty assignment (`F45.propagate`; a
    conflict proves UNSAT);
  * **`selector_route`**, the split's terminal.

## Results

| family | inputs | kernels | refuted by UP alone | selector says UNSAT | UP per kernel | selector per kernel |
|---|---:|---:|---:|---:|---:|---:|
| dense family 3 | 30 | 4,549 | **4,548 (99.98 %)** | 4,549 | **0.036 ms** | 2.35 ms |
| family 2 | 14 | 2,209 | **2,209 (100 %)** | 2,209 | **0.034 ms** | 1.91 ms |

## Reading

* **The split's kernels are almost all refuted by unit propagation alone.**
  Out of 6,758, only one needed more.
* **UP is about 60× cheaper than the selector** (0.035 against about 2.1 ms).
  A UP pre-check that answers UNSAT on a conflict, and otherwise falls
  through to the selector, is sound: a UP conflict is a proof of
  unsatisfiability. It removes most of the selector's share (F95: about
  23–26 % of the step).
* **Expected effect.** About 2 ms less per kernel, from about 5 ms to
  about 3 ms, so the 10 s budget would support about 2,500 surviving
  covers instead of about 1,500.
* **The verdict cannot get worse.** A kernel that UP refutes but the
  selector would not could only turn an undecided split into a correct
  refutation. It cannot change a decided verdict.
* **Certificates are unaffected:** they refute kernels by the independent
  DPLL.
* **F110** is added to integrate the pre-check into F98's step and measure
  it end to end.
