# Y2: an artificial-split gate removes v7's natural-class losses (2 : 0), 0 wrong

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task Y2 (December 12 review).

## The two candidate gates

* **The flaw.** v7's gate, "source-order `canon_signed` classes > 1", also fires on bases whose holes are genuinely different.
  * It lost the sinz/bubble k = 3, n = 32 base in X102 and the bubble/totalizer `F1_k3_n32` base in X13.
  * It slowed W94's `w76_mixed` by up to 1.8 s (X105).
* **The split-fraction gate the reviewer proposed ("classes > half the holes") was rejected before any run.** W94's `w76_mixed_8` has 7 natural classes among 8 holes, which a fraction cannot tell from a renaming.
* **The artificial-split gate used instead** (`experiments/claude_y2_policy_v7b.py`, v7b):
  * The canonical order runs only when the number of source-order classes exceeds the number of classes under an isomorphism invariant.
  * `inv_key` is 3 rounds of colour refinement on the hole's clause-literal graph. Start colours are occ / nocc / aux for literals and length for clauses; the key is the final colour multiset.
  * The invariant ignores names, signs and clause order, so a renaming lowers only the source-order count.
  * No threshold is tuned. The size caps are v7's.
  * Everything else is v7 (X105).
* **Locked on training only.** On the training panels the gate fires on:

| inputs | gate fires |
|---|---|
| X102's renamed transforms, plus a sample of X96's | 90 / 90 |
| X102's natural bases | 0 / 20 |
| W94's sources | 0 / 128 |

  * v7b was frozen at `5b08efef` (manifest committed) before this run.
  * Its design used none of the X13 holdout data. The only X13 information known was which base v7 had lost there.

## Run

* **Protocol:** cold, RLIMIT_CPU = 10 s per arm, paired with X105's frozen v7 worker in alternating order, 3 jobs, load about 5.
* **Panels:** X102 (80), X96 (180), W94 (128) and X13's holdout (96).
* **Command:** `python3 -m experiments.claude_y2_policy_v7b run X102PANEL X96PANEL W94DIR X13PANEL`
* **Cost:** about 25 min.
* **Results files:**
  * `run.jsonl` sha256 `125e80ae…42bc`;
  * `run.json` sha256 `d35fa5c4…c7d`.

## Result: v7b 359 vs v7 357 (2 : 0), 0 wrong, 0 errors

| panel | v7b | v7 | v7b only | v7 only | ordered by v7b | CPU v7b / v7 |
|---|---|---|---|---|---|---|
| X102 (80) | **55** | 54 | 1 | 0 | 35 | 432 / 462 s |
| X96 (180) | 95 | 95 | 0 | 0 | 95 | 964 / 959 s |
| W94 (128) | 128 | 128 | 0 | 0 | **0** | 117 / 125 s |
| X13 holdout (96) | **81** | 80 | 1 | 0 | 21 | 299 / 326 s |

* **Both gains are the natural bases v7 lost to its gate:**
  * X102's sinz/bubble k = 3, n = 32 base, certified by `shape` at 3.7 s;
  * X13's `F1_k3_n32_unsat_base`, certified by `shape` at 4.0 s.
  * v7 timed out on both again.
* **All renamed inputs keep v7's gain.** Every presentation v7 certified through the order is also certified by v7b (0 losses).
* **W94: the order no longer fires on `w76_mixed`.**
  * v7 had ordered these 8 sources.
  * v7b certifies them in source order, 0.4–1.6 s against v7's 0.5–5.0 s (`w76_mixed_64`: 1.6 s vs 5.0 s).
* **Clock-edge variance.** In this run v7 certifies 80 X13 presentations against 81 in the X13 run. `F2_k3_n16_unsat_0` took 8.8 s there and timed out here in both arms. It is a clock-edge case and not a difference between the gates.

## Consequence

* **v7b strictly improves v7:** it fixes the natural-class losses on both the calibration panel and the locked holdout, keeps every renamed-input gain, and removes the ordering overhead on genuinely mixed sources.
* **First-presentation coverage on the X13 holdout is restored to all 24 bases.** v7 had 23, missing only the base v7b now certifies.
* **v7b is the candidate for the next policy version.** A fresh locked holdout should confirm it, since X13's panel has now been used for two comparisons.

## Files

* Code: `experiments/claude_y2_policy_v7b.py`
* Results: `experiments/results/y2-policy-v7b/run.jsonl`, `run.json`, `manifest.json`
