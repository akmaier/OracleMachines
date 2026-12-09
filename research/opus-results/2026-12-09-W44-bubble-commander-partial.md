# W44: bubble and commander (partial)

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W44.

* **Code:** [`experiments/claude_w44_bubble_proof.py`](../../experiments/claude_w44_bubble_proof.py).
* **Output:** [`run.json`](../../experiments/results/w44-bubble-proof/run.json).

**Status: partial.** No general proof is given for either encoding.

## Bubble

**Approach.** Bubble's pass-l running-maximum wire plays the role of Sinz's
register s[·][l] in W42. So the W42 family was used with that wire in
place of s[i][l]:

* L(i, l) = (¬t[i][l] ∨ W(i, l));
* M(i) = (¬t[i][k]);
* then the empty clause.

The wire W(i, l) for the target [Σ_{j≤i} x_j ≥ l+1] was found by matching
minimal-model functions on sampled inputs. That is a construction
heuristic: the standalone verifier decides.

| k | n | proof lines | verified | V74 (W32) lines |
|---|---|---|---|---|
| 2 | 8 | 51 | **yes** | 243 |
| 2 | 16 | 99 | **yes** | 483 |
| 2 | 32 | 195 | **yes** | 963 |
| 2 | 64 | 387 | no: an L lemma is not RUP | 1,923 |
| 3 | 8–64 | 98–770 | no: an M lemma is not RUP | 515–4,043 |

**Where it breaks.** The family works when every needed step is a single
comparator implication. That happens for k = 2 at n ≤ 32.

* For k = 3, the pass-(k−1) running maximum is built from pass k−2's
  **minimum** (AND) wires.
* So deriving W(i, k−1) from t needs intermediate lemmas such as
  (¬t[i−1][l−1] ∨ ¬x_i ∨ mn-wire). Those are not in the family.
* The k = 2, n = 64 failure is either the same gap at a deeper position or
  a sampling mismatch in the wire search. It was not separated.

**Next.** Add per-comparator lemmas for the min wires. The structure is a
per-pass analogue of W43's per-node Q lemmas. This is not done here.

## Commander

Not attempted beyond analysis.

* The commander encoder's chain registers R_h exist only at **group
  boundaries**, with groups of k + 2 literals.
* Inside a group, no wire computes a prefix threshold. A W42-style clause
  family therefore needs lemmas over the group's commander variables c_j.
  Those are defined by all j-subsets of the group, which is constant size
  for fixed k.
* A family that is exponential only in k looks feasible but was not built.

## What stands

* **Proven for all k, n:** Sinz (W42) and totalizer (W43).
* **Bubble:** machine-checked only for k = 2, n ≤ 32 via this family.
* **Bubble and commander, all sizes:** W32's searched certificates, 80 / 80
  verified up to n = 128.
