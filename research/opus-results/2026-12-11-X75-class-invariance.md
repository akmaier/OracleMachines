# X75: shape classes under permutation, renaming and shuffling: sound, but not shuffle-invariant

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X75 (negative control, after X60 / X66 / X69).

## Design (`experiments/claude_x75_class_invariance.py`)

* **Bases** (11):
  * X60's generated mixed-encoding weak PHP at k = 2, n = 16 and 32: sinz/order, totalizer/commander and bubble/adder alternating, and one order hole among Sinz holes.
  * W94's three `w76_mixed` sources (n = 16, 32, 64).
* **Transforms.** Per base, 10 seeded transforms (seed 75075 + i), each combining:
  * a random permutation of variable indices;
  * a random sign flip per variable;
  * a random clause order (literal order within clauses kept).
* **Procedure.** X66's construct (classes + counter choice + trim) runs on the transformed clauses. Each certificate is checked by v4 on the transformed bytes.
* **Command:** `python3 -m experiments.claude_x75_class_invariance W94DIR`

## Result

| base | classes before | classes after transform (all 10) | verified | lines after |
|---|---|---|---|---|
| mixed PHP, n = 16 (4 bases) | 2 | **16** | 40 / 40 | 5,854–8,296 |
| mixed PHP, n = 32 (4 bases) | 2 | **32** | 40 / 40 | 46,419–69,437 |
| w76_mixed_16 / 32 / 64 | 7 | **16 / 32 / 64** | 30 / 30 | 230–5,453 |

* **Soundness holds: 110 / 110 certificates verify, 0 rejected, 0 declined.**
* **Class invariance fails.** After every transform, every hole is its own class (classes = n), so the certificate carries n proofs instead of 2 or 7. The mixed PHP at n = 32 grows from about 900–1,300 lines (X60) to 46–69 k.
* **Cause, isolated on sinz/order n = 16:**

| transform | classes |
|---|---|
| none | 2 |
| variable permutation + sign flips only | **2** |
| clause shuffle only | **16** |

* **The clause shuffle alone breaks it.** X48 / X60 order each hole's local clauses by source order, and its literals by first occurrence in that order. `canon_signed` numbers auxiliary variables by first occurrence, so the canonical form depends on clause order.
  * Holes that are copies of one encoding but listed in different clause orders get different canonical forms.
  * The result is still sound, because each hole then carries its own proof, but the n-independent bound is lost.
* **Renaming and sign flips are harmless,** as `canon_signed` intends.

## Consequence

* **A shuffle-invariant canonical form is needed** to keep the growing-family bound on reordered sources.
  * Option 1: sort each hole's local clauses by a renaming-invariant key before canonicalizing.
  * Option 2: canonical labelling by iterated colour refinement, as in X46's sign-free key matching.
* The verifier (v4) can stay as is, since it compares the canonical forms the certificate lists. Only the construct's hole and literal ordering must change, so that refs carry the carrier's order.
* Proposed as a follow-up row.

## Files

* Code: `experiments/claude_x75_class_invariance.py`
* Result: `experiments/results/x75-class-invariance/run.json`
