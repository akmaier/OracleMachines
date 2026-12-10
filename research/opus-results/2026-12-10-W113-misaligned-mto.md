# W113: misaligned modulo totalizer (negative control for W111)

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W113.

## Question

W111 certified the modulo totalizer on the verifier's `tree` counter (15 / 15 certificates, linear size). W111's weakest premise is that this success comes from the encoding's tree coinciding with the verifier's, and not from the modulo totalizer simply being easy.

## Setup

* **Encoding:** the same encoding as W111 (`W111.mto(..., ceil=True)`), but with the other split: the left child gets ⌈size / 2⌉, while the verifier's tree gives it ⌊size / 2⌋.
* **Correctness:** checked by brute force for m ≤ 8. Mismatches: **0 / 0 / 0** for (k, p) = (2, 2), (3, 2), (3, 3).
* **Lemmas:** W111's lemmas, attempted bottom-up at every verifier node whose leaf range is also an encoding node.
  * W92's emitter branches on that encoding node's children registers and carry. These are the same branching bits as W111.
  * Where the ranges differ, there is no encoding register to state a lemma about.
* **Finish:** the empty clause is then tried.
* **Instances:** weak PHP(kn + 1, n), n = 8–64; one hole is attempted.

## Result

| k | p | n | verifier nodes | coinciding | lemmas closed | failed | complete | lines | W111 lines (aligned, verified) |
|---|---|---|---|---|---|---|---|---|---|
| 2 | 2 | 8 | 16 | 3 | 5 | 3 | no | 21 | 71 |
| 2 | 2 | 16–64 | 32–128 | 3 | 5 | 3 | no | 21 | 143–575 |
| 3 | 2 | 8 | 24 | 7 | 13 | 4 | no | 34 | 143 |
| 3 | 2 | 16 / 32 / 64 | 48 / 96 / 192 | 15 / 31 / 63 | 29 / 61 / 125 | 4 | no | 50 / 82 / 146 | 295 / 599 / 1,207 |
| 3 | 3 | 8–64 | 24–192 | 7–63 | 13–125 | 4 | no | 40–152 | 118–958 |

* **0 / 12 certificates are complete.** The control behaves as predicted: without alignment there is no certificate.
* **Only size-2 nodes and the root coincide.** Listing the nodes confirms it: for m = 17, (0, 2), (15, 17) and the root; for m = 25, the size-2 nodes (4, 6), (7, 9), … and the root.
  * Every lemma at a size-2 node closes, because its children are leaves, whose registers are the literals themselves.
  * At the root, 3 (k = 2) or 4 (k = 3) target lemmas fail ("branch not closed by UP").
  * The root lemmas need the verifier's children registers R_A, R_B to be bounded by the encoding. Their leaf ranges have no encoding node, so unit propagation cannot count across the shifted boundary.
* **W111's success is therefore due to alignment, not ease.** The same encoding, correct by brute force and differing only in the split rule, loses every lemma above the bottom level.
* This matches W91 for the adder: misalignment fails locally, at the nodes where the trees differ. W97's alignment principle now holds for a third tree encoding, and for a non-unary one.

## Limits

* Only the split rule was varied. Other kinds of misalignment (a permuted leaf order, an unbalanced tree) are not tested.
* For one-off misaligned nodes, a gadget CDCL fallback (W89's style) could still close the root. That is not attempted here, because the control asks whether the solver-free tree construction depends on alignment.

## Files

* Code: `experiments/claude_w113_misaligned_mto.py`, plus the `ceil` option in `experiments/claude_w111_modulo_totalizer.py` (default unchanged)
* Result: `experiments/results/w113-misaligned-mto/run.json`
