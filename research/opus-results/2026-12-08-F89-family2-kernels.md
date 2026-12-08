# F89: per-kernel cost on family 2's undecided splits

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F83.

* **Base revision:** `30dd98fc`.
* **Replay command (~10 min):** `python3 -m experiments.claude_f89_family2_kernels`
* **Code:** [`experiments/claude_f89_family2_kernels.py`](../../experiments/claude_f89_family2_kernels.py).
* **Output:** [`run.json`](../../experiments/results/claude-f89-family2-kernels/run.json).
* **Load.** About 5–6, with F84 and F86's trace running.

## Setup

* **Inputs.** F83's 5 undecided family-2 UNSAT inputs.
* **Sample.** 32 surviving representative covers per input (after pruning
  and class collapse; seed 20261221). Each is refuted with
  `F16.strong_unsat` under F58's hoisted replay and F42's rule.
* **Timers.** The first discover and replay (the kernel build), the
  further layers, and the selector.
* **Comparison.** The same for F76's three slowest g = 10 refutations,
  from F18's family.

## Results (per kernel; projected split = surviving covers × mean)

| input | family | covers left | sampled / refuted | build (discover + replay) | selector | total / kernel | projected split |
|---|---|---:|---|---:|---:|---:|---:|
| f2_g6_17 | 2 | 660 | 32 / 32 | 0.0088 s | 0.0017 s | 0.0107 s | **7.1 s** |
| f2_g7_23 | 2 | 576 | 32 / 32 | 0.0120 s | 0.0018 s | 0.0143 s | **8.2 s** |
| f2_g7_29 | 2 | 1,120 | 32 / 32 | 0.0110 s | 0.0020 s | 0.0135 s | 15.1 s |
| f2_g8_20 | 2 | 3,360 | 32 / 32 | 0.0143 s | 0.0024 s | 0.0172 s | 58.0 s |
| f2_g8_19 | 2 | 3,584 | 32 / 32 | 0.0140 s | 0.0022 s | 0.0166 s | 59.6 s |
| g = 10 (F76's g9_12) | 1 | 252 | 32 / 32 | 0.0148 s | 0.0026 s | 0.0180 s | 4.5 s |
| g = 10 (F76's g9_18) | 1 | 384 | 32 / 32 | 0.0148 s | 0.0029 s | 0.0183 s | 7.0 s |
| g = 10 (F76's g9_17) | 1 | 480 | 32 / 32 | 0.0143 s | 0.0027 s | 0.0176 s | 8.5 s |

* Every sampled kernel is refuted.
* Each refutation takes two discover calls: the second, on the strong
  kernel, finds no further certificate and costs about 0.
* **The first replay is 74–76 % of each kernel's cost.**

## Reading

* **f2_g6_17 and f2_g7_23 are held back only by the cap.** Their 660 and
  576 surviving covers exceed 512, but their splits project to 7.1–8.2 s.
  With the front (about 1.2 s), a cap of 1,024 would decide them in about
  8.3–9.4 s. That is decided, but with no load margin, like g = 10 on
  F18's family.
* **f2_g7_29 needs about 1.9×,** and **the two g = 8 inputs need about 7×**,
  per kernel or in kernel count.
* **Family-2 kernels are no more expensive than F18's at equal g.** At
  0.011–0.017 s they are slightly cheaper than F18's g = 10 kernels
  (0.018 s). The obstacle is the count of non-equivalent covers that
  4-cover groups produce, not kernel size.
* **The per-kernel lever is the first replay (the build).** Neighbouring
  covers share 96–99 % of their clauses (F71), so incremental construction
  is the candidate. It is a larger change, touching the strong lane's
  clause build.
