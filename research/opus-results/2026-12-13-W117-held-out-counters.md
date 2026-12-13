# W117: the zero-unit prefix holds on width-complete counters (chain, carry-save) and fails on width-trimmed adders

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task W117 (held-out test, after W112 / X5).

## Held-out counters (`experiments/claude_w117_held_out_counters.py`)

* **Gate style and constraint.** All counters use W87's gate style (xor2 / and2 half adders, xor3 / maj full adders) with V72's comparator on the root bits (at most k). Each is built into weak PHP(kn + 1, n) for k = 1, 2, 3 and n = 8, 16, 32, 64.
* **chain:** a left-deep adder chain, acc_j = acc_{j−1} + x_j. This is the unbalanced extreme of X5's skewed trees. It comes in two widths:
  * **width-complete:** every final carry is carried upward, so acc_j has j bits. This was the first run, `run-untrimmed.json`; its holes grow quadratically.
  * **width-trimmed:** acc_j is kept to bit_length(j) bits. The dropped top carry stays defined by its gate but feeds nothing. This is `run.json`.
* **csa:** a carry-save counter that reduces the hole's bits column by column with 3:2 full adders, and a half adder when two bits remain, until one bit per weight is left.

## Steps

All lines are checked by the verifier's RUP engine as they are emitted (W92's Emitter).

1. **Zero units.** Every live bit (a gate input or a root bit) of weight ≥ t = bit_length(k), newest first, as a unit (¬x).
   * The reason they are zero: in a weight-preserving counter, a live bit of weight ≥ t would push the total above k.
   * The derivation runs top-down. It needs each gate's sum **and** carry-out to be known zero, so that its inputs follow by unit propagation.
2. **Value lemmas** on the low t bits, where a verifier counter aligns with the counter's partial sums:
   * **chain:** the verifier's sequential counter `at_least` has registers t[i][v − 1] = "at least v among x₀ … x_i", which is exactly the chain's prefix sum acc_{i+1}. Lemmas are (¬t[i][v − 1] ∨ acc_{i+1}[:t] ≠ u) for u < v ≤ k + 1, followed by the empty clause on the root's low bits.
   * **csa:** no subterm is a prefix or a balanced half of the hole's literals, so neither verifier counter aligns. The step is reported as not applicable.

* **Certificates:** oracle-cert-4 with the sequential counter, hole 0's proof, other holes as refs, checked by `verify_certificate_v4`.
* **Comparators on the same hole problem** (local clauses plus the sequential counter):
  * W78's generic proof (W92 needs a balanced root and does not apply);
  * V89 CDCL.
* **Run:**
  * **command:** `python3 -m experiments.claude_w117_held_out_counters`;
  * **base:** `db85efc4`;
  * load about 20, a few minutes per run.
* **Results files:**
  * `run.json` sha256 `da1fd4b4…b6ca`;
  * `run-untrimmed.json` sha256 `a3c02386…48fa`.

## Result: 0 rejected certificates

| counter | step 1 (zero units) | step 2 (value lemmas) | certificates |
|---|---|---|---|
| chain, width-complete | **holds**: (m − 1)² units, 64 … 36,481 | **holds** (sequential counter aligns) | **12 / 12 verified** |
| chain, width-trimmed | **fails at the first high bit** (e.g. ¬x₉₈ at k = 1, n = 8: "branch not closed by UP") | not reached | 0 / 12 |
| carry-save | **holds**: 10 … 140 units, linear in m | not applicable (no aligned counter) | — |

**Width-complete chain:**

| k, n | m | hole clauses | proof lines (units) | v4 verify | CDCL lines on the hole | W78 |
|---|---|---|---|---|---|---|
| 1, 8 / 16 / 32 / 64 | 9 / 17 / 33 / 65 | 260 – 14,624 | 133 / 397 / 1,309 / 4,669 (64 / 256 / 1,024 / 4,096) | 0.01 – 9.2 s | 58 / 159 / 465 / — | not RUP |
| 2, 8 / 16 / 32 / 64 | 17 – 129 | 968 – 57,920 | 500 / 1,524 / 5,108 / 18,420 | 0.08 – 39 s | 237 / 720 / 2,146 / — | not RUP |
| 3, 8 / 16 / 32 / 64 | 25 – 193 | 2,123 – 129,887 | 1,212 / 3,612 / 11,868 / 42,204 | 0.14 – 93 s | 810 / 2,004 / 5,347 / — | not RUP |

**Carry-save, for comparison** (hole clauses 87 – 2,631):
* CDCL proves the hole problem at n ≤ 32 in 34 – 1,983 lines;
* W78's generic proof is not RUP.

## What the held-out test shows

* **Step 1 is not a property of at-most-k alone; it needs the encoding to keep every carry.**
  * On width-complete counters, chain and carry-save, every high bit is derived zero top-down.
  * On the width-trimmed chain, the dropped top carry is semantically zero (overflow is impossible) but feeds nothing. So the gate below it has only its sum known zero, and a zero xor allows both inputs to be 1.
  * The zero-unit prefix therefore stops at the first trimmed position. That is the failing step.
* **Step 2 aligns exactly where a verifier counter matches the encoding's partial sums.** The chain matches the sequential counter (12 / 12 verified). The carry-save network matches neither the sequential nor the balanced counter, so no value lemma exists without a verifier counter built over the network's own columns, which would be a new verifier version.
* **Lines vs n.**
  * The width-complete chain's proof is dominated by its (m − 1)² zero units, because the encoding itself is quadratic. It exceeds CDCL's hole proof by 2–3× (e.g. 1,309 vs 465 lines at k = 1, n = 32; 11,868 vs 5,347 at k = 3, n = 32), and v4 verification reaches 39–93 s at n = 64.
  * The certificate exists and is solver-free, but it is not the linear bound W112 gave for balanced adders.
* **W78's generic proof is not RUP on any of these counters.** Adders are not UP-k-exclusive, so the comparator does not apply, as W78's own scope states.

## Files

* Code: `experiments/claude_w117_held_out_counters.py`
* Results: `experiments/results/w117-held-out-counters/run.json` (trimmed chain, carry-save) and `run-untrimmed.json` (width-complete chain, carry-save)
