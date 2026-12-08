# F71: why g9_39 has no prunable covers, and how much kernels share

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F70.

* **Base revision:** `881cefc5`.
* **Replay command (~2 min):** `python3 -m experiments.claude_f71_kernel_sharing`
* **Code:** [`experiments/claude_f71_kernel_sharing.py`](../../experiments/claude_f71_kernel_sharing.py).
* **Output:** [`run.json`](../../experiments/results/claude-f71-kernel-sharing/run.json).

## Setup

* **Inputs.** F62's 10 g = 9 refutations, 512 joint covers each. The strong
  kernels come from F63's `kernels()` (F42's rule, F58's hoisted replay).
* **Sharing measure.** For each pair of joint covers that differ in exactly
  one group, the fraction of normalized clauses the two kernels share
  (|K1 ∩ K2| / |K1 ∪ K2|).

## Results

| input | cross tables | distinct kernels | empty-clause kernels | kernel size (min / median / max) | neighbour sharing (mean / min) |
|---|---:|---:|---:|---|---|
| g9_6 | 18 | 65 | 384 | 1 / 1 / 163 | 0.858 / 0.0 |
| g9_12 | 15 | 49 | 320 | 1 / 1 / 160 | 0.857 / 0.0 |
| g9_16 | 18 | 65 | 256 | 1 / 79 / 162 | 0.827 / 0.0 |
| g9_17 | 16 | 97 | 320 | 1 / 1 / 162 | 0.815 / 0.0 |
| g9_20 | 14 | 49 | 320 | 1 / 1 / 159 | 0.816 / 0.0 |
| g9_24 | 13 | 85 | 344 | 1 / 1 / 158 | 0.823 / 0.0 |
| g9_33 | 17 | 113 | 400 | 1 / 1 / 163 | 0.852 / 0.0 |
| g9_34 | 13 | 25 | 416 | 1 / 1 / 158 | 0.873 / 0.0 |
| g9_37 | 17 | 13 | 464 | 1 / 1 / 161 | 0.923 / 0.0 |
| **g9_39** | 15 | **256** | **0** | **158 / 160 / 161** | **0.986 / 0.963** |

A sharing of 0.0 occurs when one kernel of the pair has normalized to the
empty clause alone and the other has not.

## Reading

* **g9_39 differs in kind from the other nine.**
  * No table is ever fully excluded, so F66 has nothing to prune.
  * All its kernels are non-trivial, at 158–161 clauses.
  * **Exactly half of its 512 kernels are distinct (256).** One group's
    cover choice never changes the strong kernel; the two covers of that
    group exclude nothing that matters.
* **Two consequences for g9_39.**
  * A **memo on the strong kernel's hash** inside `strong_unsat` would skip
    the remaining discover/replay layers and the selector for 256 of its
    512 covers. Equal kernels have equal verdicts, so this is sound
    trivially.
  * Neighbouring kernels share **96–99 % of their clauses**, so
    incremental construction (rebuilding only the changed group's clauses)
    has a large upper bound. It is also more invasive.
* **For the other nine inputs,** F66 already removes the empty-clause
  kernels. Among the rest, distinct kernels are 13–113, so the hash memo
  would help there too.
* **F72** is added: the kernel-hash memo in `strong_unsat`, measured on
  g9_39 and F62's other refutations, with identical verdicts.
