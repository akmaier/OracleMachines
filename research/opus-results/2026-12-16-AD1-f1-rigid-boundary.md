# AD1: In AC8's family F1, every automorphism fixes every boundary variable a_j, for every number of rows r. So no row clause set gives an ambiguous projection at any size. The proof uses only "no unit clauses in R, row clauses stay inside a row". It is checked against AC8 at r = 2 / 3 and by enumeration at r = 4 / 5 (8,100 chains, 0 moved boundaries)

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AD1.

## Statement

**Family F1** (AC8): row j has variables a_j, x_j, y_j. Every row carries the same set R of binary clauses over {a, x, y} that uses all three variables. The interface is the unit (a_0) and the clauses (¬a_j ∨ a_{j+1}).

**Claim:** for every r ≥ 1 and every such R, every signed automorphism σ (a literal permutation that maps the clause multiset onto itself) satisfies σ(a_j) = +a_j for all j.

## Proof

1. **a_0 is fixed.** R has only binary clauses, so (a_0) is the only unit clause. σ maps unit clauses to unit clauses, hence σ(a_0) = +a_0.
2. **σ preserves the primal graph G,** where variables are adjacent iff they share a clause. Row clauses stay within a row, and the only clauses joining two rows are (¬a_j ∨ a_{j+1}).
3. **Induction step.** Suppose σ(a_j) = +a_j for some j < r − 1. The graph G − a_j has these components:
   * the component C of rows j + 1 … r − 1: it has 3(r − 1 − j) ≥ 3 variables and is attached to a_j only through a_{j+1};
   * what is left of row j (x_j, y_j): at most 2 variables;
   * for j > 0, the component containing a_0.

   Because σ fixes a_j, it permutes the components of G − a_j, preserving their sizes. It fixes the component containing a_0, since it fixes a_0. C is then the only remaining component with ≥ 3 variables, so σ(C) = C.

   Inside C, the only neighbour of a_j is a_{j+1}, so σ(a_{j+1}) = ±a_{j+1}. The only clause over {a_j, a_{j+1}} is (¬a_j ∨ a_{j+1}), so σ maps it to itself. Since σ(¬a_j) = ¬a_j, this forces σ(a_{j+1}) = +a_{j+1}.

By induction σ fixes every a_j. So the induced boundary map is the identity for every r and R, and with one boundary variable per row a projected rename is never ambiguous. ∎

**What the proof uses:** that R has no unit clauses and that R's clauses lie inside one row. It does not use binary width, connectivity of the row, or that R uses all three variables, so it covers any such row family with this interface.

## Check (`experiments/claude_ad1_f1_rigid_boundary.py`)

| r | row sets | automorphisms moving some a_j | capped enumerations (4,096) | max \|Aut\| seen |
|---|---|---|---|---|
| 2 (AC8) | 4,050 | 0 (boundary maps = 1 for all) | 0 | 64 |
| 3 (AC8) | 4,050 | 0 | 0 | 512 |
| 4 | 4,050 | **0** | 6 | 4,096 |
| 5 | 4,050 | **0** | 6 | 4,096 (cap) |

For the 6 capped sets per r, every one of the first 4,096 automorphisms was checked. These are the fully symmetric rows, where x_j and y_j can be exchanged and negated independently, so the group has 8^r elements. Their full groups are covered by the proof.

**Results files:** `run.jsonl` `2b623c48…`, `run.json` `d956e1d0…`.

## Consequence for AC8 / AD10

* **Ambiguity needs the interface itself to be symmetric.** In AC8's family F2 this is the a ↔ x swap of two identical chains.
* **AD10's claim, as a corollary:** when the two chains differ, the argument above applies to each chain separately and pins both boundaries, provided a_0 and x_0 can be told apart. AD10's run tests this.

## Files

* Proof and check: `experiments/claude_ad1_f1_rigid_boundary.py`
* Results: `experiments/results/ad1-f1-rigid-boundary/run.jsonl`, `run.json`
