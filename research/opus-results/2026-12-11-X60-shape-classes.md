# X60: shape classes, one proof per class of equal holes

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X60 (growing-family bound, after X48 / X58).

## Method (`experiments/claude_x60_shape_classes.py`)

* **Classes.** Holes and their literal orders are as in X48. They are grouped by v4's `canon_signed`.
* **Proofs.** Each class has one **carrier** hole with its own V89 CDCL proof of the hole problem (local clauses plus the verifier's sequential at-least-(k + 1) counter). Every other member is a signed ref to its class's carrier. The result is oracle-cert-4, checked by `verify_certificate_v4.py`.
* **Bound.** Lines = Σ over classes of one hole proof. This is independent of n for a fixed set of classes; X48 is the one-class case.
* **class_sat.** If a class's hole problem is satisfiable (its holes can hold k + 1 pigeons), no capacity-k certificate exists and the input is declined.
* **Inputs:**
  * **(a) 16 generated mixed-encoding weak PHP.** These are UNSAT by construction: every hole is an at-most-k encoding and m = kn + 1. Holes alternate sinz/order, totalizer/commander or bubble/adder; a fourth case has one order hole among Sinz holes. k = 2, n = 16, 32, 64, 128.
  * **(b) X58's 47 controls,** regenerated identically, with truth taken from X58's 60 s CDCL.

## Result

| inputs | verified | declined | truth (X58 CDCL 60 s) |
|---|---|---|---|
| generated mixed (16) | **16** (2 classes each) | 0 | UNSAT by construction |
| X58 mixed (4) | **4** | 0 | unknown → **now certified UNSAT** |
| X58 one-clause edits (36) | **23** | 13 (class_sat) | the 23: unknown → **now certified UNSAT**; the 13: 12 SAT, 1 unknown |
| X58 capacity k + 1 (1) | 0 | 1 (class_sat) | SAT |
| X58 SAT siblings (6) | 0 | 6 (structure) | SAT |

* **0 unsound and 0 rejected.** All 43 certificates verify. Every SAT input is declined, either because its edited hole's problem is satisfiable (class_sat) or at structure.
* **Shape classes settle 27 of X58's inputs whose truth was unknown.** These are the 4 mixed sources and 23 one-clause edits (5 flips, 6 drops and all 12 duplicates), all now certified UNSAT.
  * The one remaining unknown edit (drop2) has a hole whose problem is satisfiable. Its truth stays open.
* **Lines for the generated mixed PHP** (2 classes, about the sum of the two encodings' X48 proofs):

| n | sinz/order | totalizer/commander | bubble/adder | 1 order among Sinz |
|---|---|---|---|---|
| 16 | 354 | 472 | 487 | 354 |
| 32 | 898 | 848 | 1,308 | 898 |
| 64 | 1,710 | 1,945 | 2,631 | 1,710 |
| 128 | 2,685 | 3,280 | 5,347 | 2,685 |

  * Build plus verify is at most 12.1 s (bubble/adder at n = 128), and within 10 s for all other cases.
  * Lines grow with m through each class's hole problem, as in X48, not with the number of holes.
* **The class sizes show the structure.** Alternating encodings give [n/2, n/2]; a single odd hole gives [n − 1, 1]. In the edited inputs, the edited hole is a singleton class next to 15 unchanged holes.

## Consequence

* **Shape classes remove X58's conservative refusals without losing soundness.** A certificate exists exactly when every class's hole problem is UNSAT, and v4 checks each claim.
* The cost is one hole proof per distinct shape, so the bound stays independent of n for a fixed number of classes.

## Files

* Code: `experiments/claude_x60_shape_classes.py`
* Result: `experiments/results/x60-shape-classes/run.json`
