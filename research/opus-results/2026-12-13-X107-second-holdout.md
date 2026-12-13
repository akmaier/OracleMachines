# X107: on a second locked holdout v7b beats v7 115 vs 112 (4 : 1), 0 wrong; every base certified on its first presentation

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X107 (test on untouched inputs, after Y2 / X13).

## Protocol, frozen before generation (`experiments/claude_x107_second_holdout.py`, derived from X13's module)

* **Why a second holdout.** X13's holdout had been used twice: v7 vs v6, then v7b vs v7 in Y2. So `experiments/results/x107-second-holdout/protocol.json` was written and committed (`f38cadcf`) before any input existed. `run` checks the module hash and both manifests.
* **Candidate and comparator:** v7b (Y2) against v7 (X105), with both manifest hashes recorded.
* **Training inputs:** X102's 80, X96's 180 transformed and X13's 96, recorded as a digest of their sorted byte hashes.
* **Holdout.** X58's mixed weak PHP in three mixes not used anywhere before: G1 sinz/adder, G2 order/commander/totalizer and G3 bubble/sinz/commander.
  * k = 2, 3 and n = 16, 24, 32, UNSAT bases and SAT siblings: 36 bases.
  * Each base appears as its bytes plus X75's transform at three fixed seeds: 144 inputs.
* **Budget:** one cold process per arm per input, RLIMIT_CPU = 10 s, truth withheld from the workers.
* **Acceptance rule, X13's, verbatim with the arms renamed:** "Keep v7b over v7 on this holdout iff (a) 0 wrong answers in both arms and 0 rejected certificates, and (b) v7b-only certified presentations ≥ v7-only certified presentations. … No threshold, gate or route is changed after generation."
* **Run:** paired, alternating order, 3 jobs, load about 20–22, about 25 min.
* **Results files:**
  * `run.jsonl` sha256 `40ac5977…a74f`;
  * `run.json` sha256 `0a3d3cc9…ab33`.

## Result: the rule is met, so v7b is kept

| | v7b | v7 |
|---|---|---|
| certified presentations (144) | **115** | 112 |
| only this arm | **4** | 1 |
| wrong / rejected / errors | 0 / 0 / 0 | 0 / 0 / 0 |
| timeouts | 29 | 32 |
| SAT (72) | 72 | 72 |
| UNSAT (72) | **43** | 40 |
| bases, first presentation (36) | **36** | 32 |
| bases, any presentation (36) | **36** | 32 |
| bases, all four presentations (36) | 26 | 26 |

The sign test is p = 0.375 (4 : 1), and the union of the two arms is 116.

* **All 4 gains are natural bases on their first presentation:** `G2_k3_n24`, `G3_k3_n16`, `G3_k3_n24` and `G3_k3_n32`, all UNSAT base bytes.
  * v7's "classes > 1" gate ordered these genuinely mixed holes and timed out.
  * v7b's artificial-split gate leaves them in source order and certifies them by `shape`, for example `G3_k3_n32` at 8.4 s.
  * This repeats Y2's fix on unseen mixes.
* **The one loss is a clock-edge transform.** On `G1_k3_n16_unsat_0` v7 certifies by `shape+canon` at 9.07 s and v7b times out. The likely cause (not split per step) is v7b's extra per-hole invariant key before the same ordering.
* **SAT:** all 72 SAT presentations are certified by both arms through pair-first.
* **Residual (neither arm, 28, all UNSAT transforms):**
  * 25 of the 27 k = 3 transforms (n = 16–32, G1–G3); one transform each of G1 and G2 at n = 16 is certified by one arm;
  * G1 k = 2, n = 32 transforms (3).
  * As in X13, these are the renamed k = 3 sizes where ordering plus the shape build exceed the clock.

## Consequence

* **v7b's improvement over v7 holds on unseen bases.**
  * It certifies the first presentation of every one of the 36 bases, against v7's 32.
  * It is equal on all-presentation robustness (26 = 26).
  * It is −1 at the clock edge.
  * The base-level gain (36 vs 32 first presentations) is the effect Y2 predicted.
* **The renamed k = 3 frontier is unchanged by the gate.** It belongs to X108's cheaper refinement and X100's per-source cost.

## Files

* Code: `experiments/claude_x107_second_holdout.py`
* Protocol: `experiments/results/x107-second-holdout/protocol.json`
* Results: `experiments/results/x107-second-holdout/run.jsonl`, `run.json`
