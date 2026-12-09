# W12: negative control on clause order in hole recovery

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W12.

* **Code:** [`experiments/claude_w12_shuffle_control.py`](../../experiments/claude_w12_shuffle_control.py).
* **Output:** [`run.json`](../../experiments/results/w12-shuffle-control/run.json).
* **Replay:** `python3 -m experiments.claude_w12_shuffle_control`.

## Setup

* **Premise under test (W5's weakest):** V74's hole recovery does not
  depend on clause order.
* **Inputs:** 75 V62 / V72 UNSAT weak-PHP originals with n ≤ 32.
* **Presentations:** each original plus 10 random clause shuffles (seeds
  0–9), 825 runs in all.
* **Arm:** V81's capacity step alone, 10 CPU s each.

## Results (0 wrong)

* **The premise is false.**
  * Wherever the original is decided, the shuffles are either all decided
    or all lost. Never a mix.
  * The shuffles are **5–10× slower** than the original. Examples: Sinz
    k = 3, n = 32 takes 0.30 s against 7.2–7.8 s; bubble k = 4, n = 16
    takes 0.31 s against 4.7–4.8 s.
  * **18 of the 73 originals that are decided** become **0 of 10 decided** on
    every shuffle. These are the larger sizes: n = 32 for most encodings,
    n = 16 for subset k = 2, adder k ≥ 3 and commander k = 4, and n = 8
    for subset k = 3.
* **The 10 shuffles agree with each other.** CPU spread is ≤ 15 %, and every
  shuffle sees one hole set, which differs from the original's
  (`distinct_hole_sets = 2` everywhere).

## The order-dependent step

The order dependence is in V74's **reuse of isomorphic holes**, not in
hole recognition. This was verified on Sinz, totalizer and subset with
k = 2, n = 8.

* V74 proves one capacity per canonical class and lets isomorphic holes
  cite it (`ref`).
* The class key, `V66.canon(vs, local)`, numbers auxiliary variables by
  **first occurrence in the local clause list**, which follows the input
  order.
* **Original:** all 8 hole components have one key, so 1 proof is reused.
* **Any shuffle:** 8 distinct keys, so 8 proofs. This accounts for the
  5–10× cost.

## Attempted fix

Sorting `local` by an order-invariant key restores one class for the
subset encoding:

* key: (length, sorted hole positions and signs);
* subset encoding: 8 keys → 1.

It does **not** work for Sinz or totalizer (8 → 8). Their clauses over
auxiliary variables alone tie, so a real fix needs colour refinement of
the auxiliary variables. That is W13.

The standalone verifier's `ref` rule uses the same "first occurrence in
local" numbering. An emitter that lists `local` in the refined canonical
order therefore needs **no verifier change**.
