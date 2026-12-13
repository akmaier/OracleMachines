# Z1: X87's canonical search uses at most m(m+1)/2 refinements on every measured hole; equality on S_m

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task Z1 (growing-family bound, after X16).

## Measurement (`experiments/claude_z1_canon_cost.py`; X87 unchanged)

* **What is measured.** X87's canonical search on a single hole: the first hole of a weak PHP instance, with no early-exit set, so the full search runs.
* **Hole width m** (pigeon literals per hole) grows from 9 to 129: k = 2, n = 4–64 holes, m = 2n + 1.
* **Families:**
  * totalizer and adder (X58 / W69);
  * modulo totalizer (W111, p = 2);
  * Sinz, a chain with no tree symmetry, as control;
  * the fully symmetric pairwise at-most-one (`subset`, k = 1, m = 5–33), recorded in `symmetric.jsonl`.
* **Counts** (refinements, leaves, automorphisms found, back-jumps) are independent of machine load. CPU was recorded at load about 20.
* **Command:** `python3 -m experiments.claude_z1_canon_cost`, plus the symmetric run recorded beside it.
* **Base:** `57b7b9e3`.
* **Results files:**
  * `run.json` sha256 `5b963d19…e51274`;
  * `symmetric.jsonl` sha256 `6c81f386…bce9d`.

## Result

| hole width m | refinements (totalizer = adder = mto) | leaves | automorphisms | m(m+1)/2 | CPU totalizer / adder / mto |
|---|---|---|---|---|---|
| 9 | 21 | 6 | 5 | 45 | 0.003 / — / 0.005 s |
| 17 | 91 | 13 | 12 | 153 | 0.015 / 0.038 / 0.027 s |
| 33 | 406 | 28 | 27 | 561 | 0.11 / 0.29 / 0.15 s |
| 65 | 1,770 | 59 | 58 | 2,145 | 0.90 / 2.4 / 1.3 s |
| 129 | 7,503 | 122 | 121 | 8,385 | 9.7 / 23.1 / 12.3 s |

* **The tree encodings share one search.** Totalizer, adder and modulo-totalizer holes of the same width give **identical** counts, so the search depends only on the balanced tree shape, not on the gadget.
  * Adder at n = 4 gives a 20-literal hole: X60 groups two holes there. It is left out of the table.
* **Leaves ≈ m and automorphisms = leaves − 1.** The leaves/m ratio is 0.67 → 0.95, and every leaf after the first yields one generator.
* **Refinements stay below m(m+1)/2,** with refinements/m² from 0.26 to 0.45.
* **Fitted exponents:** refinements ≈ m^2.2, CPU ≈ m^3.0.
* **The control:** Sinz needs 1 refinement and 1 leaf at every m.
* **Fully symmetric holes reach the bound exactly.** For pairwise at-most-one (automorphism group S_m), leaves = m, automorphisms = m − 1 and **refinements = m(m+1)/2 exactly**: 15, 45, 153, 325, 561 at m = 5, 9, 17, 25, 33.

## The bound and its assumption

**Claim, under the assumption below:** for a hole with m literal positions, X87's search uses at most m leaves and at most m(m+1)/2 refinements, hence O(m² · |hole|) time. For these encodings |hole| = O(m), so the time is O(m³).

**Assumption:** at every node of the first path, the cells of the equitable partition after refinement are exactly the orbits of the pointwise stabilizer of the path. In other words, colour refinement plus individualization separates exactly the non-automorphic positions.

**Argument.**
* Under the assumption, every leaf reached after the first is automorphic to it. So each such leaf yields a generator mapping its path to the first path, and X87 back-jumps to the divergence level.
* With the generators so far, the orbit of every other child at that level is covered. One extra leaf per level of the first path is therefore enough, and there are at most m levels.
* The leaf found at divergence level i re-refines along at most m − i levels. Summing over the levels gives at most 1 + 2 + … + m = m(m+1)/2 refinements.
* On S_m every level needs exactly one extra leaf with a full path to the end, which gives equality. On trees, X87's smallest-cell rule finishes many levels early, which gives the measured 0.26–0.45 m².

**Where the assumption holds and where it fails.**
* **It holds for trees and S_m.** Colour refinement identifies trees, and its cells on trees are orbits; S_m is transitive on cells by construction. This covers every renamed-family result so far: X87, X96, X99, X105, X13, X4.
* **It fails, in general, for structures on which colour refinement is not orbit-exact.** For example, CFI-type gadgets and strongly regular graphs: there, individualization-refinement needs exponentially many leaves in the worst case (Neuen–Schweitzer 2018).
  * A hole encoding with such a gadget would be the first counterexample family for this bound.
  * None of the encodings here has one.

## Consequence

* **Invariance with a polynomial bound.** For the balanced-tree and symmetric encodings used so far, the canonical order that makes certification renaming-invariant costs at most m(m+1)/2 refinements per hole, and about m³ CPU.
* **The measured clock limit is a constant-factor matter, not exponential growth.** At m = 129 the cost is 9.7–23 s, so the 10 s clock stops near m ≈ 65–129, as X96 / X105 found.
* **X103's orbit pruning with stored generators cannot beat m leaves on S_m.** One leaf per stabilizer level is needed. The remaining lever is a cheaper refinement step (O(|hole|) → incremental), which would lower CPU to about m² · (amortized step).

## Files

* Code: `experiments/claude_z1_canon_cost.py`
* Results: `experiments/results/z1-canon-cost/run.json`, `symmetric.jsonl`
