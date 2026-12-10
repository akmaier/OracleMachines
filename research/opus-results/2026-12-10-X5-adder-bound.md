# X5: where a single reusable adder proof applies (an explicit bound for W112)

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task X5.

## Setting and assumptions

* **Instance:** weak PHP(kn + 1, n) under V72's adder at-most-k. Each hole has m = kn + 1 summands.
* **Encoding:** W87's ripple-carry adder tree (gates xor3 / maj, xor2 / and2, wires) and W89's comparator.
* **Verifier:** the `tree` counter at c = k + 1. Its registers R_N[v] for v ≤ min(size_N, k + 1) sit on the **balanced** split (left = ⌊size / 2⌋).
* **Notation:** t = bit_length(k), w_N = the bit width of N's sum.
* **Proof shape:** W112's proof for one hole; the other n − 1 holes carry `ref` to it.
* **Assumptions:**
  * the encoding tree equals the verifier's balanced tree;
  * k is fixed while m grows;
  * the root comparator forbids exactly the values > k.

## Bound

Lines for one hole, part by part.

1. **Zero units: U ≤ (w_root − t) + 3·Σ_N #{non-wire gates of N at positions ≥ t} = O(Σ_N w_N) = O(m)** for a balanced tree.
   * Every node's sum is ≤ the root's ≤ k, so its bits at positions ≥ t are 0.
   * The root's units follow from the comparator chain, top bit first.
   * In N, from the top position down to t: with s_i = 0 and the carry-out 0 (a unit already), a_i = 1 forces b_i = c_i = 0 through maj / and2, and then s_i = 1 through xor. So (¬a_i), (¬b_i), (¬cin_i) are each RUP.
2. **Value lemmas: ≤ #targets × (2^(t+1) − 1), with #targets = Σ_N Σ_{v=1}^{|R_N|} min(v, 2^min(t, w_N)) ≤ (m − 1)·(k + 1)(k + 2) / 2.**
   * Each target is L'(N, v, u) = (¬R_N[v] ∨ S_N[:t] ≠ u).
   * **Claim:** branching on the low t bits of **one** child A closes every branch by unit propagation, so the resolution tree has at most 2^(t+1) − 1 lines.
   * **Argument:**
     * Assume the negation: R_N[v], S_N[:t] = u, and A's low bits = a.
     * All high bits of A, B and S_N are 0 (step 1). The ripple gates then fix B's low bits by UP, position by position: b_i is the XOR of s_i, a_i and c_i, and c_{i+1} follows by maj / and2.
     * The carry into position t is forced.
     * **If a ≤ u:** B = u − a < v − a. Then the verifier clause (¬R_N[v] ∨ A[a + 1] ∨ B[v − a]) is falsified by the children's lemmas L'(A, a + 1, a) and L'(B, v − a, u − a). A literal is absent where that register does not exist.
     * **If a > u:** the subtraction borrows, so the carry into t is 1 while a_t = b_t = 0. This forces s_t = 1 against the unit ¬s_t.
3. **Final: ≤ 2^(t+1) − 1 lines.** It branches on the root's low t bits; the comparator excludes values in (k, 2^t).

**Total:** lines ≤ U + (m − 1)·(k + 1)(k + 2)/2·(2^(t+1) − 1) + 2^(t+1) − 1. Since 2^t ≤ 2k, this is **O(m) for fixed k and O(m·k³) in k**.

The certificate also contains n − 1 `ref` holes and n × (local clauses per hole) input clauses (137 at k = 1, n = 8, up to 8,835 at k = 3, n = 128 per hole). These are counted in `run.json` but are not proof lines.

## Traces (all verified by the standalone verifier, unchanged)

The table gives lines, then the trace-based bound (U_actual + #targets·(2^(t+1) − 1) + 2^(t+1) − 1), then the closed-form bound (with (m − 1)·T).

| k | t | n | m | lines | = W112 | units (≤ U) | targets | max lines per target | trace bound | closed bound | lines / m | verify CPU |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 128 | 129 | 1,273 | yes | 382 (389) | 384 | 3 | 1,537 | 1,544 | 9.9 | 2.5 s |
| 2 | 2 | 128 | 257 | 4,845 | yes | 382 (389) | 1,152 | 7 | 8,453 | 11,148 | 18.9 | 5.6 s |
| 3 | 2 | 128 | 385 | 9,549 | yes | 749 (749) | 2,429 | 7 | 17,759 | 27,636 | 24.8 | 9.7 s |
| **4** | 3 | 64 | 257 | 12,821 | fresh | 190 (196) | 1,980 | 15 | 29,905 | 57,811 | 49.9 | 2.9 s |
| **5** | 3 | 64 | 321 | 20,317 | fresh | 367 (367) | 3,063 | 15 | 46,327 | 101,182 | 63.3 | 4.4 s |

`run.json` has all 23 balanced cases: W112's 15 (k = 1–3, n = 8–128) and the fresh k = 4, 5 at n = 8–64.

* **All 23 balanced traces are within both bounds.** The 15 W112 configurations are reproduced line for line.
* **The maximum lines per target is exactly 2^(t+1) − 1** (3 / 7 / 15), as the argument predicts. The mean is lower (2.1–6.5), because branches close early.
* **Lines per summand converge in n:** 9.9 / 18.9 / 24.8 / 49.9 / 63.3 for k = 1–5. The jump from k = 3 to k = 4 is t going from 2 to 3: the per-target trees double, and so does the number of distinct u values.

## Skewed trees: the first failed inference

Two skewed encoding trees were tested, each with k = 2, 3 and n = 8, 16:

* **quarter:** the left child gets ⌊size / 4⌋;
* **chain:** left-deep, the left child gets size − 1.

The lemmas are attempted only at encoding nodes whose leaf range is a verifier node, as in W113.

| split | k | n | units (all derived) | coinciding nodes tried | first failure |
|---|---|---|---|---|---|
| quarter | 2 | 8 | 69 | 12 targets closed | node 0–4, v = 1, u = 0: branch not closed by UP |
| quarter | 3 | 16 | 269 | 42 | node 6–12, v = 1, u = 0 |
| chain | 2 | 16 | 961 | 3 | node 0–4, v = 1, u = 0 |
| chain | 3 | 8 | 529 | 0 | node 0–3, v = 1, u = 0 (first coinciding node) |

`run.json` has the remaining skewed cases.

* **Step 1 is independent of the tree shape.** The zero units are derived on every skewed tree. There are more of them (the chain's widths sum to Θ(m log m)), but all stay within U.
* **Step 2 breaks at the first node whose leaf range coincides with a verifier node but whose children do not.**
  * The verifier's R_N clauses split N into its balanced halves. The encoding's child sums are over different leaf sets.
  * So no lemma about the verifier's children is available, and UP cannot relate R_N to the encoding's children.
  * This is the same mechanism as W113 (modulo totalizer) and W91.

## Where the single reusable proof applies

* **It applies** exactly when every internal node of the encoding tree coincides with a node of the verifier's balanced tree, and the root comparator bounds the sum by k.
  * The proof is then O(m) lines for fixed k, with the explicit constant above.
  * One proof serves all n holes through `ref`.
* **It does not apply** to skewed trees with the current verifier. The fix would be a verifier counter built over the encoding's own tree (a new verifier file, as W109 notes), or W115's hybrid.

## Files

* Code: `experiments/claude_x5_adder_bound.py` (run with the scratchpad venv's Python; the run takes about 3 minutes of CPU)
* Result: `experiments/results/x5-adder-bound/run.json` (per-target line counts, bounds, failures)
