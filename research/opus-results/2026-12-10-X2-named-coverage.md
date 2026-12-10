# X2: coverage of a named input (recount of W34's W24 / W27 rows)

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task X2.

## Inputs and command

* **Input:** `experiments/results/w34-freeze/run.jsonl`, sha256 `b8ba5d9d37d0c192…`; manifest `1885a5f51d9378be…`.
  * Its 702 W24 / W27 rows: 270 SAT, 432 UNSAT.
* **Arms:** both arms (W34's frozen route and V85) ran on each row's bytes, so every comparison here is paired on identical inputs. No new runs; the cost is a few seconds of counting.
* **Command:** `python3 -m experiments.claude_x2_named_coverage`
* **Result file:** `experiments/results/x2-named-coverage/run.json` (all witnesses are listed there).

**Named input:** the presentation suffix is stripped from the row name.

* Suffixes: `_original` / `_renamed` / `_renamed_shuffled` (W10), `:original` / `:renamed` (W14), `_renamed_` (W22 / W23), `_original` / `_shuffleNNN` (W27).
* W21 rows each have a single presentation.
* Result: 273 named inputs. They have 1 (72 of them), 2 (90), 3 (72) or 6 (39) presentations.
* **Normalized hash:** the manifest's sha256 of `R.physical_normalize`, giving 401 distinct hashes.

## Coverage by denominator (decided / n; gains = w34-only, losses = v85-only)

| denominator | verdict | n | W34 | V85 | both | gains | losses |
|---|---|---|---|---|---|---|---|
| rows (as W34 reported) | SAT | 270 | 181 | 188 | 176 | 5 | 12 |
| | UNSAT | 432 | 204 | 144 | 136 | **68** | 8 |
| | all | 702 | 385 | 332 | 312 | **73** | 20 |
| normalized hash, first row | SAT | 226 | 159 | 165 | 155 | 4 | 10 |
| | UNSAT | 175 | 100 | 84 | 81 | 19 | 3 |
| | all | 401 | 259 | 249 | 236 | 23 | 13 |
| named input, first frozen presentation | SAT | 135 | 108 | 107 | 106 | 2 | 1 |
| | UNSAT | 138 | 90 | 90 | 86 | **4** | **4** |
| | all | 273 | 198 | 197 | 192 | **6** | **5** |
| same, cross-panel duplicates merged (34) | all | 239 | 174 | 171 | 168 | 6 | 3 |
| named input, decided on **every** presentation | SAT | 135 | 91 | 97 | 87 | 4 | 10 |
| | UNSAT | 138 | 72 | 52 | 50 | **22** | 2 |
| | all | 273 | 163 | 149 | 137 | 26 | 12 |
| named input, **some** presentation (after-the-fact choice) | all | 273 | 204 | 201 | 198 | 6 | 3 |

The full SAT / UNSAT split for the hash-all and hash-any denominators is in `run.json`.

## Findings

* **W34's reported gain is a robustness gain, not a coverage gain.**
  * Counted by rows, W34 beats V85 by 73 to 20, mostly on UNSAT (68 to 8). That is how W34's doc reported "W24 UNSAT +28, W27 +40".
  * Counted by named input on its first frozen presentation, it is **6 to 5**, and UNSAT is a tie at 4 to 4.
  * The difference comes from renamed and shuffled presentations. W34 decides **every** presentation of 22 UNSAT named inputs where V85 misses at least one, against 2 the other way.
* **The denominators differ a lot.** The same two routes give a net gain of +53 (rows), +10 (hash, first row), +1 (named, first presentation), +3 (merged), +14 (every presentation) or +3 (any presentation).
* **Cross-panel duplicates.** 34 named inputs share their first presentation's normalized CNF with an earlier one (for example, W24's W10 / W14 bubble instances are W27's originals). Any panel-level sum double-counts them.
* **The same normalized bytes can get different outcomes.** 24 normalized hashes have rows that disagree.
  * Example: `bubble_3_24` is decided by both arms on two original rows, and by neither on the W14 copy or on 5 W27 shuffles that normalize to the same CNF.
  * The routes ran on the presentation's clause order, not on the normalized form, so the outcome depends on order (and on the 10 s budget edge).
  * A hash-level coverage claim therefore needs a rule for which row represents the hash. Here the first row in manifest order is used.
* **Picking the successful alias after the fact changes the conclusion.**
  * 10 named inputs are covered on some presentation but not on the first (8 W14, 1 W10, 1 timetable).
  * 4 of them change which arm wins:
    * `w24_w10_commander_3_24_0`, UNSAT: neither arm on the original; W34 only on `renamed_shuffled`.
    * `w24_w14_random3:r3_150_4.2_0`, UNSAT: V85 only on the original; both arms on the renaming.
    * `w24_w14_v54_sat:100_0.5_1`, SAT: V85 only on the original; both arms on the renaming.
    * `tt_150` (timetable), UNSAT: W34 only on the original; both arms on every shuffle.
  * 93 (named input, arm) pairs are covered on some presentation but not on all of them.

## Recommendation for later claims

* Report coverage per named input on its first frozen presentation, with cross-panel duplicates merged by normalized hash.
* Report "every presentation" separately, as a robustness figure.
* Do not use row counts or the any-presentation count as coverage.

X13 (locked holdout freeze) should fix this rule in its acceptance test.
