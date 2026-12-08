# F72: kernel-hash memo in the split

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F71.

* **Base revision:** `df1f9901`.
* **Replay command (~10 min):** `python3 -m experiments.claude_f72_kernel_memo`
* **Code:** [`experiments/claude_f72_kernel_memo.py`](../../experiments/claude_f72_kernel_memo.py).
* **Output:** [`run.json`](../../experiments/results/claude-f72-kernel-memo/run.json).

## Change

`memo_strong_unsat` is `F16.strong_unsat` with one change.

* After the first strong layer is built, its normalized clause list is
  looked up in a per-split table, keyed by the CNF object and the clause
  tuple.
* On a hit, the stored verdict is returned, and the further discover/replay
  layers and the selector are skipped.
* Equal kernels give equal verdicts, because the rest is deterministic in
  the kernel.

## Results

**F70's group step on F62's 10 g = 9 refutations** (F66 pruning, F70 search,
F58 hoisted replay, cap 512):

* **Verdicts:** identical, 10 / 10.
* **Kernels built:** 1,896 after F66's pruning, of which **1,088 are reused
  from the memo (57 %)**.
* **CPU:** 32.83 s without the memo, 29.88 s with it, **1.10×**.
* **g9_39:** 256 of 512 kernels are reused; CPU goes from 8.20 to 7.28 s.

**F62's 40 g = 9 inputs through the production route (F66 + F70 + F72, cap 512,
10 s, verdicts checked by `trial()`):**

* **SAT:** 30 / 30 decided, max 1.70 s.
* **UNSAT: 10 / 10 decided, in 1.79–4.43 s, except g9_39 at 8.14 s.**

## Reading

* **The memo skips more than half of the kernels but saves only about
  10 %.**
  * The cost of a kernel is in building it: forced discovery, replay and
    normalization of the strong layer.
  * The memo saves only the later layers and the selector, which F56
    already put at about 5 % each.
* **g9_39 now fits the budget, but only just.** It runs at 8.1 s against
  10 s. F61 measured +25 % under heavy load, which would put it over.
* **What would give g9_39 a real margin.** Its duplicate kernels come from
  a group whose cover choice never changes the kernel (F71). Detecting
  that from the probes would halve its covers before any kernel is built:
  * the group's two covers have identical exclusion sets on every table
    that matters;
  * the kernel depends on the cover only through exclusions and diagonals.

  This is added as F73.
* **For the freeze,** F68 includes F72. It is sound and cheap, and it
  turns g = 9 from 9/10 into 10/10. The g9_39 margin is reported
  separately.
