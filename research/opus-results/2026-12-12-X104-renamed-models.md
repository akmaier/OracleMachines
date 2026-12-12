# X104: hole-guided models survive full renamings; split capacity classes cost the largest sources

Written by Opus (Claude Opus 5.5) on 2026-12-12 for todo.md task X104 (SAT witness, after X88 / X92).

## Inputs and protocol (`experiments/claude_x104_renamed_models.py`; X88 frozen)

* **Sources:**
  * W24's 36 totalizer sources: 18 SAT and their 18 UNSAT siblings;
  * W6's SAT siblings of the tree-like families X88 covers: `wphp_sinz_sat` 20, `wphp_totalizer_sat` 20, `wphp_bubble_sat` 12 and `wphp_commander_sat` 12.
* **Transforms.** Each source was run untransformed and with X75's transform (variable permutation, sign flips, clause shuffle) at seeds 104104–104108. That gives 100 untransformed and 500 transformed inputs; a renaming keeps the source's truth.
* **Run:**
  * X88's worker, frozen, cold, RLIMIT_CPU = 10 s, 2 jobs, load about 5;
  * every model is checked by `verify_model.py` on the transformed bytes.
  * **Command:** `python3 -m experiments.claude_x104_renamed_models W24DIR W6DIR WORKDIR`
  * **Base:** `7c4b72ca`.
  * **Cost:** about 12 min.
  * **Results files:**
    * `run.jsonl` sha256 `f309b5ab…0cde`;
    * `run.json` sha256 `9a0bcd68…92f0`.

## Result: 0 models on UNSAT inputs, 0 rejected

| | SAT models | UNSAT | capacity classes (SAT) | model CPU median |
|---|---|---|---|---|
| untransformed | 82 / 82 | 18 / 18 `no placement` | 1 on every source | 0.49 s |
| transformed | **385 / 410** | 90 / 90 `no placement` | one per hole (4–64) | 0.75 s |

| family | transformed models |
|---|---|
| W24 totalizer | 90 / 90 |
| wphp_sinz_sat | 90 / 100 |
| wphp_totalizer_sat | 95 / 100 |
| wphp_bubble_sat | 55 / 60 |
| wphp_commander_sat | 55 / 60 |

* **The method survives renamings:** matching, completion and the verify step do not depend on names, signs or clause order.
  * The 25 misses are timeouts on every transform of the five largest sources: `wphp_sinz_sat_4_64`, `_5_64`, `wphp_totalizer_sat_5_64`, `wphp_bubble_sat_4_64` and `wphp_commander_sat_4_64`.
  * Untransformed, these take 2.0–2.8 s.
* **The likely cost is the capacity probe (inferred from the class counts; per-step CPU was not split here).** X88 groups holes by `canon_signed`, which splits into one class per hole under a shuffle. The UP capacity probe then runs 64 times instead of once, at a median CPU ratio of 1.57 transformed to untransformed (max 5.3).
* **Soundness.** All 90 transformed UNSAT siblings still end in `no placement` (total capacity kn below kn + 1 pigeons).

## Consequence

* **Hole-guided SAT witnesses are robust to renaming.** Their only renaming cost is the per-class capacity probe.
* **Two cheap fixes would close the 25 misses:**
  * group holes by X87's canonical form (≤ 1.4 s at these sizes);
  * or probe one hole and verify the capacity on the others by a single UP check each, rather than a binary search.
* **For a policy pre-step (X101)** the probe should be per-hole UP verification of a shared capacity, not per-class search.

## Files

* Code: `experiments/claude_x104_renamed_models.py`
* Results: `experiments/results/x104-renamed-models/run.jsonl`, `run.json`
