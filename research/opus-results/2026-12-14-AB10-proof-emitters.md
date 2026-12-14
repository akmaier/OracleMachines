# AB10: on the same compact adder CNFs both proof emitters are valid RUP proofs (21 / 21 UNSAT accepted, 21 / 21 SAT siblings rejected, every broken transition that makes the CNF SAT rejected); AA16's dense exclusions grow ≈ 8.3× per bit of width against X150's prefix proofs' ≈ 3.3×, so the failed bound belongs to the emitter, not to the proof system

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task AB10.

## Setup (`experiments/claude_ab10_proof_emitters.py`, base `0ca56e5e`)

**CNFs:** the compact adder chain `AA5.adder_build(s, t, R)` with matched end conditions, R as in X150:

* UNSAT: S_t = {t … 2t mod 2^s} plus three seeded extra values;
* SAT sibling: that minus one reachable value.

**Grid:** s = 2–6 × t = 4, 12, 16, 64, plus (s, t) = (8, 4): 21 sizes. The run marks wrapped intervals (where t … 2t mod 2^s crosses 0, or covers everything).

**Emitters.** Both write lemma lines over the x variables only, numbered identically in Y11 and AA5, so both are checked by `check_rup` on the same adder CNF:

* **dense** (AA16 / Y11.refutation, the reviewed construction): for every layer j and unreachable w, all 2^s lemmas ¬[x_(j−1) = v] ∨ ¬[x_j = w], then a prefix-resolution tree, then a final tree over x_t;
* **prefix** (X150.decide): lemmas only on maximal prefixes disjoint from the reachable sets, each with a post-order tree.

**Checks** (each `check_rup` capped at 120 s):

1. the emitter's proof on the UNSAT CNF;
2. the same proof replayed on the SAT sibling (must be rejected);
3. a **deliberately broken transition**: one clause of layer ⌊t/2⌋ removed, with the broken CNF's truth recomputed by V89 CDCL.

**Results files:** `run.jsonl` (`a14ce60f…`), `run.json` (`efbba251…`).

## Result

| s | t | wrapped | adder clauses | prefix lines / bytes / check | dense lines / bytes / check | broken CNF |
|---|---|---|---|---|---|---|
| 2 | 4 / 12 / 16 / 64 | yes | 50–710 | 20 / ≤ 176 B / ≤ 3 ms | 24 / ≤ 238 B / ≤ 4 ms | UNSAT |
| 3 | 4 | yes | 83 | 88 / 1.2 KB / 1 ms | 277 / 4.6 KB / 3 ms | UNSAT |
| 3 | 12 / 16 / 64 | yes | 227–1,163 | 127 / ≤ 2.0 KB / ≤ 7 ms | 322 / ≤ 5.5 KB / ≤ 9 ms | UNSAT |
| 4 | 4 | no | 112 | 145 / 2.6 KB / 2 ms | 1,565 / 37 KB / 24 ms | UNSAT |
| 4 | 12 / 16 / 64 | yes | 320–1,620 | 646–733 / ≤ 17 KB / ≤ 21 ms | 3,177–3,270 / ≤ 83 KB / ≤ 72 ms | UNSAT |
| 5 | 4 / 12 | no | 141 / 405 | 199 / 1,055; ≤ 27 KB; ≤ 23 ms | 7,213 / 18,553; ≤ 606 KB; ≤ 0.59 s | UNSAT |
| 5 | 16 | yes | 537 | 1,686 / 45 KB / 35 ms | 22,711 / 746 KB / 0.73 s | **SAT** |
| 5 | 64 | yes | 2,085 | 3,850 / 125 KB / 87 ms | 29,326 / 1.0 MB / 1.0 s | UNSAT |
| 6 | 4 / 12 | no | 170 / 490 | 261 / 1,333; ≤ 38 KB; ≤ 29 ms | 30,797 / 86,169; ≤ 3.4 MB; ≤ 4.8 s | UNSAT |
| 6 | 16 | no | 650 | 2,157 / 65 KB / 51 ms | 110,807 / 4.4 MB / 6.7 s | **SAT** |
| 6 | 64 | yes | 2,566 | 19,078 / 820 KB / 0.52 s | 248,094 / 11.5 MB / 16.8 s | UNSAT |
| 8 | 4 | no | 228 | 409 / 12 KB / 7 ms | **516,365 / 27 MB / 7.4 s** | **SAT** |

**Verdicts:**

* **Both emitters on the UNSAT CNFs:** accepted 21 / 21, wrapped intervals included.
* **Both emitters replayed on the SAT siblings:** rejected 21 / 21.
* **Broken transitions:**
  * the three removals that make the CNF SAT ((5, 16), (6, 16), (8, 4)) are rejected by both emitters' proofs;
  * on the 18 that leave it UNSAT (the end set's slack makes the removed clause redundant there), both proofs are still accepted, which is sound;
  * no proof is accepted on a SAT CNF.

**Growth** (t = 16, lines per layer, fitted per extra bit of width): prefix ×3.3 per bit, dense ×8.3 per bit. At (8, 4) the dense proof is 1,262× longer (516,365 vs 409 lines).

## Which conclusions hold for what

**The proof emitter (AA16's dense exclusions):**

* lines Θ(t · 4^s) in the worst case (2 · 2^s per excluded value per layer), measured ≈ 8.3× per bit;
* check cost grows with them (16.8 s at s = 6, t = 64; 7.4 s at s = 8, t = 4);
* this is the failed bound of the review, and it is a property of this emitter only.

**The proof system (RUP over the CNF's clauses, with lemmas on x variables):**

* on the same CNFs and verdicts, X150's prefix emitter yields valid proofs ≈ 13–1,262× smaller (≈ 3.3× per bit);
* so the exponential-in-s size is not forced by the system;
* the soundness side discriminates as it should: proofs never transfer to SAT siblings or to transitions broken into SAT.

**Not claimed:** a lower bound for the prefix emitter in s. Its size still grows with the number of maximal excluded prefixes, which is at most O(s · |S|) per level.

## Files

* Code: `experiments/claude_ab10_proof_emitters.py`
* Results: `experiments/results/ab10-proof-emitters/run.jsonl`, `run.json`
