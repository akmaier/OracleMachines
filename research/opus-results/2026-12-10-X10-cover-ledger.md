# X10: finite-cover ledger (instantiated with W34's frozen arms)

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task X10.

## Definitions

* **Domain.** D is the set of all finite CNFs, as DIMACS bytes. A presentation is a byte string. A named input is an equivalence class of presentations, fixed by a generator (X2).
* **Arm.** An arm A is a costed procedure A: D → {SAT, UNSAT, UNKNOWN} × ℝ≥0, returning a verdict and its CPU cost.
  * A *recognizer* arm decides only on inputs whose structure it detects. Examples: W34's steps (counting, gf2, hall, capacity, …) behind V93 slices.
  * A *solver* arm (CDCL) can decide any input, given enough time.
  * A verdict counts only if it is **checked**. SAT needs a model checked on the bytes. UNSAT needs a certificate accepted by the standalone verifier; in the cold protocol, re-derived and checked on the original bytes.
* **Success set under budget B.** S_A(B) = {F ∈ D : A(F) ∈ {SAT, UNSAT} is checked and cost_A(F) ≤ B}.
  * Success sets of different arms **overlap**.
  * They depend on B, and in practice on load and clock (X2, W58, and below).
* **Ordered route.** Arms (or steps) A_1 … A_r are run in order, each step i under a slice b_i, with one shared clock B. Then R(B) = {F : ∃ i such that A_i succeeds on F within b_i, and Σ_{j<i} min(cost_j(F), b_j) + cost_i(F) ≤ B}.
  * In general R(B) ≠ ∪_i S_{A_i}(b_i), because the costs of earlier steps are charged to the same clock (X1).
* **Disjoint partition with an explicit complement.**
  * Pieces: P_1 = S_1, P_i = S_i \ ∪_{j<i} S_j, and C = D \ ∪_i S_i.
  * **Union identity:** for every finite panel X, |X ∩ ∪_i S_i| = Σ_i |X ∩ P_i|, and |X| = Σ_i |X ∩ P_i| + |X ∩ C|.

## Instantiation (W34's frozen run; `python3 -m experiments.claude_x10_cover_ledger`)

**Two arms, overlapping:** S_w34 (W34's frozen route) and S_v85, each run under trial() at 10 CPU s on the same bytes.

| panel / denominator | verdict | n | S_w34 | S_v85 | overlap | P1 = S_w34 | P2 = S_v85 \ S_w34 | complement C | identity |
|---|---|---|---|---|---|---|---|---|---|
| all 4,682 rows | SAT | 2,486 | 2,319 | — | — | 2,319 | 14 | 153 | holds |
| | UNSAT | 2,196 | 1,859 | — | — | 1,859 | 24 | 313 | holds |
| | all | 4,682 | 4,178 | 4,136 | 4,098 | 4,178 | 38 | **466** | holds |
| held-out W24 / W27 rows | all | 702 | 385 | 332 | 312 | 385 | 20 | 297 | holds |
| held-out, named input on its first presentation (X2's rule) | SAT | 135 | 108 | — | — | 108 | 1 | 26 | holds |
| | UNSAT | 138 | 90 | — | — | 90 | 4 | 44 | holds |
| | all | 273 | 198 | 197 | 192 | 198 | 5 | **70** | holds |

The per-verdict S_v85 and overlap values are in `run.json`.

**Ordered partition of S_w34 by first-succeeding step.** It sums to exactly the 4,178 decided rows; the other 504 rows are budget stops.

| step | first success |
|---|---|
| cdcl_slice | 3,426 |
| capacity | 210 |
| hall | 124 |
| counting | 97 |
| lit_counting | 87 |
| gf2 | 80 |
| eo_xor | 33 |
| eo_modq_blind | 28 |
| ek_xor | 28 |
| oriented_capacity | 26 |
| cdcl | 18 |
| linear_modq | 17 |
| ordering | 4 |

* A step's first-success count is **not** its success set. A step can decide an input that an earlier step already took. The overlap is measured only between the two arms; step-level overlap would need each step run alone, which was not done.

## Termination versus a uniform polynomial bound

* **Termination on all of D holds.** Every step halts: recognizers are finite procedures, and the final CDCL is complete. So with B = ∞, R(∞) covers all of D. This is a statement about **termination only**.
* **No uniform polynomial bound exists for the route, unconditionally.**
  * Its final step is resolution-based CDCL, which needs exponential time on families such as PHP (Haken).
  * Within a fixed B, the route therefore returns UNKNOWN on part of D. The complement C under B = 10 s is non-empty: it is measured above.
* **Polynomial bounds hold per recognizer, on its recognized class.** Examples: counting / GF(2) elimination / Hall matching on their detected structures; W66 / W111 / W112 explicit certificates for their families (X5: O(m·k³) lines).
  * These are restricted covers. Each holds for a named generator family under its assumptions: balanced tree, fixed k, alignment with the verifier's counter.

## Tested members of the complement (in-process, re-run here)

| input | truth | W34 at 10 s (W34's run) | W34 at 10 s (now) | CDCL, 120 s slice | note |
|---|---|---|---|---|---|
| `w114_mto_3_2_128_renamed` (441,729 clauses) | UNSAT | budget | **budget** (10.1 s) | **budget** (122 s) | **a stable member of C**; but W111's explicit tree-counter certificate for the unrenamed original verifies in 3.3 s |
| `w24_w14_random3:r3_200_4.2_2:original` (840 clauses) | SAT | budget (10.09 s) | **decided** (9.67 s) | SAT in 3.4 s, model checked | **a budget-edge member**: in C in W34's run, not in C now |

* **C is not "the hard part of D".** The modulo-totalizer renaming has a 3 s explicit certificate, and no arm produces it.
* **C under a fixed B is not well defined from a single run.** The random 3-SAT source moves in or out of C at 10 s depending on load. X2's 24 normalized hashes with disagreeing rows show the same thing.

## What an all-CNF theorem would need, and what would falsify the restricted cover

* **An all-CNF cover with a uniform polynomial bound** would need a step whose checked success set is all of D within poly(|F|). That is a polynomial-time SAT decision procedure with polynomial-size checkable UNSAT certificates, so it would imply NP = coNP (and P = NP for the decision part).
  * No step here aims at that.
  * The honest all-CNF statement is termination of the ordered route, with C(B) measured per budget.
* **The current restricted cover** is a claim of this form: "every member of generator family F (encodings E, presentations P, sizes ≤ N) is in R(10 s), checked." It is falsified by **one checked member of F in C on a cold rerun**. Examples already observed:
  * **Presentations:** X2's `bubble_3_24` shuffles normalize to a decided original but are themselves undecided. A cover claimed "closed under clause shuffles" is falsified.
  * **Renamings:** W114's renamings at n ≥ 32 are not covered, though the originals are partly covered. A cover claimed for "signed renamings of tree encodings" is falsified.
  * **Budget edge:** the random 3-SAT source above. Any cover claim at exactly 10 s needs a margin or a repeated-run rule.
* **Missing implication for a family-level theorem:** a proof that the recognizer **recognizes every member** of the family under every presentation in P, not only that a certificate exists. W111 / W112 / X5 give the existence part with a size bound. Recognition from the clauses is what W116 / X4 / X14 test.

## Files

* Code: `experiments/claude_x10_cover_ledger.py` (scratchpad venv's Python; the retests take about 4 minutes of CPU)
* Result: `experiments/results/x10-cover-ledger/run.json`
