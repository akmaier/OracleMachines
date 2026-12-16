# AC8: In an exhaustive small family of AA3-style chains (4,050 row clause sets × 2 boundary kinds × r = 2 / 3; 48,360 renamed presentations), every valid bijection sends every original clause exactly. With one boundary variable per row, every visible two-variable row rename is identifiable on the boundary (24,060 / 24,060), including 690 row sets with up to 512 completions. With two boundary variables, 216 row sets are ambiguous (two boundary maps) and every rename on them is not identifiable (648 / 648 per r). The projected Boolean function alone identifies nothing: it has 0 or 1 boundary models

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AC8.

## Family and method (`experiments/claude_ac8_projected_rename.py`, base `d7da1cea`)

**Rows:** variables a_j, x_j, y_j. The row clause set R is any subset of the 12 binary clauses over {a, x, y} that uses all three variables (4,050 sets), the same R in every row. Chains of r = 2 and r = 3 rows, with AA3's interface style:

| family | boundary | interface clauses | internal |
|---|---|---|---|
| F1 | {a} | (a₀), (¬a_j ∨ a_{j+1}) | {x, y} |
| F2 | {a, x} | (a₀), (x₀), (¬a_j ∨ a_{j+1}), (¬x_j ∨ x_{j+1}) | {y} |

**Valid bijection:** a signed variable bijection whose image of the complete clause multiset equals the target's. Found by backtracking with occurrence-profile pruning; every returned map is re-verified clause by clause, and none hit the 4,096 cap. Bijections are grouped by their **induced boundary map** (signed restriction to the boundary variables).

**Per row set, the automorphism group of the chain is classified:**

| class | automorphisms | boundary maps |
|---|---|---|
| rigid | 1 | 1 |
| unique_projection | several | 1 |
| ambiguous_projection | — | several |

**Presentations:** the template with one two-variable rename in the last row (a↔x, a↔y or x↔y), then AA3's signed global shuffle (AB13.shuffle_with_map; renaming kept for evaluator-only ground truth).

* A rename that is itself an automorphism is **invisible**.
* For every visible rename, all valid bijections template → presentation are enumerated. The rename is **identifiable after projection** when they all induce the planted boundary map.

**Projected function (r = 2):** ∃internal(chain) as a Boolean function of the boundary variables. Its signed-permutation automorphisms are compared with the restrictions of the full automorphisms.

**Results files:** `run.jsonl` `f185a71a…`, `run.json` `8f720492…`.

## Result

| | F1 r = 2 | F1 r = 3 | F2 r = 2 | F2 r = 3 |
|---|---|---|---|---|
| row sets | 4,050 | 4,050 | 4,050 | 4,050 |
| rigid / unique_projection / ambiguous_projection | 3,360 / 690 / **0** | 3,360 / 690 / **0** | 3,624 / 210 / **216** | 3,624 / 210 / **216** |
| max \|Aut\| | 512 | 512 | 16 | 16 |
| visible / invisible renames | 12,030 / 120 | 12,030 / 120 | 12,150 / 0 | 12,150 / 0 |
| planted map among the bijections | 12,030 | 12,030 | 12,150 | 12,150 |
| every bijection verified clause by clause | 12,030 | 12,030 | 12,150 | 12,150 |
| #bijections = \|Aut\| | 12,030 | 12,030 | 12,150 | 12,150 |
| identifiable after projection | **12,030 / 12,030** | **12,030 / 12,030** | 11,502 (rigid 10,872 + unique 630) | 11,502 |
| not identifiable | 0 | 0 | **648** (all on ambiguous row sets) | 648 |

* **Class is independent of r:** every row set has the same class at r = 2 and r = 3 (4,050 / 4,050 per family).
* **Invisible renames** (120 in F1) are the x↔y swaps on row sets symmetric in x and y.

## Witnesses (r = 3)

**Unique projection with several completions (F1):** R = {(a ∨ x), (a ∨ y)}.
* |Aut| = 8: in each row, x and y can be exchanged, so 2³ automorphisms.
* All 8 fix every a_j, giving one boundary map with 8 completions.
* The renames a↔x and a↔y move the boundary variable. Each presentation has 8 valid bijections, all inducing the planted boundary map, so the boundary rename is identifiable while the internal part is not.
* x↔y is invisible here.
* F2 analogue: R = {(a ∨ x), (a ∨ y), (a ∨ ¬y)}, also |Aut| = 8, one boundary map.

**Ambiguous projection (F2):** R = {(a ∨ y), (x ∨ y)}.
* |Aut| = 2: the identity, and the swap a_j ↔ x_j in every row. The two interface chains and the row clauses are symmetric in a and x.
* These give two boundary maps with one completion each.
* For each of the three renames, the presentation has 2 valid bijections inducing two different boundary maps. Both send every original clause onto the presentation, so the rename is not identifiable from the bytes, even modulo internal variables.

**Ambiguous projection is absent from F1:** none of the 4,050 row sets at r = 2 or 3 is ambiguous. This is an exhaustive check of the chosen family, not a general proof. One supporting fact: (a₀) is the only unit clause in F1, so every automorphism fixes a₀.

## The projected Boolean function identifies nothing

At r = 2, ∃internal(chain) has either:
* 0 boundary models (2,567 F1 / 3,184 F2 row sets), so every signed boundary permutation preserves it (8 / 384); or
* exactly 1 model (1,483 / 866): the units and implication chains force every boundary variable true. Its automorphisms are all permutations fixing that point (2 / 24).

In **every** row set the projected function has more automorphisms than the restrictions of the chain's automorphisms (4,050 / 4,050 per family). This is the projected-singleton situation: a projection to a single model (or none) carries no information about the map. Identifiability comes entirely from the clause multiset, i.e. from which boundary literal occurs in which clauses, not from the projected semantics.

## Reading

* **Several completions do not prevent identifying the rename on the boundary.** In 690 F1 and 210 F2 row sets, all of up to 512 completions agree on the boundary.
* **Non-identifiability needs a boundary automorphism.** In this family it occurs exactly when the row set and the interface are symmetric between two boundary variables (F2, 216 row sets). It never occurs with a single boundary variable.
* **The question must be posed on the CNF, not on its projection.** The semantic projection is a single point or empty, so it identifies no map.

## Files

* Code: `experiments/claude_ac8_projected_rename.py`
* Results: `experiments/results/ac8-projected-rename/run.jsonl`, `run.json`
