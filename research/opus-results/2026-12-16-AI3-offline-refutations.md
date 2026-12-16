# AI3 (two of three refuted): With other CDCL configurations, two of AH3's three unrefuted random UNSAT sources get RUP refutations that both checkers accept: random_250_2 and rand5_50, each refuted by all three configurations. V89 on a seeded renaming finds them in 146–191 s, where V89 on the clauses as parsed timed out at 600 s in AH3. random_250_1 stays unrefuted after 1,200 s in every configuration

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AI3.

## Method (`experiments/claude_ai3_offline_refutations.py`)

**Sources.** W6 02188 random_250_1, 02189 random_250_2 and 02235 rand5_50. Each sha256 was checked against AG1's ledger. z3 calls all three UNSAT in 2–10 s, unchecked; AH3's V89 timed out at 600 s on each.

**Configurations.** Each runs in its own process with a 1,200 s CPU cap, three at a time:

| configuration | what it runs |
|---|---|
| `v89_shuffle:0`, `v89_shuffle:1` | V89 on a seeded variable renaming and clause / literal shuffle, the only knob V89 exposes (its variable order and tie-breaking) |
| `v36` | V36's CDCL, a separate implementation with its own heuristic and restarts, on the clauses as parsed |

**Checks.** Each refutation is mapped back to the original variables and checked on the original clauses by `verify_certificate.check_rup` (reference) and by `verifier/verify_rup_array` (AG4).

**Host.** Load 5.5–7.1.

**Results files:** `run.jsonl` `a2b13e60…`, `run.json` `1d11c63f…`.

## Result

| W6 id | source | configuration | result | discovery | proof lines | reference check | array check |
|---|---|---|---|---|---|---|---|
| 02189 | random_250_2 | v89_shuffle:0 | **UNSAT** | 191.1 s | 91,998 | accept, 371.7 s | accept, 219.9 s |
| 02189 | random_250_2 | v89_shuffle:1 | **UNSAT** | 185.2 s | 90,754 | accept, 331.0 s | accept, 199.8 s |
| 02189 | random_250_2 | v36 | **UNSAT** | 350.9 s | 106,448 | accept, 452.0 s | accept, 317.5 s |
| 02235 | rand5_50 | v89_shuffle:0 | **UNSAT** | 149.1 s | 77,439 | accept, 314.0 s | accept, 184.1 s |
| 02235 | rand5_50 | v89_shuffle:1 | **UNSAT** | 146.0 s | 72,819 | accept, 294.0 s | accept, 169.1 s |
| 02235 | rand5_50 | v36 | **UNSAT** | 243.4 s | 82,614 | accept, 297.5 s | accept, 203.1 s |
| 02188 | random_250_1 | all three | timeout (1,200 s) | — | — | — | — |

**Proofs kept.** The shortest proof per source is committed: `02189_v89_shuffle_1.rup.gz` (sha `c7d057cfabdf…`) and `02235_v89_shuffle_1.rup.gz` (sha `a81124969e46…`). The other four were checked, and their hashes are in the run's log, but they were not committed: `02189_v89_shuffle_0` `b9753a12fa9b…`, `02189_v36` `8b29e878f4b8…`, `02235_v89_shuffle_0` `ea4864caa4e2…`, `02235_v36` `4bf49ffa16fc…`.

## Reading

* **Two of z3's unchecked UNSAT labels are now checked refutations.** Together with AH3's three, five of AG1's six offline-only UNSAT sources now carry double-checked RUP proofs.
* **Variable order matters a lot for V89.** As parsed it timed out at 600 s; under two different seeded renamings it found a proof in about 150–190 s. The three proofs per source differ in length by up to 17 %. That matches AH2 / AH5: V89's single deterministic order is fragile, and a portfolio with two orders would hedge.
* **random_250_1 resists all three configurations at 1,200 s** (z3: 9.5 s). It remains the one offline-only UNSAT label without a checked proof.
* **None of these fits a 10 s clock.** Discovery takes 146–351 s and checking 169–452 s, so the gain is offline only.

## Files

* Code: `experiments/claude_ai3_offline_refutations.py`
* Results: `experiments/results/ai3-offline-refutations/run.jsonl`, `run.json`, and the two committed proofs
