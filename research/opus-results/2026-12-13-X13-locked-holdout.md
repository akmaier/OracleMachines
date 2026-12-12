# X13: on a locked holdout of fresh bases, v7 beats v6 81 vs 69 (13 : 1), 0 wrong; v7 is kept

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X13 (locked holdout, priority with X4).

## Protocol frozen before generation

`experiments/results/x13-locked-holdout/protocol.json` was written and committed (`6530c541`) before any holdout input existed. The `run` step refuses to start unless the module hash and both policy manifests (and every file they hash) still match. The protocol records:

* **Candidate:** v7 (X105), with its manifest sha256.
* **Comparator:** v6 (X99), with its manifest sha256.
* **Training inputs:** the 260 inputs that shaped v7's gate (X102's 80 and X96's 180 transforms), as a digest of their sorted byte hashes.
* **Holdout specification:**
  * X58's mixed weak-PHP generator, with three mixes no earlier experiment used: F1 bubble/totalizer, F2 adder/order/sinz (period 3) and F3 commander/bubble/order (period 3);
  * k = 2, 3 and n = 16, 32;
  * UNSAT bases (kn + 1 pigeons) and SAT siblings (last pigeon clause dropped): 24 bases;
  * the base bytes plus X75's transform at three fixed seeds each: 96 inputs.
* **Budget:** one cold process per arm per input, RLIMIT_CPU = 10 s, truth withheld from both workers (scored afterwards from each worker's reported answer).
* **Acceptance rule, verbatim:** "Keep v7 over v6 on this holdout iff (a) 0 wrong answers in both arms and 0 rejected certificates, and (b) v7-only certified presentations ≥ v6-only certified presentations. Report the paired sign test, first-presentation (base bytes) coverage per base, all-presentation coverage per base, timeouts and the residual list; significance is reported, not required. No threshold, gate or route is changed after generation."

## Run

* **Command:** `python3 -m experiments.claude_x13_locked_holdout run PANELDIR`
* **Conditions:** paired, alternating order, 3 jobs, load about 5.
* **Cost:** about 15 min.
* **Results files:**
  * `run.jsonl` sha256 `95afc443…c864c`;
  * `run.json` sha256 `34557549…46a5`.

## Result: the rule is met, so v7 is kept

| | v7 | v6 |
|---|---|---|
| certified presentations (96) | **81** | 69 |
| only this arm | **13** | 1 |
| wrong / rejected / errors | 0 / 0 / 0 | 0 / 0 / 0 |
| timeouts | 15 | 27 |
| SAT certified (48) | 48 | 48 |
| UNSAT certified (48) | **33** | 21 |
| bases certified on the first (base) presentation (24) | 23 | **24** |
| bases certified on all four presentations (24) | **19** | 15 |
| bases certified on any presentation (24) | 23 | 24 |

The sign test is p ≈ 0.002 (13 : 1), and the union of the two arms is 82 / 96.

* **All 13 gains are renamed UNSAT presentations certified by `shape+canon`:**
  * F1 k = 2, n = 32 (3) and F1 k = 3, n = 16 (3);
  * F2 k = 3, n = 16 (1);
  * F3 k = 2, n = 32 (3) and F3 k = 3, n = 16 (3).
  * The gain transfers to bases and mixes that took no part in setting the gate. It covers a full size step under renaming (n = 32 at k = 2, n = 16 at k = 3), as on X102.
* **The one loss is the same gate flaw X105 found.** The untransformed `F1_k3_n32_unsat` base has natural classes (bubble and totalizer holes), so the "classes > 1" gate orders it and times out. v6 certified it by `shape` at 3.4 s. This is why v7 covers one base fewer on the first presentation.
* **SAT siblings:** both arms certify all 48 by pair-first.
* **Residual (neither arm, 14):**
  * the k = 3, n = 32 transforms of all three families (9);
  * F2 k = 2, n = 32 transforms (3);
  * two of F2 k = 3, n = 16 transforms.
  * Likely causes (not split per step): holes above v7's 1,200-clause ordering cap, or adder-containing mixes whose ordered shape build exceeds the slice.

## Consequence

* **The X105 gain is not an artefact of its calibration panel.** On fresh bases with a locked protocol, v7 adds 12 net presentations (+57 % on UNSAT) with no wrong answers.
* **The gate flaw reproduces on fresh data: 1 loss, and the only first-presentation regression.** Y2's split-fraction gate ("classes > half the holes"), frozen on training data only, is the natural fix and should be evaluated on this same holdout or on a new one.
* **The remaining frontier under renaming is k = 3, n = 32 and adder-heavy mixes at n = 32.** It belongs to X103 (faster canonical search) and X100 (per-source cost).

## Files

* Code: `experiments/claude_x13_locked_holdout.py`
* Protocol: `experiments/results/x13-locked-holdout/protocol.json`
* Results: `experiments/results/x13-locked-holdout/run.jsonl`, `run.json`
