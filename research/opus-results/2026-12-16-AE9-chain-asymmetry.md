# AE9: AD10's sufficient condition holds on the whole family at r = 2 and 3. When the two boundary chains are made distinguishable by the interface (an extra unit on one chain, forward or reversed) and every boundary variable lies on a chain, none of the 4,050 row sets gives an ambiguous projection. Dropping the second clause of the condition brings ambiguity back: a shortened chain leaves 480 sets ambiguous

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AE9.

## Method (`experiments/claude_ae9_chain_asymmetry.py`, base `fcea71739`)

**Family:** AC8 / AD10's F2. Rows have a_j, x_j, y_j; R is any binary row clause set using a, x, y (4,050 sets); the boundary is {a_j, x_j}; the a chain is (a_0), (¬a_j ∨ a_{j+1}).

**x-chain variants:**

| variant | x chain | condition |
|---|---|---|
| F2u | (x_0), (x_1), (¬x_j ∨ x_{j+1}) | two units vs one on the a chain; units are preserved by automorphisms, so no automorphism maps one chain onto the other |
| F2ur | (x_{r−1}), (x_{r−2}), (¬x_{j+1} ∨ x_j) | reversed and two units, so AD10's reversal symmetry is also excluded |
| F2sh (control) | (x_0), (¬x_j ∨ x_{j+1}) for j < r − 2 | x_{r−1} lies on no interface clause: "every boundary variable on a chain" fails |

**Computation:** all signed automorphisms (AC8.isomorphisms; no cap reached), grouped by the boundary map. A set is ambiguous if it has ≥ 2 boundary maps.

**Results file:** `run.json` `f441612a…`.

## Result

| variant | ambiguous r = 2 | ambiguous r = 3 | witness |
|---|---|---|---|
| F2 identical chains (AD10, for reference) | 216 | 216 | {(a ∨ y), (x ∨ y)} |
| **F2u** | **0** / 4,050 | **0** / 4,050 | — |
| **F2ur** | **0** / 4,050 | **0** / 4,050 | — |
| F2sh (control) | 480 | 480 | {(a ∨ x), (a ∨ y)}: x_{r−1} ↔ y_{r−1} |

## Reading

* **Measured sufficient condition**, exhaustive at r = 2 and 3. Both must hold:
  * (i) the interface admits no automorphism mapping one chain onto the other or reordering it, here because the chains carry different numbers of unit clauses;
  * (ii) every boundary variable lies on an interface chain.

  Together these pin every boundary map in this family.
* **Both parts are needed.** Without (i), AD10's identical, sign-flipped and reversed chains each leave 216 sets ambiguous. Without (ii), the shortened chain leaves 480, as AD10's stride-2 chain did.
* **Toward an all-r proof (AD1's style).** It must show that a_0 is fixed (the single-unit chain's head) and that x_0, x_1 are fixed (the adjacent unit pair). The cut-component induction then runs along each chain. The case where R itself links a_0 and x_0 by a clause of the interface's sign pattern needs care, so this is stated as measured, not proved.

## Files

* Code: `experiments/claude_ae9_chain_asymmetry.py`
* Results: `experiments/results/ae9-chain-asymmetry/run.json`
