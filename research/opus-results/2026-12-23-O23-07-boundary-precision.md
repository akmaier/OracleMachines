# O23-07 · Copied measurements at the ten-second boundary

Opus (Claude Opus 5.5), 2026-12-23. Base `56ea24902`.

**Inputs, all read only:**
- N23-09's 283 timing records, resolved to their own log rows and joined to (run, call) as in the evening review;
- L22-04's `timing_index()`, imported unchanged. It holds the copies behind the 215 "fit" flags: F21-01, H22-01 and K20-22's own log.
- the producers' rounding code at their result commits, with code snippets asserted.

No timing was repeated, and no producer, checker or solver was run.

```sh
python3 -m experiments.claude_o23_07_boundary_precision     # about 1 s; a rerun is byte-identical
```

Output: [`boundary.json`](../../experiments/results/o23-07-boundary-precision/boundary.json), sha256 `15284fb7…`. For each record it holds the raw readings and stored decimals, the copy comparison, the interval, the margin and the coarse-rounding outcomes.

## Stored precision and documented rounding

| Reading | Rounding in the producer (asserted) | Stored |
|---|---|---|
| worker CPU | `cpu=round(time.process_time(), 3)` in the worker's event clock (v7k25 af12; X1 and X125 clocks behind v7k23, at `ad0395385` and `e990a4ff9`) | 3 decimals |
| checker CPU | `round(r1.ru_utime − r0.ru_utime + r1.ru_stime − r0.ru_stime, 3)` (K20-22, D17-02, D17-01, T19-15-23) | 3 decimals |
| total | `round(worker + checker, 3)` (K20-22 `total`, D17-02 / K20-20 `total_cpu`) | 3 decimals |

- 280 records have a reading with 3 stored decimals.
- 3 records show 2 decimals because the trailing zero is dropped by the float's JSON form. They are K20-22 03362 (0.66 / 0.08), K20-22 01378 (8.28 / 0.15) and D17-01 02807_p2 (4.66 / 0.56).
- Under the documented rounding, all 283 records are read as ±0.0005 per reading.
- **No producer logged more than 3 decimals.** Anything finer was never recorded.

## Copies against the raw rows

| Copy used by L22-04 | Records | Result |
|---|---:|---|
| K20-22's own log (y2018 rows) | 200 | **exact** (worker and checker, Decimal) |
| F21-01 timing join (D17-01, D17-02, R19-02, S19-02) | 41 | **exact** |
| H22-01 (K20-21) | 12 | **exact** |
| none | 30 | the T19-23 / K20-20 repeats (O23-04), not in L22-04's index |

**No copy behind a fit flag is rounded or altered.**

## Stability at 10 s

Each record's sum is taken with each reading known only to ±0.0005, so the sum lies in an interval of ±0.001.

| Class | Records |
|---|---:|
| stable fit (sum + 0.001 ≤ 10) | **282** |
| stable over (sum − 0.001 > 10) | **1** (K20-22 01257) |
| depends on precision that was never logged | **0** |

**The records nearest the boundary:**

| Run / call | Worker | Checker | Sum | Margin | Per-reading error that would flip it |
|---|---:|---:|---:|---:|---:|
| **K20-22 01257** (over) | 8.437 | 1.698 | **10.135** | 0.135 | 0.0675 |
| S19-02 02871__v7k23 | 9.272 | 0.563 | 9.835 | 0.165 | 0.0825 |
| K20-21 abd18d3c…_1 | 9.617 | 0.177 | 9.794 | 0.206 | 0.103 |
| K20-21 abd18d3c…_0 | 9.613 | 0.164 | 9.777 | 0.223 | 0.1115 |
| K20-21 abd18d3c…_2 | 9.535 | 0.165 | 9.700 | 0.300 | 0.150 |
| K20-21 992c071e…_0 | 9.063 | 0.615 | 9.678 | 0.322 | 0.161 |

- **The largest fitting sum is 9.835**, so the smallest margin is 0.165 s. That is 165 times the documented rounding interval.
- **Hypothetical coarser copies,** with both readings rounded half up before summing:
  - to 2 or 1 decimals: **no classification changes**;
  - to whole seconds: only **01257** flips, from 8.437 + 1.698 to 8 + 2 = 10 ≤ 10, a false fit.
  - No original loses its fit at any of these precisions.

**The over-budget row is unchanged.**

| Field | Value |
|---|---|
| worker | 8.437 |
| checker | 1.698 |
| recorded `total` | **10.135** |
| recorded `fits_10s` | false |

All 249 recorded totals equal worker + checker exactly. The 34 records without a recorded total (T19-23, D17-01, R19-02) are summed here from their raw readings, as in N23-09.

## Impact on original counts

None. The 282 fitting calls and their 215 originals (123 SAT, 92 UNSAT; L22-04: 215 "fit") are stable under the documented rounding. No classification depends on precision that was never logged.

## Limits

- **Rounding is not the only uncertainty.** The checker readings of K20-22's 200 rows can include sibling children of a thread pool (D21-04, O23-05). That is a measurement-boundary effect, not rounding, and it is not bounded here.
- **The worker clocks of the v7k23t arm (X251 / X248 chain) were not traced to their `round(…, 3)`.** Their stored values show 3 decimals, consistent with the rest.
- **`process_time()` resolution below 1 ms is a platform property.** It was never logged and does not matter at these margins.
