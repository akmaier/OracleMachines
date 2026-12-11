# X58: X48's shape construct refuses mixed and perturbed holes

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X58 (negative control, after X48).

## Inputs

* **Base:** k = 2, n = 16, using W69's encoders.
* **Classes:**
  * **(a) mixed (4):** holes alternate sinz/order, totalizer/commander or bubble/adder, plus one order hole among 15 Sinz holes.
  * **(b) perturbed (36):** order weak PHP with one clause of one hole edited. There are 12 seeded edits each (seed 58058) of three kinds: a literal flipped, a clause dropped, a clause duplicated.
  * **(c) capacity (1):** hole 0 encoded at most k + 1. The instance is then SAT.
  * **(d) SAT siblings (6):** m = k·n, for Sinz, totalizer, order, adder, bubble and commander.
* **Procedure.** Each input goes to `X48.construct`. Any certificate would be checked by v4, and the truth is decided independently by V89 CDCL with a 60 s slice.
* **Command:** `python3 -m experiments.claude_x58_shape_refusal`

## Result

| class | inputs | declined at | certificates issued | truth (CDCL 60 s) |
|---|---|---|---|---|
| mixed | 4 | shape: 4 | 0 | unknown: 4 |
| perturbed: flip | 12 | shape: 12 | 0 | SAT 7, unknown 5 |
| perturbed: drop | 12 | shape: 12 | 0 | SAT 5, unknown 7 |
| perturbed: duplicate | 12 | shape: 12 | 0 | unknown 12 |
| capacity k + 1 | 1 | shape | 0 | SAT |
| SAT siblings | 6 | structure: 6 (m − 1 not divisible by n) | 0 | SAT 6 |

* **0 unsound and 0 certificates on all 47 inputs.** Every one is declined before any proof is built: 41 at the shape-equality test and 6 at the structure test.
* **19 inputs are SAT, and all 19 are declined.** These are 12 perturbed inputs and the capacity case (13, declined at shape), plus the 6 SAT siblings (declined at structure).
* **The refusal is conservative.** Duplicating a clause does not change the instance (still UNSAT, like the base), but it breaks exact shape equality, so X48 declines it.
  * The 12 flip / drop edits of unknown truth are probably still UNSAT. CDCL does not decide them in 60 s, which is typical of PHP refutations, though this is not proved.
  * X48 does not try to certify them. Their holes differ, and the certificate would need per-hole proofs, which X48 does not attempt.
* **Soundness rests on v4,** not on X48. Even if shape equality were mis-checked, v4 compares signed canonical forms itself. X48's declines only save the work of building certificates that v4 would reject.

## Files

* Code: `experiments/claude_x58_shape_refusal.py`
* Result: `experiments/results/x58-shape-refusal/run.json`
