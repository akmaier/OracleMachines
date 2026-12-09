# V116: held-out variants of the ordering principle

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V116.

* **Code:** [`experiments/claude_v116_ordering_variants.py`](../../experiments/claude_v116_ordering_variants.py).
* **Output:** [`run.json`](../../experiments/results/claude-v116-ordering-variants/run.json).
* **Replay (about 10 min):** `python3 -m experiments.claude_v116_ordering_variants`.

[V95](2026-12-09-V95-ordering-proofs.md)'s direct proof uses only
transitivity, antisymmetry and the predecessor clauses. Its detection uses
the predecessor clauses and the antisymmetry partners. The variants below
test whether those really are its only premises.

| variant | change |
|---|---|
| partial | totality clauses dropped. A strict partial order on a finite set still has a minimal element, so the formula stays UNSAT. |
| aux_trans | transitivity written through auxiliaries: (¬x_ij ∨ ¬x_jk ∨ b_ijk) and (¬b_ijk ∨ x_ik) |
| noise | 2n random 3-clauses added |
| all | all three changes combined |

Each variant uses n = 10, 15, 20, 30, original and renamed. The **SAT
near-misses** drop one predecessor clause. Near-misses with noise are
omitted, because their truth is not known by construction.

## Results (10 CPU s each; 0 wrong)

| variant | UNSAT | V95 | V89 CDCL | SAT near-misses certified |
|---|---|---|---|---|
| partial | 8 | **8** | 3 | 0 / 8 |
| aux_trans | 8 | **8** | 3 | 0 / 8 |
| noise | 8 | **8** | 3 | — |
| all | 8 | **8** | 3 | — |
| **total** | **32** | **32** | 12 | **0 / 16** |

* **The proof needs no totality.** The derivation of B_{m−1}(i) uses only
  transitivity and antisymmetry, so the partial-order variant is decided
  unchanged.
* **Auxiliary transitivity costs one extra propagation step.** The
  certificate is still RUP.
* **Noise is ignored.** The noise clauses are neither predecessor clauses
  nor antisymmetry pairs.
* CDCL decides only n ≤ 15 in every variant. V95 decides every size,
  original and renamed.
