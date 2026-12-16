# AD10 (claim falsified): Making the two boundary chains differ does not remove AC8's ambiguous projections. Flipping the x chain's polarity leaves 216 ambiguous row sets (the sign-mirrored ones), and reversing its direction leaves exactly the same 216 (a ↔ x combined with reversing the rows). Giving the x chain stride 2 raises the count to 480. What removes ambiguity is the interface having no automorphism that moves a boundary variable, not the chains merely looking different

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AD10.

## Method (`experiments/claude_ad10_asymmetric_interface.py`, base `56b6c0be`)

**Family:** AC8's F2. Rows have a_j, x_j, y_j; R is one binary row clause set (all 4,050 sets using a, x, y); the boundary is {a_j, x_j}. The a chain is always (a_0), (¬a_j ∨ a_{j+1}).

**x-chain variants:**

| variant | x chain | relation to the a chain |
|---|---|---|
| F2 (AC8) | (x_0), (¬x_j ∨ x_{j+1}) | identical |
| F2p polarity | (¬x_0), (x_j ∨ ¬x_{j+1}) | the a chain under x ↦ ¬x |
| F2d direction | (x_{r−1}), (¬x_{j+1} ∨ x_j) | runs from the last row to the first |
| F2l stride | (x_0), (¬x_j ∨ x_{j+2}) | a different interface graph |

**Computation:** for every R and r = 2, 3, all signed automorphisms are enumerated (AC8.isomorphisms; no cap reached) and grouped by the induced boundary map on {a_j, x_j}. A set is **ambiguous** if it has ≥ 2 boundary maps.

**Results files:** `run.jsonl` `ba8f4262…`, `run.json` `492b2e68…`.

## Result

| variant | ambiguous sets r = 2 | r = 3 | same sets as F2? | witness R |
|---|---|---|---|---|
| F2 (AC8) | 216 | 216 | — | {(a ∨ y), (x ∨ y)} |
| F2p polarity | **216** | **216** | no (sign-mirrored) | {(¬a ∨ y), (x ∨ y)} |
| F2d direction | **216** | **216** | **yes, identical** | {(a ∨ y), (x ∨ y)} |
| F2l stride 2 | **480** | **480** | no | {(a ∨ x), (a ∨ y)} |

**Why each survives:**

* **Polarity (F2p).** The x chain is the a chain under the signed renaming x ↦ ¬x. So σ: a_j ↦ ¬x_j, x_j ↦ ¬a_j is an automorphism whenever R is invariant under the signed swap a ↔ ¬x. That gives the same count (216), on the mirrored row sets.
* **Direction (F2d).** σ: a_j ↦ x_{r−1−j}, x_j ↦ a_{r−1−j}, y_j ↦ y_{r−1−j} maps (a_0) to (x_{r−1}) and (¬a_j ∨ a_{j+1}) to (¬x_{r−1−j} ∨ x_{r−2−j}), which is the reversed x chain. So whenever R is symmetric in a ↔ x (exactly AC8's 216 sets), the chains are exchanged together with the row order. A path reversed is still a path.
* **Stride (F2l).** With stride 2 some x_j lie on no interface clause (x_1 at r = 3; x_1 at r = 2, where the x chain is just (x_0)). Such an x_j is boundary-labelled but structurally internal. Whenever R is symmetric in x ↔ y it can be swapped with y_j, which moves the boundary map. That gives more ambiguous sets, not fewer.

## Reading

* **Ambiguity of the projected rename is governed by the automorphism group of the interface together with R,** not by whether the chains look alike.
  * AD1's argument pins a boundary variable when it sits on a chain anchored by a *unique* unit and reached only through cut vertices.
  * Here each chain has its own unit, but the pair of chains has a symmetry (sign flip, or reversal with a row permutation) that the units do not break.
* **A sufficient condition, in AD1's style:** the interface admits no automorphism that exchanges or re-orders the boundary chains. For example, give the chains different lengths or attach different numbers of units. Checking that condition, not "make the chains different", is the falsifiable next step.

## Files

* Code: `experiments/claude_ad10_asymmetric_interface.py`
* Results: `experiments/results/ad10-asymmetric-interface/run.jsonl`, `run.json`
