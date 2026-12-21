# F21-10: decision, checker and timeout status of the four deposits

Written by Opus (Claude Opus 5.5) for todo.md task F21-10. Base `b41ce2058`. Module `experiments/claude_f21_10_status_reconcile.py`; results in `experiments/results/f21-10-status-reconcile/run.json`.

## Sources

- **Calls and originals:** F21-04's per-original inventory.
- **Timing:** F21-01's call-level join for the D20 runs, plus the receipts of K20-21 and K20-22 joined by their own keys.

Nothing is rerun.

## Timing columns (kept separate)

| Column | Meaning |
|---|---|
| combined fit | worker + checker CPU from the **same receipt**, measured by a **serial** timer, ≤ 10 s |
| over budget | the same, > 10 s |
| exposed reading (fit / over) | K20-22's checker readings, taken by the threaded K20-22 timer, which is exposed to sibling overcharge (D21-04, E21-09). Listed, **never counted as a fit** |
| checker unavailable | a success whose run recorded no checker CPU |
| timeout | with or without leftover files; no total |

## Per deposit

| Deposit | Calls | Successes | SAT | UNSAT | Combined fit | Over budget | Exposed reading: fit / over | Checker unavailable | Timeout with files | Timeout without files |
|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|
| D20 | 90 | 81 | 44 | 37 | **41** | 12 | – | 28 | 9 | 0 |
| Y20-18 | 200 | 199 | 115 | 84 | 0 | 0 | – | 199 | 0 | 1 (02780) |
| K20-22 y2018 | 200 | 200 | 115 | 85 | 0 | 0 | 199 / 1 | 0 | 0 | 0 |
| K20-21 | 12 | 12 | 6 | 6 | **12** | 0 | – | 0 | 0 | 0 |

| Deposit | Originals with a success | Originals with a combined fit |
|---|---:|---:|
| D20 | 19 | 12 |
| Y20-18 | 199 | 0 |
| K20-22 | 200 | 0 |
| K20-21 | 4 | 4 |

## By original

| | Originals |
|---|---:|
| Union of successes | **220** (124 SAT, 96 UNSAT) |
| Successes in Y20-18 and K20-22 (same 200 IDs) | 199 |
| Successes in D20 and K20-21 (the R19-08 Skyscraper sources) | 3 |
| Any other pair | 0 |
| Success only in D20 / Y20-18 / K20-22 / K20-21 | 16 / 0 / 1 (02780) / 1 |
| **Originals with a validated combined fit** (serial timer, same receipt) | **16** (9 SAT, 7 UNSAT): 12 from D20, 4 from K20-21 |

**Notes.**

- The 41 D20 fits collapse to 12 originals (7 SAT, 5 UNSAT), as F21-01 and the evening review found. K20-21 adds 4 originals: the R19-08 Skyscraper sources, which are outside W6.
- These are fits recorded in their own trials. They are not a decision rate for W6, and no fit is moved between trials or deposits.
- K20-22's 199 exposed "fits" are not counted. Its timer could charge sibling processes (D21-04 flags 23 of these rows), and Y20-18 recorded no checker time at all.

## Reproduce

```sh
python3 -m experiments.claude_f21_10_status_reconcile
```
