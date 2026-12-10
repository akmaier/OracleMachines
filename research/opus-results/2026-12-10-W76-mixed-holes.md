# W76: weak PHP with a different encoding per hole

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W76.

* **Code:** [`experiments/claude_w76_mixed_holes.py`](../../experiments/claude_w76_mixed_holes.py)
* **Command:** `python3 -m experiments.claude_w76_mixed_holes`
* **Output:** [`run.json`](../../experiments/results/w76-mixed-holes/run.json)

## Construction

* PHP(n + 1, n), where hole j uses encoding j mod 7, cycling through:
  * binary, product, Sinz and bimander (W66);
  * order, totalizer and commander at k = 1 (W68).
* All seven encodings are UP-exclusive, so W66's 2m + 1-line proof applies
  per encoding.
* **Certificate:** the first hole of each encoding carries the proof and
  later holes reference it. That gives 7 proofs per certificate.
* **Presentations:**
  * the original;
  * a clause-order shuffle;
  * a signed renaming (V88.rename), which flips variable signs.
* **Arms:** the capacity route (V81) and CDCL (V89), 10 CPU s each.

## Results

| n | proof lines (7 proofs) | certificate | capacity: original | capacity: shuffled | capacity: renamed | CDCL |
|---|---|---|---|---|---|---|
| 8 | 133 | verified | 0.01 s | 0.02 s | **declined** (1.3 s) | timeout × 3 |
| 16 | 245 | verified | 0.04 s | 0.08 s | timeout | timeout × 3 |
| 32 | 469 | verified | 0.10 s | 0.38 s | timeout | timeout × 3 |
| 64 | 917 | verified | 0.46 s | 2.6 s | timeout | timeout × 3 |
| 128 | 1,813 | verified | 1.5 s | **timeout** | timeout | timeout × 3 |

0 wrong.

* **Mixing encodings does not hurt the capacity route on originals.** It
  finds all n holes (`v74_holes` = n) and decides up to n = 128 in 1.5 s.
* **Certificates:** all 5 verify, with 7 × (2m + 1) lines.
* **CDCL decides none of the 15 presentations**, from n = 8 on.
* **Shuffles cost more:** n = 64 takes 2.6 s, and n = 128 times out.
  Shuffling breaks first-occurrence class keys, so classes merge only
  within an encoding, and each of the 7 encodings has its own classes.
  This explanation is unverified.
* **Signed renamings defeat the capacity step entirely.**
  * V74 requires all-positive pigeon clauses.
  * After V88's sign flips, the pigeons are mixed-sign: n = 8 finds 0
    holes and declines; larger n time out.
  * The full route (V85 / W34) orients first (V77). That is outside this
    capacity-only measurement and was not run.
  * One renamed row reports 17.2 s of CPU, above the 10 s budget. This is
    the known timer overshoot when a route returns at the limit.

## Reading

* **New class:** mixed-encoding weak PHP has linear certificates through
  W66's theorem, verified up to n = 128.
* The capacity route handles originals at every size and shuffles up to
  n = 64. It handles signed renamings only through the orientation steps
  of the full route.
* A measurement through W34's full route on the renamed presentations is
  the natural next check.
