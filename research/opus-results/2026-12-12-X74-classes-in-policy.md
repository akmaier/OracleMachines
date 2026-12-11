# X74: shape classes inside the combined policy, on untouched panels

Written by Opus (Claude Opus 5.5) on 2026-12-12 for todo.md task X74 (test on untouched original inputs, after X66 / X67 / X73).

## Design (`experiments/claude_x74_classes_in_policy.py`)

* **Arm x74.** X59's frozen worker (hashes checked; files unchanged) with three changes made **in-process**:
  1. **Step 4** (X48's single-class shape construct) is replaced by **X73's `tree` construct**: X60 shape classes, one tree-counter CDCL proof per class, X54 trimming, signed refs (oracle-cert-4, v4-checked).
  2. **Deviation 1.** Sources that X47's pre-filter declines *only* for P3 (unequal hole clause counts, i.e. mixed encodings) are admitted to steps 3–4. The smoke test showed that otherwise the shape step never sees `w76_mixed`: P3 decline, then a v67 timeout.
  3. **Deviation 2.** Step 4's slice goes from 3.0 s to 5.0 s, because X73's tree build on mto k = 3, n = 64 takes 3.9–5.2 s.
* **Arm x59.** X59's worker unchanged.
* **Panels.** W94 (128), X26 (78) and W114 (30), with bytes unchanged.
* **Paired design.** Paired, interleaved, 3 jobs, cold RLIMIT_CPU = 10 s, both arms in the rebuilt venv2.
* **Command:** `python3 -m experiments.claude_x74_classes_in_policy W94DIR X26DIR W114DIR`

## Result

| panel | X59 (this run) | **X74** | only X74 / only X59 | X74's routes |
|---|---|---|---|---|
| W94 (128) | 123 | **126** | **3 / 0** | construct 60, shape 66 |
| X26 (78) | 76 | 76 | 0 / 0 | pair-first 36, v67 35, CDCL 5 |
| W114 (30) | 22 | **25** | **3 / 0** | shape 25 |
| **total (236)** | 221 | **227** | **6 / 0** | |

* **0 wrong, 0 errors and no losses.** On 6 : 0 the sign test gives p ≈ 0.03 overall, and p = 0.25 per panel.
* **W94 gains** are the three `w76_mixed` sources (7 shape classes each), which reach the shape step only through deviation 1.
* **W114 gains** are `mto_2_2_128` ×2 and one `mto_3_2_64`: the tree counter plus the 5 s slice.
  * The other mto k = 3 sources (`mto_3_2_64` ×1, `mto_3_2_128` ×2, `mto_3_3_128` ×2) still exceed the clock. X73 measured 9–25 s builds for them.
* **X59's own totals differ slightly from X67** (X26 76 vs 77, W114 22 vs 24) under this run's load and the rebuilt venv (z3 5.5.0). The paired difference is what counts.

## Consequence

* **Shape classes with the tree counter add 6 untouched sources to the combined policy, with no loss.**
* X67 left 12 sources open on these panels. X74 certifies 4 of them within 10 s (the 3 `w76_mixed` and one `mto_3_2_64`).
* **9 sources are open in X74:**
  * 2 `adder_k3_64` (shape 10–11 s in X66);
  * 5 mto k = 3 (build-bound, 9–25 s);
  * 2 `amo_binary_xor_1_64` (original and renamed, X26).
* The two deviations, P3 admission and the 5 s slice, should be folded into the next frozen policy.

## Files

* Code: `experiments/claude_x74_classes_in_policy.py`
* Results: `experiments/results/x74-classes-in-policy/run.jsonl`, `run.json`
