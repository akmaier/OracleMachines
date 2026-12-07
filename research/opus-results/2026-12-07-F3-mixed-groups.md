# F3 — Propagation-first on C3's mixed groups

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after R6.

* **Base revision:** `99dc889c`.
* **Command (about 70 CPU s):** `python3 -m experiments.claude_f3_mixed_groups`
* **Code:** [`experiments/claude_f3_mixed_groups.py`](../../experiments/claude_f3_mixed_groups.py).
  The entry is R2's `recognize`, the compilation is R6's, and the comparator is R6's `parity_route`.
* **Output:** [`experiments/results/claude-f3-mixed-groups/run.json`](../../experiments/results/claude-f3-mixed-groups/run.json).
* **Panel:** the 2,823 C3 complementary-side inputs, canonical and signed 909.
  Z3 is used for validation only.

## Rule

* **Encoding.** Every required table becomes 2-CNF over {p_g, q_g, e_g}, as
  in C3 and R6. Each mixed group adds the constraint e_g = p_g ⊕ q_g.
* **Exact arm.** Compute the forced literals of the current 2-CNF. A literal
  l is forced iff ¬l reaches l in the implication graph, which is sound
  because every model satisfies it.
  * Once one of p_g, q_g or e_g is forced, the XOR reduces to a binary
    equivalence between the other two. It is added with its justification
    recorded, and the step repeats to a fixpoint.
  * If 2-SAT fails, the answer is UNSAT, with an implication contradiction
    whose edges are re-derived.
  * Once every XOR is resolved, 2-SAT gives a model. Every XOR is re-checked
    and the lift is checked on all source clauses.
  * Otherwise the arm declines with `unresolved_xor`.
* **SAT-only arm (heuristic).** When no XOR can be resolved, fix p_g of the
  first unresolved group to its value in the current 2-SAT model and
  continue.
  * This step keeps the 2-CNF satisfiable, because the chosen literal is not
    forced false.
  * A later contradiction is a **decline**. This arm never claims UNSAT after
    a decision, and every SAT is a checked model.

## Results

The counts are identical in the canonical and signed 909 presentations.

| arm | SAT decided | UNSAT decided | declined | wrong |
|---|---:|---:|---:|---:|
| R6 `parity_route` | 420 | 14 | 2,389 | 0 |
| **F3 exact** | **1,167** | **71** | 1,585 (1,584 SAT + 1 UNSAT) | 0 |
| F3 SAT-only heuristic | **2,751 (all SAT)** | 71 (no decision taken) | **1** (UNSAT) | 0 |

* **The exact arm recovers 804 inputs beyond R6:** 747 SAT and 57 UNSAT. It
  loses none of R6's decisions. In total, 1,238 of 2,823 (43.9%) are decided
  exactly. The arm resolved 851 XORs.
* **The work is polynomial.** The forced-literal computation dominates. The
  charge is at most 544 per input (literal visits plus implication visits)
  and 640,177 over the panel.
* **The SAT-only arm decides every satisfiable input.** Each model is checked
  on all source clauses. Its 71 UNSAT answers are exactly the exact arm's,
  reached before any decision. This is a measured heuristic on two-group
  instances, not an exactness claim.
* **One input is left: the smallest explicit remainder.** It is panel index
  7719, UNSAT, with both groups mixed:

  | table | ports |
  |---|---|
  | T1 | x₁ = 10, x₁ = 10, x₂ = 00 |
  | T2 | x₁ = 00, x₁ = 11, x₂ = 11 |
  | T3 | x₁ = 01, x₂ = 01, x₂ = 10 |

  * The constraints are (x₁ = 10 ∨ x₂ = 00), (e₁ = 0 ∨ x₂ = 11) and
    (x₁ = 01 ∨ e₂ = 1).
  * No literal is forced, so refuting it needs reasoning that combines both
    XORs with the 2-clauses.

## Consequences for the C3 remainder

* **The 10% threshold is exceeded,** so the hardness reduction requested
  below that threshold is not needed for this panel. On C3's exhaustive
  two-group panel, exact reasoning now decides all but 1,585 of the original
  2,823 remainder. Every SAT member falls to a polynomial heuristic with a
  checked model.
* **What is still open:**
  * an exact rule for the unresolved UNSAT core (2-clauses plus two
    3-variable XORs with no forced literal);
  * the NP-hardness question for mixed groups with many groups. R6's sketch
    applies there, and the two-group panel is too small to test it.
