# X170: adaptive-weight probSAT in the policy's 2 s slot (v7k6a) certifies 30 vs v7k6's 28 of 71 shaped-Hall / planted SAT sources, stable +4 −2; UNSAT unchanged (45 = 45), 0 wrong; the two probSAT variants solve different sources, so a net +2 replacement is not a clean win

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task X170.

## Setup (`experiments/claude_x170_adaptive_slice.py`, base `e90b6a6c`)

* **Baseline:** the row named v7k10, which X171 withdrew. The baseline is v7k6, which is v7k11 without a class cache (X175).
* **v7k6a:** v7k6 (X153's worker) with the probSAT slot's `X109.probsat` replaced by X160's adaptive `wprobsat`. All weights start at 1, and every 2,000 flips each violated clause's weight grows by 1; c_b = 2.3, eps = 1. Unchanged: the gate (AA17's m ≤ T or X125's random gate), the 2 s slice, the seed string `x116:<hash>` and the worker's model check.
* **Inputs (truth known, 116 in total):**

  | set | sources |
  |---|---|
  | AA17's fresh test split | 66 |
  | X148's fresh shaped-Hall SAT (a = 200 / 400) | 20 |
  | new shaped-Hall sources (seed `x170:test`, V54's generator) | 30: a = 200 / 400 / 600, rates 1 / 2, 15 SAT (`sat_*`) and 15 UNSAT (`noisy_*`) |

* **Paired run:** one cold process per arm per source, 10 s, arm order alternating, 3 jobs. Every changed verdict was replayed twice per arm, sequentially.
* **Results files:**
  * `run.jsonl` (`568fe75f…`, per-source hashes), `run.json` (`8df52100…`), `replay.jsonl` (`1551f99c…`);
  * the new sources' `sources.json` hash is `9199b049…`.

## Result: 0 wrong, 0 rejected / errors

| | n | v7k6a | v7k6 |
|---|---|---|---|
| SAT | 71 | **30** | 28 |
| UNSAT | 45 | 45 | 45 |
| AA17 test | 66 | 57 | 57 |
| X148 fresh | 20 | 2 | 0 |
| X170 new | 30 | 16 | 16 |

**Changed verdicts (all SAT, all by the probSAT slot); every one repeats in both replays per arm:**

| source | first winner | replays (winner / loser certified) | winner's CPU |
|---|---|---|---|
| aa17:sat_400_0.25_1 | v7k6a | 2 / 0 | 5.68 s |
| x148:fresh_200_1_2 | v7k6a | 2 / 0 | 5.5–5.6 s |
| x148:fresh_200_1_4 | v7k6a | 2 / 0 | 6.57 s |
| x170:sat_200_1_0 | v7k6a | 2 / 0 | 6.55 s |
| aa17:sat_200_2_0 | v7k6 | 2 / 0 | 5.42 s |
| x170:sat_200_1_2 | v7k6 | 2 / 0 | 5.41 s |

* **Stable +4 −2.** Each run is deterministic given its seed, so the replays only confirm that no verdict sits on a clock edge.
* **probSAT model CPU:** v7k6a 5.2–7.0 s (10 models), v7k6 5.2–5.8 s (8 models), on the policy clock after the w8 / v67 slices.
* **No UNSAT source loses its certificate.** The slot's 2 s are spent in both arms where it fails.

## Reading

* **Breakout weights reach models that plain probSAT misses within 2 s** (the two X148 a = 200 sources, one a = 400, one new a = 200). **But they lose two that plain probSAT finds** (a = 200, rates 1–2).
* **The two variants are complementary** (union 32 of 71) rather than one dominating.
* **X160's 60 s gap stays mostly open in the 2 s slot:** 18 of X148's 20 fresh SAT remain uncertified by both arms.

## Consequence

* **v7k6a is net +2 SAT with no UNSAT cost.** It is a candidate replacement, but not a dominant one.
* **The union of both variants (32 of 71) would need either:**
  * the slot split (1 s plain, then 1 s adaptive), which risks the models that need most of the 2 s (plain 5.2–5.8 s); or
  * 0.5–1 s more slot time, which X116 / AA17 showed costs UNSAT certifications elsewhere.
* **Recommendation for review:** adopt v7k6a's adaptive rule only together with a split-slot test on the same panel (X183). Otherwise keep plain probSAT.
* **Baseline unchanged:** v7k11.

## Files

* Code: `experiments/claude_x170_adaptive_slice.py`
* Results: `experiments/results/x170-adaptive-slice/run.jsonl`, `run.json`, `replay.jsonl`
