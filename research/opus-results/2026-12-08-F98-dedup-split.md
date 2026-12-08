# F98: deduplicated assembly inside the split

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F97.

* **Base revision:** `46012242`.
* **Replay command (~45 min):** `python3 -m experiments.claude_f98_dedup_split`
* **Code:** [`experiments/claude_f98_dedup_split.py`](../../experiments/claude_f98_dedup_split.py).
* **Output:** [`run.json`](../../experiments/results/claude-f98-dedup-split/run.json).
* **Load.** About 5–7, with F93, F94, F101 and F102 running at times.

## Change

F92's step with one change. The assembled strong clauses are collected in
an insertion-ordered set, so duplicate table clauses (about 90 %, F97) never
reach `physical_normalize`. F97 showed the normalized kernels are identical
on 3,911 / 3,911. Everything else is F92's: the step is `F92.build()` with
its kernel function replaced.

## Results (verdicts checked by `trial()`)

| set | budget / cap | decided | max CPU decided | before (F92 / F96) |
|---|---|---:|---:|---|
| family 2, three hardest | 60 s / 4,096 | 3 / 3 | f2_g7_29 **5.61 s**; f2_g8_19 **17.58 s**; f2_g8_20 **17.60 s** | 8.37 / 27.05 / 27.42 s |
| family 2 UNSAT | 10 s / 1,024 | 11 / 14 | **3.84 s** | 11 / 14, 4.71 s |
| g = 10 UNSAT | 10 s / 1,024 | 18 / 18 | **3.54 s** | 18 / 18, 5.26 s |
| F75's 1,169 | 10 s / 1,024 | as F75 | 4.54 s | 4.51 s (F92) |

**On F75's 1,169: 0 lost, 0 gained, 0 step changes.**

## Reading

* **Deduplication cuts the split's cost by about 1.5×** on the hard inputs:
  27 → 17.6 s at g = 8, 8.4 → 5.6 s at g = 7, and g = 10's worst case
  5.3 → 3.5 s.
* **f2_g7_29 now takes 5.6 s, so with cap 2,048 it would fit the budget
  with a 4.4 s margin.** The family-2 g = 8 pair still needs about 1.8×.
* **The F75 inputs barely change,** because their splits are small. The
  maximum there (about 4.5 s) is a non-split input.
* **Next steps.**
  * F99 freezes F98's step.
  * F103 measures it on F102's dense third family.
  * A cap of 2,048 with F98 is worth considering. Its worst decided case
    is then bounded by cover count × about 5 ms.
