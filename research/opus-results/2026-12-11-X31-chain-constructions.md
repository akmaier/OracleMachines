# X31: linear constructions for X21's encoded-PHP residual at k ≥ 3

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X31 (growing-family bound).

## The gap

* X21 left **10** encoded weak-PHP UNSAT sources open: V72 bubble 3_64, 4_32, 4_64; commander 3_64, 4_32, 4_64; order 3_64, 4_16, 4_32, 4_64.
* X21 had mapped these families to W78's generic UP-k-exclusive proof, which predicts 0.6 M – 175 M lines.

## Constructions

* **Bubble: W44** (lemma family L(i, l) on the exact structural wire map).
  * W44's `certificate` asserts V72's bytes, so it **already existed**. X21's mapping missed it.
* **Commander: W70** (solver-free decision lists).
  * Also asserts V72's bytes. It **already existed** and X21 missed it.
* **Order: new.** V72's order encoding is a two-directional unary prefix counter: s_i[j] ⟺ at least j + 1 of x_0 … x_i are true.
  * This is the same meaning and indexing as the verifier's sequential counter t[i][j] (`verify_certificate.at_least`).
  * **Lemmas** (k + 1)·m, in order of i:
    * L(i, j) = (¬t[i][j] ∨ s_i[j]), for j = 0 … k;
    * then the empty clause.
  * **Each L(i, j) is RUP from the earlier lemmas.** Assume t[i][j] and ¬s_i[j].
    1. The encoding's upward clause (¬s_{i−1}[j] ∨ s_i[j]) gives ¬s_{i−1}[j].
    2. L(i − 1, j) then gives ¬t[i − 1][j].
    3. The counter clauses (¬t[i][j] ∨ t[i−1][j] ∨ x_i) and (¬t[i][j] ∨ t[i−1][j] ∨ t[i−1][j−1]) force x_i and t[i − 1][j − 1].
    4. L(i − 1, j − 1) gives s_{i−1}[j−1].
    5. The upward clause (¬x_i ∨ ¬s_{i−1}[j−1] ∨ s_i[j]) forces s_i[j], a contradiction.
  * **Boundary cases** use the same clauses with the missing literals omitted: i = 0, j = 0, and "≥ 1" being just x_i.
  * **Final clause.** The verifier's unit t[m−1][k], L(m − 1, k) and the encoding's unit ¬s_{m−1}[k] conflict.
  * **Size.** Exactly **(k + 1)·m + 1 lines**, with no branching. The proof is emitted by W92's emitter, which verifies each line as RUP while emitting it.

## Result (`python3 -m experiments.claude_x31_chain_constructions W6DIR`; standalone verifier, unchanged)

**X21's residual, on the W6 sources' exact bytes:**

| source | construction | proof lines (one hole) | build + verify CPU | W78 predicted |
|---|---|---|---|---|
| bubble_3_64 | W44 | 1,344 | 0.17 + 0.93 s | 1.16 M |
| bubble_4_32 | W44 | 1,400 | 0.06 + 0.41 s | 10.7 M |
| bubble_4_64 | W44 | 2,808 | 0.31 + 1.64 s | 175 M |
| commander_3_64 | W70 | 1,229 | 0.22 + 0.93 s | 1.16 M |
| commander_4_32 | W70 | 1,697 | 0.10 + 0.79 s | 10.7 M |
| commander_4_64 | W70 | 3,409 | 0.44 + 2.65 s | 175 M |
| order_3_64 | new | 773 | 0.31 + 1.18 s | 1.16 M |
| order_4_16 | new | 326 | 0.05 + 0.11 s | 0.64 M |
| order_4_32 | new | 646 | 0.15 + 0.46 s | 10.7 M |
| order_4_64 | new | 1,286 | 0.53 + 2.16 s | 175 M |

* **10 / 10 have byte-identical generator output and are verified, all within 10 s (at most 3.1 s).**

**Order scaling** (generator bytes, all verified): k = 2, 3, 4 with n = 16, 32, 64 gives 100 … 1,286 lines. That is exactly (k + 1)·m + 1, i.e. **3.0 / 4.0 / 5.0 lines per leaf**, and at most 2.1 s to verify.

## Consequences

* **X21's constructive gap is closed.**
  * Of the 81 sources open under one clock, **46** are now certified by explicit constructions on identical bytes: X21's 36 plus these 10, with 43 of them within 10 s.
  * This raises X21's alias-guided upper bound from about 3,448 to about **3,458** (still assuming recognition, X32).
* **Lesson for X21's harness.** Constructions should be looked up by generator (V72 bubble → W44, V72 commander → W70), not by encoding class. X21's row and doc stand as measured, and this doc records the correction.
* **Order is the cleanest case of W97's alignment principle:** encoding registers equal to the verifier's counter registers give a linear, branching-free proof.

## Files

* Code: `experiments/claude_x31_chain_constructions.py`
* Result: `experiments/results/x31-chain-constructions/run.json`
