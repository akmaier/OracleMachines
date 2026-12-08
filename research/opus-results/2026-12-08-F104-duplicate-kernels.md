# F104: duplicate kernels among the split's surviving covers

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F102.

* **Base revision:** `16bf6c8b`.
* **Replay command (~10 min):** `python3 -m experiments.claude_f104_duplicate_kernels`
* **Code:** [`experiments/claude_f104_duplicate_kernels.py`](../../experiments/claude_f104_duplicate_kernels.py).
* **Output:** [`run.json`](../../experiments/results/claude-f104-duplicate-kernels/run.json).

## Setup

* **Inputs.** F96's three and F102's four over-cap inputs.
* **Method.** Every surviving cover (after pruning and class collapse) is
  assembled (F97's raw clause list) and deduplicated, and its clause set is
  hashed before normalization.
* **Consistency check.** Every member of each class of equal raw sets is
  normalized, and the outputs must be identical.

## Results

| input | surviving covers | distinct raw clause sets | distinct share | classes consistent |
|---|---:|---:|---:|---:|
| f2_g7_29 | 1,120 | 1,120 | 1.000 | all |
| f2_g8_19 | 3,584 | 3,584 | 1.000 | all |
| f2_g8_20 | 3,360 | 3,360 | 1.000 | all |
| f3d_g8_7 | 1,728 | 1,656 | 0.958 | all |
| f3d_g8_13 | 3,456 | 3,456 | 1.000 | all |
| f3d_g8_23 | 1,841 | 1,841 | 1.000 | all |
| f3d_g8_25 | 2,560 | 2,560 | 1.000 | all |

## Reading

* **Negative result.** After pruning and class-representative collapse,
  the surviving covers' kernels are essentially all distinct: 100 % in six
  inputs, 95.8 % in one.
* **Why.** Class collapse already removes the cover choices that cannot
  change the kernel, so no further duplicates are left to find.
* **A pre-normalization hash memo would save at most 4 %** on one input,
  and it would cost about 1.5 ms per kernel for hashing. Not worth adding.
* **What would still reduce the work:**
  * cheaper per-kernel refutation: F98's deduplicated normalization, then
    the selector;
  * a reduction that is not a kernel equality, for example refuting a
    group's choice once for all extensions when a sub-kernel over fewer
    groups is already UNSAT. That is a larger idea and is not proposed
    here.
