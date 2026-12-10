# X8: a growing obstruction for boundary-table reuse

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task X8.

## Setting

* **Residual.** A residual R is a CNF over boundary variables x_1 … x_b and auxiliaries.
* **Relation.** Its boundary relation is F(R) = {a ∈ {0,1}^b : R ∧ (x = a) is satisfiable}.
* **Cheap signature.** σ(R) = (#vars, #clauses, the clause-length histogram, the sorted multiset of (positive, negative) occurrence counts per variable).
* **Cache.** A boundary cache stores some representation of F(R) under a key. The cache is *exact* when equal keys imply equal relations.

## Two families

### F1 (blocking, exponential-size residual)

**Construction.** For S ⊆ {0,1}^b closed under complement (a ∈ S ⟺ ā ∈ S) with |S| = 2^(b−1), let R_S contain one blocking clause per a ∉ S. The clause for a has the literal x_i if a_i = 0, and ¬x_i otherwise.

**Claims.**

* **F(R_S) = S.** If a ∈ S, every blocking clause (for some a' ≠ a) has a true literal, at a coordinate where a and a' differ. If a ∉ S, its own clause is falsified.
* **σ(R_S) is the same for all such S.**
  * Every clause has length b, and there are 2^(b−1) clauses.
  * x_i occurs positively in #{a ∉ S : a_i = 0} clauses.
  * The complement map a ↦ ā is an involution on S^c that swaps a_i = 0 with a_i = 1. So that count is |S^c| / 2 = 2^(b−2), and the same holds for negative occurrences.
* **Number of distinct relations.** N_1(b) = C(2^(b−1), 2^(b−2)), so log2 N_1(b) ≥ 2^(b−1) − b (using C(2n, n) ≥ 4^n / (2n + 1)).

### F2 (parity, polynomial-size residual)

**Construction.** For W ⊆ {1..b} with |W| = b/2, P_W is built from Tseitin XOR chains with fresh carries:

* one chain forcing ⊕_{i∈W} x_i = 1;
* one unconstrained chain over the other b/2 variables, whose output occurs only in a clause with a free variable.

**Claims.**

* **Size.** 4b − 6 clauses.
* **F(P_W)** = {a : Σ_{i∈W} a_i odd}.
* **All P_W are isomorphic.** A permutation of the boundary variables taking W to W', together with the matching renaming of the carries, maps P_W onto P_W'. So **every isomorphism-invariant key** agrees on them: σ, canonical labellings that ignore boundary names, graph hashes.
* **Number of distinct relations.** N_2(b) = C(b, b/2), so log2 N_2 = b − ½ log2 b + O(1).

## Measured (b = 3–6 for F1, b = 4, 6, 8, 10 for F2; `python3 -m experiments.claude_x8_boundary_obstruction`)

| family | b | residual clauses | distinct relations N | log2 N | exact table bits (2^b) | members checked | distinct σ | F as predicted | OBDD nodes (min–max) |
|---|---|---|---|---|---|---|---|---|---|
| F1 | 3 | 4 | 6 | 2.6 | 8 | 6 (all) | **1** | yes | 5 |
| F1 | 4 | 8 | 70 | 6.1 | 16 | 70 (all) | **1** | yes | 5–11 |
| F1 | 5 | 16 | 12,870 | 13.7 | 32 | 200 sampled | **1** | yes | 10–19 |
| F1 | 6 | 32 | 601,080,390 | 29.2 | 64 | 200 sampled | **1** | yes | 21–30 |
| F2 | 4 | 10 | 6 | 2.6 | 16 | 6 (all) | **1** | yes | 5 |
| F2 | 6 | 18 | 20 | 4.3 | 64 | 20 (all) | **1** | yes | 7 |
| F2 | 8 | 26 | 70 | 6.1 | 256 | 60 sampled | **1** | yes | 9 |
| F2 | 10 | 34 | 252 | 8.0 | 1,024 | 60 sampled | **1** | yes | 11 |

* "F as predicted" was checked by V89 per boundary assignment: 12 F1 members and 8 F2 members per width.
* **Distinguishing suffix.** For every width, one pair was tested: R, R' with equal σ (and, in F2, isomorphic). The suffix is the b boundary units of some a ∈ F(R) \ F(R'). CDCL gives **SAT on R and UNSAT on R'** in all 8 widths. The suffixes are listed in `run.json`. For example, F1 at b = 6 uses a = 000110, and F2 at b = 10 uses a = e_6.

## What the examples force

* **A cache keyed by σ (or any cheap structural signature) is not exact** on either family. It merges N_1(b) or N_2(b) different relations, and the suffix above is a concrete false merge.
* **A cache keyed by an isomorphism-invariant canonical form (boundary names ignored) is not exact on F2.** All C(b, b/2) residuals are isomorphic, but their relations differ.
  * Exactness requires the key to respect the **labelled** boundary, so that canonization fixes the boundary variables pointwise. Labelled canonical forms do separate both families.
* **Exact tables.** Any exact representation must take at least N distinct values on the family. So in the worst case it needs at least log2 N bits:
  * for F1, ≥ 2^(b−1) − b bits. The 2^b-bit table is optimal up to a factor of 2, and **this grows exponentially in b**;
  * for F2, ≥ log2 C(b, b/2) ≈ b bits. The 2^b-bit table is exponentially wasteful here.
* **Compressed (reduced OBDD, natural order).**
  * F2: every relation has exactly b + 1 nodes (parity of b/2 variables: 2·(b/2) − 1 internal nodes plus 2 terminals). This compressed representation is exact and linear-size.
  * F1: the number of OBDDs with at most s nodes over b variables is at most (b·(s + 2)²)^s. Representing all N_1(b) relations needs s·log2(b(s + 2)²) ≥ 2^(b−1) − b, so **s = Ω(2^b / b) for some member**. The measured sizes grow accordingly: 5 → 11 → 19 → 30 for the maximum over samples at b = 3–6.

## Honest scope and the alternatives that still work

* **F1's obstruction is exponential in b, but not relative to the residual.** The residual itself has b·2^(b−1) literals, more than the 2^b-bit table. The table is never larger than the residual it replaces.
* **F2 has polynomial residuals, but a small exact compressed form.**
* **What is not shown:** a family that is simultaneously polynomial-size, signature- and isomorphism-indistinguishable, and **OBDD-hard** for every variable order. Hidden-weighted-bit or multiplication-based residuals are natural candidates, and this is the missing piece for a growing obstruction against compressed caches.
* **Schemes that still solve both families:**
  * **Re-solving the residual with the suffix, without caching.** F1 by unit propagation: the units either falsify one blocking clause or satisfy all of them. F2 by propagation along the chain: all inputs are fixed, so the outputs follow. Both are linear time in the residual.
  * **Labelled canonical forms as keys, with lazily filled entries** (only queried suffixes are stored).
  * **OBDDs for F2.**

## Files

* Code: `experiments/claude_x8_boundary_obstruction.py` (seed 8008 for sampling; about 1 minute of CPU)
* Result: `experiments/results/x8-boundary-obstruction/run.json`
