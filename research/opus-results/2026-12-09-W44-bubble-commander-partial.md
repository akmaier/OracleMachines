# W44: bubble and commander (partial)

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W44.

* **Code:** [`experiments/claude_w44_bubble_proof.py`](../../experiments/claude_w44_bubble_proof.py).
* **Output:** [`run.json`](../../experiments/results/w44-bubble-proof/run.json)
  for part 2, and `run_sampled.json` for part 1.

**Status: partial.**

* **Bubble:** an explicit family is machine-checked for k = 2, 3 and
  n = 8–64; see part 2 below.
* **Commander:** open.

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


## Part 2: bubble, with an exact wire map and monotone links

Two changes to part 1.

**1. Exact structural wire map instead of sampling.**

* Comparators are created pass by pass; pass p has n − 1 − p of them.
* W(j, p) is the max wire of pass p at step j − p − 1.
* W(p, p) is the min wire of pass p − 1 at step 0.
* W(0, 0) = x₀.

With this map, k = 2 verifies at every n, including n = 64. Part 1's
n = 64 failure was therefore a sampling mismatch.

**2. Monotone links (¬t[i][l] ∨ W(i, l′)) for all l′ ≤ l.**

* Pass k's input at a position is an AND (min wire) over all lower passes'
  running maxima there.
* Unit propagation therefore needs every W(i−1, p) for p < k from a single
  t[i−1][k−1].
* The verifier's counter has no monotonicity clauses (t[l] → t[l−1]),
  which is why part 1 failed for k = 3.

| k | n | proof lines | verified | V74 (W32) lines | verify CPU |
|---|---|---|---|---|---|
| 2 | 8 | 67 | **yes** | 243 | 0.006 s |
| 2 | 16 | 131 | **yes** | 483 | 0.022 s |
| 2 | 32 | 259 | **yes** | 963 | 0.09 s |
| 2 | 64 | 515 | **yes** | 1,923 | 0.39 s |
| 3 | 8 | 168 | **yes** | 515 | 0.013 s |
| 3 | 16 | 336 | **yes** | 1,019 | 0.05 s |
| 3 | 32 | 672 | **yes** | 2,027 | 0.21 s |
| 3 | 64 | 1,344 | **yes** | 4,043 | 0.88 s |

**The family.** For i = 0 … m−1, add:

* L(i, l, l′) = (¬t[i][l] ∨ W(i, l′)) for l′ ≤ l < k and i ≥ l;
* M(i) = (¬t[i][k]);

then the empty clause.

**Size.** The proof has O(k²m) lines, 3.0–3.7× fewer than V74's searched
proofs. The certificate is O(|F|), as for Sinz and totalizer.

**Status.** Every line is accepted by the standalone verifier's RUP check
for k = 2, 3 and n ≤ 64. A written line-by-line RUP argument like W42's has
not been written out. The structure is W42's, with min-wire steps inserted.
So bubble is machine-checked on the tested range, not proven for all k.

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
* **Bubble:** explicit family machine-checked for k = 2, 3 and n ≤ 64
  (part 2). No written all-k proof.
* **Bubble and commander, all sizes:** W32's searched certificates, 80 / 80
  verified up to n = 128.
