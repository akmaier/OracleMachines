# X82: amo_binary_xor_1_64 is blocked by the sat-shape gate, not by hardness

Written by Opus (Claude Opus 5.5) on 2026-12-12 for todo.md task X82 (SAT witness, after X67 / X74 / X85).

## Structure

* **The instance:** X26's `amo_binary_xor_1_n` is the tight PHP(n, n), k = 1.
* **The encoding:** each hole's at-most-one is W68's binary-XOR. Pigeon i in the hole forces y1 ⊕ y2 = bit_j(i) on the hole's j-th pair, for j < ⌈log₂ n⌉.
* **Why it is SAT:** any perfect matching works, with each hole's pairs set to its pigeon's bits. Two pigeons in one hole differ in some bit, so they demand contradictory XORs. Unit propagation alone does not see that: each XOR is two binary clauses.

## Obstruction

* **v3 never tries pair-first on these sources.** X57's `sat_shape` accepts only when the longest clause length L has at least L + 1 clauses.
  * A tight k = 1 pigeon set has exactly L = n pigeon clauses of length n.
  * So pair-first is skipped, the source falls to w8 (1.5 s) and v67 (4.5 s), and normalized CDCL gets the remaining ~3.3 s.
* **Observed with v3's frozen worker (events):** P0 passes, the pre-filter declines (P1), w8 and v67 run out of their slices, and the final CDCL is cut off by the clock.

## Measurements (`experiments/claude_x82_binary_xor_witness.py`)

Each run is a cold process; every model is checked by `verify_model` on the source bytes. Bytes are unchanged.

| source | pair-first 'pair' | pair-first 'any' | CDCL raw | CDCL normalized |
|---|---|---|---|---|
| n = 16 orig / ren | 0.15 / 0.13 s | 0.05 / 0.05 s | 0.04 / 0.10 s | 0.06 / 0.09 s |
| n = 32 orig / ren | 1.6 / 1.6 s | 0.14 / 0.12 s | 0.47 / 1.7 s | 0.47 / 1.5 s |
| **n = 64 orig / ren** | 20.9 / 24.0 s | **0.48 / 0.56 s** | 5.3 / **31.5 s** | 5.3 / **32.7 s** |

* **All 24 answers are SAT, with checked models.**
  * The cap was 600 s for CDCL and 60 s for pair-first; nothing reached it.
  * The pair-first oracle needs 192 calls at n = 64, which is 3n.
* **Pair-first with seed 'any' is the fast witness.** Seed 'pair' is about 40× slower at n = 64, because the seed-pair search exhausts first.
* **CDCL has no order effect here.** The renaming costs it 6× (5.3 s vs 31.5 s) in both orders.

## The gate relaxed, inside the one clock

* **Arm `gate`:** X85's frozen v3 worker with `sat_shape` relaxed in-process to "≥ L clauses of the longest length". v3's files were unchanged and hash-checked.
* **Comparison:** paired with v3 on all 78 X26 sources, interleaved, 3 jobs, RLIMIT_CPU = 10 s, venv2.

| arm | certified | only this arm |
|---|---|---|
| **gate** | **78 / 78** | `amo_binary_xor_1_64` original and renamed (pair-first 'any', 6.6 s) |
| v3 | 76 / 78 | — |

* **0 wrong. 0 losses.**
* **Who passes the relaxed gate:**
  * **Newly:** all 42 k = 1 sources (the seven at-most-one encodings at n = 16, 32, 64, each original and renamed).
  * **Already:** the k = 2, 3 networks and the modulo totalizer had passed before (kn ≥ n + 1).
* **The k = 1 sources also get faster.**
  * The 40 that v3 already certified (v67 29, CDCL 11) now certify by pair-first 'pair'.
  * Median CPU change −2.5 s; range −0.3 to −5.6 s.
* **Command:** `python3 -m experiments.claude_x82_binary_xor_witness X26DIR`
* **Base:** `d43a32c8`.
* **Cost:** about 15 min.
* **Results file:** `run.json` sha256 `e41ee23c…5748`.

## Consequence

* **A witness exists and is cheap.** Pair-first finds it in about 0.5 s, and CDCL finds it in 5–33 s.
* **The policy gap is the sat-shape test's L + 1 rule, which wrongly excludes tight k = 1 SAT siblings.**
  * Relaxing it closes X26 (78 / 78) and speeds up every k = 1 SAT source.
* **The open question is the cost on UNSAT inputs whose longest clauses number exactly L.**
  * Pair-first gives up there after its 5.5 + 1.0 s slices.
  * Policy v4 must therefore be measured on W6 and the held-out panels before adoption.

## Files

* Code: `experiments/claude_x82_binary_xor_witness.py`
* Results: `experiments/results/x82-binary-xor-witness/run.json`
