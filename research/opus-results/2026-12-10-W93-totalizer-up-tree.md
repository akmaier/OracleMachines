# W93: W90's totalizer certificates without solver calls

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W93.

* **Code:** [`experiments/claude_w93_totalizer_up_tree.py`](../../experiments/claude_w93_totalizer_up_tree.py)
* **Command:** `python3 -m experiments.claude_w93_totalizer_up_tree`
* **Output:** [`run.json`](../../experiments/results/w93-totalizer-up-tree/run.json)

## Method

The lemmas are W90's: M(N, v) = (¬R_N[v] ∨ r_N[v]), bottom-up, then the
empty clause.

Each lemma goes through W92's emitter:

* emit the lemma if unit propagation implies it;
* otherwise branch on the children's encoding registers r_A and r_B.

## Results

| k | n | **W93 lines** | W90 lines (gadget CDCL) | W43 lines (explicit, sequential counter) | build CPU | verify CPU |
|---|---|---|---|---|---|---|
| 2 | 8 | 41 | 41 | 98 | 0.00 s | 0.004 s |
| 2 | 64 | 321 | 321 | 798 | 0.02 s | 0.27 s |
| 2 | 128 | 641 | — | — | 0.03 s | 1.2 s |
| 3 | 8 | 72 | 72 | 184 | 0.00 s | 0.008 s |
| 3 | 64 | 576 | 576 | 1,500 | 0.04 s | 0.57 s |
| 3 | 128 | 1,152 | — | — | 0.08 s | 2.6 s |

`run.json` has n = 16 and 32 as well.

* **All 10 certificates verify** (k = 2, 3, n = 8–128).
* **The emitter never branched.** Every lemma M(N, v) is implied by unit
  propagation directly, so W93's lines equal W90's exactly. The proof is
  one lemma per node and register, and every line is RUP.
* **So the totalizer needs no search at all,** given the tree counter.
  W90's gadget CDCL was finding one-line proofs.
* **Size:** lines = number of (internal node, register) pairs, plus 1.
  That is ≈ (k + 1)(m − 1) at most, i.e. 5.0 lines per hole literal at
  k = 2 and 6.0 at k = 3, with build times under 0.1 s.

## Why unit propagation suffices

With R_N[v] true and r_N[v] false:

* the encoding's clauses (r_A[i] ∧ r_B[j] → r_N[i + j]) and the children's
  lemmas propagate backwards, giving ¬R_A[i] or ¬R_B[j] in each split;
* the verifier's clause (¬R_N[v] ∨ R_A[i + 1] ∨ R_B[j + 1]) then becomes
  falsified for the split that matches.

The two totalizers mirror each other clause for clause. That is the
structural reason the alignment found in W89 / W90 works so well here.
**This reading is consistent with the zero branches, but was not traced
line by line.**
