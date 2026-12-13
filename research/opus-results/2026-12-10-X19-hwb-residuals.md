# X19: polynomial-size boundary residuals that are hard for OBDD-compressed caches

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task X19 (closes X8's open item).

**December 12 citation correction.** Bryant's Theorem 2 establishes an exponential lower bound for every order. The specific finite expression used below is a comparison value; the cited theorem does not state it verbatim as an exact bound for every width. An isomorphism-invariant representation can also transport boundary labels through a verified permutation. Keep that mapping in the lookup and cost model. [Original theorem](https://www.cs.cmu.edu/~bryant/pubdir/ieeetc91.pdf#page=11) · [Projection replay](2026-12-12-noon-review.md)

## Construction

H_b is a residual over boundary variables x_1..x_b plus auxiliaries. All auxiliaries are functionally determined by x.

* **Weight:** a **full** (two-directional) totalizer over x gives s_k ↔ (wt(x) ≥ k) for k = 1..b. The up-clauses are a ≥ i ∧ c ≥ j → r ≥ i + j; the down-clauses are a ≤ i ∧ c ≤ j → r ≤ i + j.
* **Selection:**
  * e_k ↔ s_k ∧ ¬s_{k+1}, i.e. wt(x) = k;
  * t_k ↔ e_k ∧ x_k;
  * y ↔ ∨_k t_k;
  * a unit clause (y).
* **Relation:** F(H_b) = {x : H_b ∧ x is satisfiable} = HWB_b⁻¹(1). Here HWB_b(x) = x_{wt(x)} is the *hidden weighted bit*, with HWB_b(0) = 0.
* **Family:** H_b ∘ π for every permutation π of the boundary labels.
  * All members are isomorphic, so they share every signature and every isomorphism-invariant key.
  * Their relations HWB_b ∘ π differ: 200 sampled π give **200 distinct relations** at both b = 8 and b = 12.

## Statement (with quantifiers)

* **Size:** for every b, H_b has O(b²) clauses. Measured: 161, 229, 305, 389, 481, 585, 697 clauses for b = 8, 10, …, 20.
* **Lower bound (cited from Bryant 1991, not re-proved here; corrected 2026-12-13, Y7):** Theorem 2 reads "Any OBDD representation of HWB requires Ω(1.14ⁿ) vertices" (IEEE Trans. Computers 40(2), p. 11).
  * Its proof, for every variable order and n divisible by 10, gives a fooling set of size C(n/5, n/10), hence at least C(n/5, n/10) − 2 vertices: 0 at n = 10 and 4 at n = 20.
  * Since relabelling permutes the order, this holds for every member H_b ∘ π as well.
  * The 2^(b/5) column below is only a comparison value, not the theorem's bound. [Y7](2026-12-13-Y7-hwb-map.md)
* **Consequence.** Combine this with X8's argument: isomorphism-invariant keys merge the family. An *exact* cache for this family therefore needs labelled keys. If the representation is an OBDD (in any order), it needs exponentially many nodes in b per entry, while the residual itself stays polynomial.
  * This is the family X8 left open: polynomial size, indistinguishable by signature and isomorphism, and OBDD-hard under every order.

## Measured (`python3 -m experiments.claude_x19_hwb_residuals`, seed 19019)

| b | clauses | variables | F(H_b) = HWB_b (exhaustive, V89) | OBDD natural | OBDD reversed | OBDD min over sampled orders | sampled orders | 2^(b/5) | min / 2^(b/5) |
|---|---|---|---|---|---|---|---|---|---|
| 8 | 161 | 49 | 0 mismatches / 256 | 55 | 53 | 47 | 32 | 3.0 | 15.5 |
| 10 | 229 | 65 | 0 / 1,024 | 119 | 107 | 95 | 32 | 4.0 | 23.8 |
| 12 | 305 | 81 | 0 / 4,096 | 238 | 205 | 165 | 32 | 5.3 | 31.3 |
| 14 | 389 | 97 | — | 457 | 381 | 290 | 32 | 7.0 | 41.6 |
| 16 | 481 | 113 | — | 854 | 691 | 476 | 32 | 9.2 | 51.8 |
| 18 | 585 | 131 | — | 1,562 | 1,238 | 1,064 | 10 | 12.1 | 87.7 |
| 20 | 697 | 149 | — | 2,819 | 2,202 | 1,773 | 10 | 16.0 | 110.8 |

* The best sampled order grows by about 1.6–2.2× per two added variables, roughly 2^(0.4 b), while the residual grows roughly quadratically.
* **Caution.** A minimum over *sampled* orders is only an upper bound on the true minimum OBDD size. The every-order statement rests on the cited bound.
  * The measurements are consistent with it: always above the theorem's concrete bound C(b/5, b/10) − 2 (0 at b = 10, 4 at b = 20).
  * The 2^(b/5) column is a comparison value only (corrected 2026-12-13, Y7).

## What still solves it

* Re-solving the residual with the queried boundary assignment needs no cache. Unit propagation fixes the totalizer and the selection gates, so each query is linear in the residual: O(b²).
* Labelled canonical keys with lazily filled entries (X8) also work, storing one bit per queried assignment.
* So the obstruction is specifically against compressing **whole** boundary relations into OBDDs, not against answering queries.

## Files

* Code: `experiments/claude_x19_hwb_residuals.py`
* Result: `experiments/results/x19-hwb-residuals/run.json`
