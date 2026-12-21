# D21-12: S19-02's stage correction cross-checked receipt by receipt

Written by Opus (Claude Opus 5.5) for todo.md task D21-12. Base `23e7d0dd4`. Module `experiments/claude_d21_12_stage_receipts.py`; results in `experiments/results/d21-12-stage-receipts/run.json`. Only records are read.

## Method

- **Receipts:** `s19-02-quiet/runs.jsonl`, with 38 calls. Each matches its D20-01 inventory row (run S19-02, id, arm) on result and worker CPU (38 / 38).
- **Triple:** (solve, emission, in-process verify). It is *complete* when all three are numbers, *absent* when all three are null, and *partial* otherwise.
- **True zeros:** a recorded 0.0 counts as a number, never as missing.
- **Pre-route CPU** (worker − Σ triple) is computed only for complete rows. Its rounding bound is ±0.002 s, from four values each rounded to 0.001. No interval is computed for absent rows.

## Matching the 33 successes

| Receipts | Complete triple | Absent triple | Partial |
|---|---:|---:|---:|
| Certified (33) | **13** (v67 10, cdcl 3) | **20** | 0 |
| Timeout (5) | 0 | 5 | 0 |

The 20 absent successes, by route: family_shape 5, construct 5, matching_model 5, pair_first_pair 3, cdcl_first 2.

The 13 complete triples:

| ID | Arm | Route | Worker | Pre-route (±0.002) | Solve | Emission | Verify | Total (+ checker) | Fits |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| **02298** | v7k25 | v67 | 9.852 | **3.782** | 2.393 | 2.399 | 1.278 | **11.148** | **no** |
| 02774 | v7k23 / t / 25 | v67 | 6.069–6.093 | 0.940–0.950 | 2.318–2.324 | 2.075–2.096 | 0.725–0.738 | 6.693–6.717 | yes |
| 02776 | v7k23 / t / 25 | v67 | 5.891–6.136 | 0.921–0.974 | 2.275–2.363 | 2.017–2.123 | 0.672–0.710 | 6.465–6.739 | yes |
| 02910 | v7k23 / t / 25 | v67 | 8.932–8.952 | **5.942–5.944** | 1.473–1.479 | 1.200–1.220 | 0.311–0.317 | 9.253–9.263 | yes |
| 03446 | v7k23 / t / 25 | cdcl | 9.192–9.237 | **5.513–5.537** | 3.673–3.696 | **0.000**–0.001 | 0.003–0.005 | 9.255–9.300 | yes |

- **Pre-route largest:** pre-route is the largest component in **7** of the 13 rows (02298, 02910 ×3, 03446 ×3). All 7 hold even after allowing the ±0.002 rounding bound.
- **02298:** the one staged success is v7k25, which is over budget (11.148 s). Its other two arms are among the five timeouts, with no stage triple.
- **True zero:** 03446 v7k23t records emission 0.000. That is kept as a measured zero and not treated as missing.

## The five separate timeouts

| ID | Arm | Worker | Triple |
|---|---|---:|---|
| 02298 | v7k23 | 10.0 | absent |
| 02298 | v7k23t | 10.0 | absent |
| 02401 | v7k23 | 10.0 | absent |
| 02798 | v7k25 | 10.0 | absent |
| 02871 | v7k23t | 10.0 | absent |

These are not successes. They have no stage triple and no checker, and none of their time is apportioned.

## Partial-triple test

On mutated copies of a complete row, setting any one stage to null, or two of them, classifies as **partial**. Setting emission to 0.0 stays **complete**. The data contain no partial triple.

## Rounding residuals

- **Totals:** `total_cpu − (worker + checker)` is **0.000** on all 33 certified rows.
- **D20-09 table:** its corrected ranges, recomputed from the receipts, give a maximum residual of **0.000**.
- **Pre-route:** this is derived, never recorded, so its only uncertainty is the ±0.002 s bound above.

Six certified calls are over budget: 02298 v7k25 (staged) and five unstaged ones (02582 v7k25, 02798 v7k23 / v7k23t, 02870 v7k23 / v7k23t). For the unstaged ones no stage breakdown exists, and none is inferred.

## Reproduce

```sh
python3 -m experiments.claude_d21_12_stage_receipts
```
