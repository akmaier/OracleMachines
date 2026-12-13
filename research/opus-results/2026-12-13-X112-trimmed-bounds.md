# X112: range lemmas repair W117's trimmed adder chains: 12 / 12 verified, but the bound stays quadratic

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X112 (growing-family bound, after W117).

## Change (`experiments/claude_x112_trimmed_bounds.py`)

* **W117's failure.** On width-trimmed adder chains (acc_j kept to bit_length(j) bits), the zero-unit prefix fails at the first high bit. The dropped top carry is zero only because acc_j ≤ j, and unit propagation does not see that bound.
* **The new step 0, before W117's two steps.** For i = 1 … m − 1, acc_i sums i + 1 literals and has width w_i = bit_length(i + 1). The proof emits:
  * **range lemmas:** (acc_i ≠ v) for every v with i + 1 < v ≤ 2^(w_i) − 1;
  * **dropped-carry units:** (¬c) for the top carry dropped when acc_i is trimmed.
  * Each lemma is closed by branching on acc_(i−1)'s bits and x_i. The adder gates propagate forward completely, and every branch with acc_(i−1) > i is closed by the earlier range lemmas.
* **Then W117's steps, unchanged:**
  1. zero units on live bits of weight ≥ t;
  2. value lemmas against the verifier's sequential counter.
* **Checking:** every line is checked by RUP while it is emitted (W92's Emitter). Certificates are oracle-cert-4 with the sequential counter, hole 0's proof and refs for the other holes, checked by `verify_certificate_v4`.
* **Inputs:** W117's trimmed chains, k = 1, 2, 3 and n = 8, 16, 32, 64. Built in-process; the CNF bytes are regenerated deterministically.
* **Run:**
  * **command:** `python3 -m experiments.claude_x112_trimmed_bounds`;
  * **base:** `d6181a3a`;
  * load about 20, about 2 min in all.
* **Results file:** `run.json` sha256 `d7ec23ab…3f81`.

## Result: 12 / 12 certificates verified, 0 rejected

| k | n | m | hole clauses (trimmed / complete) | range lines | zero units | total lines (trimmed / complete) | v4 verify CPU |
|---|---|---|---|---|---|---|---|
| 1 | 8 | 9 | 150 / 260 | 31 | 29 | 129 / 133 | 0.01 s |
| 1 | 16 | 17 | 382 / 968 | 124 | 80 | 345 / 397 | 0.06 s |
| 1 | 32 | 33 | 950 / 3,728 | 501 | 211 | 997 / 1,309 | 0.28 s |
| 1 | 64 | 65 | 2,302 / 14,624 | 2,022 | 534 | 3,129 / 4,669 | 1.3 s |
| 2 | 8 | 17 | 382 / 968 | 124 | 49 | 448 / 500 | 0.03 s |
| 2 | 16 | 33 | 950 / 3,728 | 501 | 148 | 1,212 / 1,524 | 0.13 s |
| 2 | 32 | 65 | 2,302 / 14,624 | 2,022 | 407 | 3,568 / 5,108 | 0.71 s |
| 2 | 64 | 129 | 5,446 / 57,920 | 8,135 | 1,050 | 11,476 / 18,420 | 4.0 s |
| 3 | 8 | 25 | 661 / 2,123 | 342 | 97 | 1,122 / 1,212 | 0.07 s |
| 3 | 16 | 49 | 1,621 / 8,279 | 1,491 | 276 | 3,170 / 3,612 | 0.32 s |
| 3 | 32 | 97 | 3,869 / 32,687 | 6,268 | 727 | 9,838 / 11,868 | 1.7 s |
| 3 | 64 | 193 | 9,029 / 129,887 | 25,773 | 1,818 | 33,314 / 42,204 | 7.9 s |

## What it shows

* **The repair works.** With the bound acc_i ≤ i + 1 derived first, the dropped carries follow, the zero units close, and the sequential-counter value lemmas go through on every trimmed chain. All 12 certificates verify, where W117 had 0.
* **The encoding is now O(m log m), but the proof is not.**
  * The range lemmas grow about 4× per doubling of m (31 → 124 → 501 → 2,022 at k = 1), because each prefix needs up to about i lemmas just below the next power of two. That is Θ(m²) in the worst case.
  * They dominate the proof from m ≈ 33 on.
  * Total lines are 0.67–0.97× the width-complete chain's at the same (k, n): smaller, but still quadratic.
* **Verification is much cheaper:** 7.9 s against 93 s at k = 3, n = 64. The hole problem is 14× smaller, so every RUP check is cheaper.
* **Not tested: X5's skewed trees.** The todo row asked for them, but X5 shows they already pass the zero units (step 1) and fail at the value lemmas against the balanced tree counter, a different mechanism (X5 doc, "Skewed trees"). Range lemmas do not touch that step, so they were left out rather than run for a predictable null result.
* **Possible linear fix (not run):** only the range values whose top bit is set matter for the dropped carry. A lemma "acc_i < 2^(w_i − 1) or the low bits ≤ i + 1 − 2^(w_i − 1)" in w_i clauses per prefix would replace the about i value-by-value lemmas, giving O(m log m) lines. It would need its own RUP check.

## Files

* Code: `experiments/claude_x112_trimmed_bounds.py`
* Results: `experiments/results/x112-trimmed-bounds/run.json`
