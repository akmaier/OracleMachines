# X132: against the sequential counter, chain-split adder trees certify (8 / 8) and quarter-split trees fail exactly where predicted

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X132 (growing-family bound, after X5 / X117).

## Setup (`experiments/claude_x132_skewed_sequential.py`; X5's generator and the verifier unchanged)

* **Trees.** X5's chain- and quarter-split adder trees use full-width sums, with no trimming, so X117's bound clauses are not needed. They are certified against the **sequential** counter, whose registers T(i, v) = "at least v + 1 among x₀ … x_i" are prefix sums. Each line is RUP-checked as W92's Emitter emits it.
* **Step 1:** X5's zero units, unchanged.
* **Step 2:** value lemmas (¬T(hi − 1, v − 1) ∨ low_N ≠ u) for u < v ≤ k + 1. They are emitted at every encoding node whose range is a prefix [0, hi), with trees over both children's low bits.
* **Step 3:** the empty clause on the root's low bits.
* **Certificates:** oracle-cert-4, sequential counter, hole 0's proof plus refs, checked by `verify_certificate_v4`.
* **Prediction, recorded in the committed module (`X132: in progress`) before running.** Chain-split trees (every node a prefix) certify. Quarter-split trees fail at the first prefix node whose right child is not a leaf: the sequential counter steps one leaf at a time, and a multi-leaf right subtree's output fixes only its sum.
* **Run:**
  * **command:** `python3 -m experiments.claude_x132_skewed_sequential`;
  * **base:** `bf929754`;
  * load about 20.
* **Results file:** `run.json` sha256 `34c405a4…`.

## Result: the prediction holds on all 14 instances

| split | k | n | m | zero units | prefix nodes / lemmas | lines | outcome |
|---|---|---|---|---|---|---|---|
| chain | 2 | 8 / 16 / 32 / 64 | 17–129 | 225 – 16,129 | 16–128 / 96–768 | 500 / 1,524 / 5,108 / 18,420 | **verified** (v4 0.06 – 39.7 s) |
| chain | 3 | 8 / 16 / 32 / 64 | 25–193 | 529 – 36,481 | 24–192 / 240–1,920 | 1,212 / 3,612 / 11,868 / 42,204 | **verified** (v4 0.15 – 93.6 s) |
| quarter | 2 | 8 / 16 / 32 | 17–65 | 69–363 | 1–2 / 0–6 | — | fails at node 0–4 / 0–8 / 0–4 (right child of 3 / 6 / 3 leaves) |
| quarter | 3 | 8 / 16 / 32 | 25–97 | 122–564 | 1 / 0 | — | fails at node 0–6 / 0–3 / 0–6 (right child of 5 / 2 / 5 leaves) |

* **Chain-split trees certify with line counts identical to W117's width-complete chain.** It is the same encoding: a left-deep tree is that chain.
  * The zero units, (m − 1)², dominate, because full-width chains are themselves quadratic.
  * The value lemmas are linear: (k + 1)(k + 2)/2 · (m − 1).
* **Quarter-split trees fail at the first prefix node with a multi-leaf right child,** with "branch not closed by UP" on v = 1, u = 0.
  * The counter register T(hi − 1, 0) and the left child's value do not determine the right subtree's leaves.
  * RUP cannot introduce the intermediate prefix sums the sequential counter would need.

## Consequence

* **Which counter certifies a tree is decided by alignment.** The verifier's counter certifies a tree encoding exactly when the encoding's nodes are the counter's nodes:
  * balanced trees ↔ the tree counter (W112);
  * left-deep chains ↔ the sequential counter (W117, here);
  * quarter splits ↔ neither, as X5 found against the tree counter and this run confirms against the sequential one.
* **What would certify quarter splits.** Either W115's hybrid (lemmas over the encoding's maximal nodes inside each counter node, found by solving), or a verifier counter built over a certificate-supplied tree. The second would be a new verifier version, like X111's column counter. Pure RUP over the existing counters cannot.

## Files

* Code: `experiments/claude_x132_skewed_sequential.py`
* Results: `experiments/results/x132-skewed-sequential/run.json`
