# W22: at-most-one encodings without propagating exclusions

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W22.

* **Code:** [`experiments/claude_w22_nonpropagating_amo.py`](../../experiments/claude_w22_nonpropagating_amo.py).
* **Output:** [`run.json`](../../experiments/results/w22-nonpropagating-amo/run.json).
* **Replay:** `python3 -m experiments.claude_w22_nonpropagating_amo` (about 1 min).

## Setup

**Premise under test (W21's weakest):** every pair exclusion of an encoded
at-most-one group is derivable by unit propagation.

**Measured before the run, on group sizes 6 and 12.** This counts how many
of a group's pair exclusions unit propagation derives.

| encoding (V72, k = 1) | m = 6 | m = 12 |
|---|---|---|
| adder | **0 of 15** | **0 of 66** |
| order | 15 of 15 | 66 of 66 |
| bubble | 15 of 15 | 66 of 66 |
| commander | 15 of 15 | 66 of 66 |

**Instances.** W21's Count_q generator with q = 3, 5:

* UNSAT at n = 41 / 61, SAT at n = 39 / 60;
* no noise, each with a renamed copy;
* adder as the negative control, order as the positive control.

**Arms.** W8b's frozen route, V109's step with q given, and V89's CDCL.

## Results (0 wrong, 0 SAT certified by the modular arms)

| encoding | UNSAT: W8b | given q | CDCL | SAT: CDCL |
|---|---|---|---|---|
| **adder** | **0 / 4** | **0 / 4** | 4 / 4 (0.2–4.3 s) | 4 / 4 |
| order | 4 / 4 | 4 / 4 | 4 / 4 | 4 / 4 |

## Findings

**The premise is necessary, and the adder encoding breaks it.**

* The RUP pre-pass still finds 674–1,218 groups per adder input, but they
  are mostly groups among auxiliaries. On the q = 3 UNSAT input, only 1 of
  the 674 groups consists of block variables alone, against 41 element
  groups. Pair exclusions between block variables do not follow by unit
  propagation.
* Even with q given, the modular certificate cannot be built.
* Soundness is unaffected: the step declines.

**At these sizes CDCL covers the gap,** in 0.2–4.3 s. How the gap grows
with n was not measured.

**Remedy (untested).** Derive exclusions with a bounded search instead of
unit propagation, for example failed-literal probing to depth 2. Or
recognize adder blocks structurally, as V72's capacity step does for
cardinality.
