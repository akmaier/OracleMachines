# AD11: Commander admits no RUP-only map from sinz's prefix counter. An exact necessary condition fails at 29 / 40 (k = 2) and 46 / 60 (k = 3) positions at n = 20, so the claim's first half is confirmed. Bubble's comparator outputs compute every sinz prefix count: 80 / 80 … 432 / 432 auxiliaries are matched by function. The transported proof verifies at k = 2 (n = 20, 48) and is rejected at capacity k ± 1. At k = 3 the chosen map breaks on a mapped clause that the bubble hole does not imply, so the claim's second half holds only partly: proved at k = 2, open at k = 3

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AD11.

## Method (`experiments/claude_ad11_counter_maps.py`, uses AC7's transport and layout)

**Setup.** AC7's transport needs φ: sinz's a(i, j) ("≥ j + 1 of v_0 … v_i") ↦ a literal of the target hole such that every mapped sinz local clause is RUP. The mapped sinz proof then follows by renaming. Bubble's and commander's clauses (V72) are upward Horn in their auxiliaries:

| encoding | clauses |
|---|---|
| bubble | a → mx, b → mx, a ∧ b → mn |
| commander | subset → c_j, (prev, c) → R |

So every auxiliary has a **least-model value**, a monotone function of the inputs.

**Two tests:**

1. **Function matching** (n = 20, 48; k = 2, 3).
   * Fingerprint every auxiliary by its least-model values on 800 seeded input vectors, all near the thresholds. Map a(i, j) to an auxiliary with the fingerprint of th(i, j).
   * Ties are broken towards the auxiliary directly implied by φ(a(i − 1, j)). Impossible counts (j > i) go to the target's forced-false variable (its final unit), and a(0, 0) goes to v_0.
   * A complete φ gives a lifted proof (AC7's recipe), checked by RUP against the target's local clauses plus v4's counter.
2. **Exact obstruction** (n = 20, every input of weight ≤ k enumerated).
   * On these inputs the least model is a model of the hole, so any clause the hole implies holds there.
   * For **every** RUP-only φ, the literal l = φ(a(i, k − 1)) must be true whenever th(i, k − 1) holds (the chain of upward sinz clauses) and false whenever v_{i+1} is true (sinz's at-most clause ¬v_{i+1} ∨ ¬a(i, k − 1)).
   * A position with no input or auxiliary meeting both conditions rules out every such map.

**Results files:** `run.jsonl` `df505d4f…`, `exact.jsonl` `6fda452e…`.

## Result

**Exact obstruction (n = 20, all inputs of weight ≤ k):**

| encoding | k | inputs enumerated | positions without any admissible literal |
|---|---|---|---|
| commander | 2 | 862 | **29 / 40** (first: i = 1, 2, 4, 5, 6, 8 …) |
| commander | 3 | 37,882 | **46 / 60** |
| bubble | 2 | 862 | 0 / 40 |
| bubble | 3 | 37,882 | 0 / 60 |

**Function matching and transport:**

| encoding | k | n | sinz auxiliaries matched | transported proof | claimed at k − 1 / k + 1 |
|---|---|---|---|---|---|
| bubble | 2 | 20 | 80 / 80 | **checks** (320 lines, 15 ms) | rejected / rejected |
| bubble | 2 | 48 | 192 / 192 | **checks** (768 lines, 81 ms) | rejected / rejected |
| bubble | 3 | 20 | 180 / 180 | fails at mapped (¬v ∨ ¬a ∨ a′) = [−41, −1402, 1522], which the bubble hole does **not** imply (countermodel by CDCL) | rejected / rejected |
| bubble | 3 | 48 | 432 / 432 | fails at mapped [−145, −7394], not implied | rejected / rejected |
| commander | 2 / 3 | 20 / 48 | 22 / 80 … 109 / 432 | none (no function match: commander counts within groups of k + 2 and across group boundaries, so prefix counts inside a group have no variable) | — |

## Reading

* **Commander: the claim holds.** No RUP-only substitution map from sinz exists at n = 20 for k = 2, 3. The obstruction is a necessary condition violated at most positions, shown by exhaustive enumeration. Function matching shows the same pattern at n = 48. Transporting a sinz proof to commander needs auxiliaries that commander lacks: extension variables (AD3's route) or a group-level skeleton.
* **Bubble: partly.**
  * Every sinz prefix count is computed by some bubble auxiliary, and the exact necessary condition never fails.
  * At k = 2 the tie-broken map gives checked proofs at n = 20 and 48.
  * At k = 3 the chosen auxiliaries are related only through the least model. Bubble auxiliaries carry upward implications only, so one can be true without its inputs, and the mapped ternary clause is not implied.
  * A different choice among equal-function auxiliaries may exist. A per-clause greedy search against the local clauses alone found none, but it ignores the earlier mapped lines that the proof may use, so it is too strict to settle the question.
  * k = 3 is therefore **open**: no obstruction found, and no map found.
* **Capacity changes** were rejected wherever a lifted proof existed: 8 / 8 for bubble, including the failing maps.

## Files

* Code: `experiments/claude_ad11_counter_maps.py` (grid; `exact` for the obstruction)
* Results: `experiments/results/ad11-counter-maps/run.jsonl`, `exact.jsonl`
