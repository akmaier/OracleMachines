# AF8 (claim holds to s = 9): A structural, search-free proof of table ≡ adder layer equivalence builds in ≤ 24 ms for every s ≤ 12, and the checker accepts it for every s (12 / 12). It is rejected on the wrong-transition layer at every s ≥ 2. Total time stays under 5 s up to s = 9 (1.58 s). The RUP check then dominates: 6.1 s at s = 10 and 124.9 s at s = 12, 2.3× faster than AE10's CDCL route but still exponential, because the proof needs 2^{s+2} lines over a table of 2^{s+1}·s clauses

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AF8.

## Proof (`experiments/claude_af8_layer_structural.py`, base `ee5fa107e`)

**Miter:** AE10's — the table layer T and the adder layer A over shared x_0 and c, outputs renamed apart, d_b ↔ o_T,b ⊕ o_A,b, and (d_1 ∨ … ∨ d_s).

* **Leaves.** For every v < 2^s and e ∈ {0, 1}: (¬[x_0 = v] ∨ ¬[c = e]). This is RUP:
  * with x_0 = v and c = e, the table's s clauses for (v, e) force o_T = v + 1 + e;
  * the adder's propagation forces o_A = v + 1 + e;
  * so every d_b is false, and (d_1 ∨ … ∨ d_s) conflicts.
* **Tree.** A prefix tree over the s + 1 input bits (c, then the x bits) resolves the leaves pairwise, down to the empty clause.

That gives 2^{s+1} leaves + 2^{s+1} − 1 internal lines, built directly with no solver. They are checked by check_rup on the miter, and the same lines are checked on the wrong layer's miter.

**Results file:** `run.json` `2d7abb58…`. Load ≈ 6.

## Result

| s | proof lines | build | check (equivalent) | total | wrong layer | AE10 (CDCL + check) |
|---|---|---|---|---|---|---|
| 1 | 7 | 0 | 0 | 0 | accepted (identical at s = 1) | 0.5 ms |
| 4 | 63 | 0 | 4 ms | 4 ms | rejected at its leaf | 9 ms |
| 6 | 255 | 0.2 ms | 39 ms | 39 ms | rejected | 65 ms |
| 8 | 1,023 | 0.8 ms | 0.42 s | 0.42 s | rejected | 0.75 s |
| **9** | 2,047 | 2 ms | 1.58 s | **1.58 s** | rejected | 3.2 s |
| 10 | 4,095 | 5 ms | 6.13 s | 6.13 s | rejected | 13.8 s |
| 11 | 8,191 | 9 ms | 27.7 s | 27.7 s | rejected | 64.1 s |
| 12 | 16,383 | 24 ms | 124.9 s | 124.9 s | rejected | 284.7 s |

* **Valid for every s:** 12 / 12 accepted.
* **The wrong layer is rejected for every s ≥ 2,** always at the altered transition's leaf (¬[x = 2^s − 1] ∨ ¬[c = 0]).

## Reading

* **Search is gone, but checking is not cheap.** Construction is trivial at every s. The RUP check grows about 4.5× per unit of s, because each of the 2^{s+2} lines propagates through a formula that itself doubles.
* **This is inherent to the explicit table, not to the proof method.** Any certificate referencing all of the table's 2^{s+1} transitions has at least that many lines. A uniform-cost test for adder layers would avoid the table entirely, comparing two adder layers or an adder with its specification symbolically.
* **Compared with AE10:** the same verdicts with no solver, and 2.0–2.3× less total CPU at s = 9–12.

## Files

* Code: `experiments/claude_af8_layer_structural.py`
* Results: `experiments/results/af8-layer-structural/run.json`
