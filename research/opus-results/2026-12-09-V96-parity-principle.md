# V96: the parity principle and an exactly-one parity certificate (new CNF class)

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V96.

* **Code:** [`experiments/claude_v96_parity_principle.py`](../../experiments/claude_v96_parity_principle.py).
* **Output:** [`run.json`](../../experiments/results/claude-v96-parity-principle/run.json).
* **Replay:** `python3 -m experiments.claude_v96_parity_principle`, about
  25 min. That includes loading V38's controls.
* **Standalone verifier:** the `eo_xor` kind ([V97](2026-12-09-V97-eo-xor-verifier.md)).

## Class

The **parity principle** asks for a perfect matching on an odd number of
vertices. Each vertex has an exactly-one constraint over its incident edges:
an at-least-one clause plus pairwise exclusions. The formula is
unsatisfiable and known to be hard for resolution. None of the dispatch's
certificate kinds applies:

* GF(2) finds no XORs;
* counting and Hall find no deficient set, because every vertex can be
  matched on its own.

## Certificate (`eo_xor`)

1. Each exactly-one group implies XOR(group) = 1. A negated literal moves
   into the right-hand side, so the certificate does not depend on signs.
2. Every edge lies in two vertex groups, so summing all groups gives
   0 = (number of vertices) mod 2, which is 1.

**Search.** Detect all exactly-one groups, then solve with V40's Gaussian
elimination.

**Check.** Every group must be present in the source, with all its
exclusions, and the equations must sum to 0 = 1.

## Results (10 CPU s each; 0 wrong)

| family (UNSAT) | eo_xor | V67's dispatch | V89 CDCL |
|---|---|---|---|
| K_m, m = 5–21 odd (9) | **9** (≤ 0.009 s) | 4 (m ≤ 11; 5.7 s at m = 11) | 4 |
| random 4-regular, m = 21–161 odd (4) | **4** | 2 | 2 |
| random 6-regular, m = 21–161 odd (4) | **4** (≤ 0.01 s) | 0 | 0 |
| renamed copies of the above (17) | **17** | 7 | 7 |

* **SAT controls** (K_m, m = 6–22 even, and renamed copies): **0 / 18
  certified**. CDCL finds every model.
* **V38's 2,178 controls:** 0 decided, at most 0.12 s each, so the step is
  cheap to run in the dispatch.
* **CDCL fails from K_13 and on every 6-regular instance.** The
  certificate's size is linear (m groups), and it is found and checked in
  milliseconds.

## Use

This is the second new CNF class after the ordering principle
([V95](2026-12-09-V95-ordering-proofs.md)). Its certificate kind is
sign-invariant by construction, verified standalone (V97), and cheap
enough on non-matching inputs to sit in a dispatch. It is a candidate step
for V85. Robustness against other at-most-one encodings and other odd
exact covers is the held-out test **V98**.
