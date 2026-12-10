# W112: linear solver-free adder certificates for k = 1–3

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W112 (measured alternative to W92).

## Question

W92 builds adder certificates without any solver, but they grow as about m log m. At k = 3, n = 128 that is 40,962 lines and 13.8 s to verify, the most expensive solver-free family in W109's table.

* W92 needs only a constant number of node lemmas, L(N, v, u) = (¬R_N[v] ∨ S_N ≠ u).
* But each lemma is closed by branching over **all** bits of both children, so its cost grows with the node's bit width.

Can a solver-free construction be linear?

## Construction

Let t = bit_length(k). Each line is checked by the verifier's RUP engine as it is emitted (W92's `Emitter`); no solver is called.

1. **Zero units (top-down).**
   * The comparator bounds the root sum by k. Every node's sum is at most the root's, so every node's bits at positions ≥ t are 0.
   * These zeros are emitted as unit lines:
     * the root's high bits, from the comparator chain;
     * then, in each node from the top position down to t, the gate inputs (¬a_i), (¬b_i), (¬cin_i).
   * Each unit is RUP once the gate's sum bit and carry-out are 0. (If a_i = 1, the majority / AND clauses force the other inputs to 0, and then the XOR forces s_i = 1.)
   * This extends W87's k = 1 step to any k.
   * Lines: O(Σ node widths) = **O(m)** for a balanced tree.
2. **Low-bit value lemmas (bottom-up).**
   * The lemma is L'(N, v, u) = (¬R_N[v] ∨ S_N[:t] ≠ u) for u < v ≤ k + 1. Here u ≤ k < 2^t, so the low t bits are enough.
   * Lemmas are emitted by W92's emitter, branching on the children's **low t bits only**.
   * With the high bits already 0, those bits fix both children's values, and the carry into position t is 0.
   * Unit propagation then either refutes S_N[:t] = u, or meets R_N's split clause through the children's lemmas.
   * So each lemma costs a constant number of lines.
3. **Empty clause.** It follows by branching on the root's low t bits.

## Result (weak PHP(kn + 1, n), adder at-most-k (V72); one hole's proof, the others `ref`; standalone verifier, unchanged)

| k | n | m | lines (W112) | zero units | W92 lines | W89 lines (gadget CDCL) | verified | verify CPU W112 / W92 | build CPU |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 8 | 9 | 73 | 22 | 107 | 66 | yes | 0.006 / 0.009 s | 0.00 s |
| 1 | 32 | 33 | 313 | 94 | 667 | 314 | yes | 0.12 / 0.16 s | 0.01 s |
| 1 | 128 | 129 | 1,273 | 382 | 3,531 | — | yes | 2.4 / 2.9 s | 0.05 s |
| 2 | 8 | 17 | 285 | 22 | 513 | 257 | yes | 0.02 / 0.03 s | 0.01 s |
| 2 | 32 | 65 | 1,197 | 94 | 2,993 | 1,175 | yes | 0.28 / 0.41 s | 0.04 s |
| 2 | 64 | 129 | 2,413 | 190 | 6,845 | 2,419 | yes | 1.2 / 1.7 s | 0.10 s |
| 2 | 128 | 257 | 4,845 | 382 | 15,337 | — | yes | 5.6 / 7.1 s | 0.24 s |
| 3 | 8 | 25 | 557 | 37 | 1,282 | 688 | yes | 0.03 / 0.07 s | 0.02 s |
| 3 | 32 | 97 | 2,353 | 177 | 7,682 | 3,192 | yes | 0.47 / 0.88 s | 0.09 s |
| 3 | 64 | 193 | 4,751 | 367 | 17,922 | 6,584 | yes | 2.1 / 3.4 s | 0.26 s |
| 3 | 128 | 385 | **9,549** | 749 | 40,962 | — | yes | **9.6 / 13.8 s** | 0.45 s |

The full table (all 15 configurations, all verified) is in `run.json`.

* **Linear growth.** Lines double with n, at about **9.9 / 18.9 / 24.8 lines per literal** for k = 1 / 2 / 3. That is 1.5–4.3× fewer than W92 (2.6–4.3× at n = 128). At k ≥ 2 it matches or beats W89's gadget CDCL (W89 used about 34 lines per literal at k = 3), and W112 calls no solver.
* **Verify CPU improves only 1.2–2.3×.** At n = 128 the verifier's cost is dominated by the instance itself, not the proof lines: 257–385 holes, each with its own tree counter, and a hole problem with about m log m gate clauses for unit propagation. k = 3, n = 128 is still close to the cold protocol's 10 s.
* **Build CPU** is at most 0.45 s, against W92's 6.1 s at k = 3, n = 128.
* **Why it works.** At-most-k bounds every subtree, so all high-order adder bits are globally 0 and can be fixed by units. That reduces the adder to a t-bit adder, where t = ⌈log2(k + 1)⌉. W87 used this only for k = 1.

## Consequences

* **W109's adder row** can be updated to "linear, solver-free, k = 1–3", which closes its open item ("a linear explicit derivation like W87 for k = 1 is not written").
* **Reuse in W116:** the same zero-unit prefix applies to any tree-shaped binary counter whose root is bounded by a comparator.

## Files

* Code: `experiments/claude_w112_adder_linear.py` (run with the scratchpad venv's Python)
* Result: `experiments/results/w112-adder-linear/run.json`
