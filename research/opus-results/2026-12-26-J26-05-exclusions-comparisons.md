# J26-05 — The 97 exclusions and the comparison descriptions, traced to raw rows

Task (todo.md J26-05): reconcile the missing reasons, logs and observation text with the historical rows. Distinguish the nine r1901 timeouts, overruns, unpaired calls and values copied from other runs. Reject an invented comparison or an erased timeout.

**Module and base.** [`experiments/claude_j26_05_exclusions_comparisons.py`](../../experiments/claude_j26_05_exclusions_comparisons.py) (`32a0cdfc…`), base `b747e1b30`. It runs in about 1 s. Two runs gave byte-identical outputs. The I26-07 `coverage.csv` is pinned and read only.

**Rebuilt from the raw rows,** not from the table:

- **The eight history-pinned logs,** read with I26-01 `history` and `census` and I26-04 `raw_rows`. Both modules are imported unchanged with their sha256 pinned.
- **Pinned records:**
  - the U24-08 archive and its `timeout_only` flag;
  - the P24-08 categories;
  - the F25-08 recorded calls;
  - the AS9 manifest and the Q24-08 reconcile.

Every row is checked on ten columns: `timing_missing`, `rows_all_sections`, `rows_fit`, `rows_over`, `rows_unfinished`, `sections_with_rows`, `comparison`, `comparison_observation`, `comparison_same_fields` and `comparison_qualifies`.

## The 97 exclusions

These are the originals without an F25-08 recorded call.

| Field | Rebuilt as |
|---|---|
| category | missing (no row) / unfinished only (only timeouts or deadlines) / completed over budget |
| `timing_missing` | In this fixed order: "no timing row" (no row), "over 10 s" (a completed row over budget), "did not finish" (an unfinished row), "timeout-only files" (U24-08 `timeout_only`), "X251: other evidence" (P24-08 "other completed evidence") |
| row counts and `sections_with_rows` | Counted per class over all 480 positions |
| `comparison_observation` | "missing: no row in the eight timing logs"; for the unfinished-only input, its timeout and deadline counts with the placeholder note; for an overrun, **every** over row in log order as `<position> <clock field> <clock> + checker <checker> = <decimal sum>` |
| `comparison`, flags | "not applicable (no timing call)", False, False |

**Result: all 97 agree.**

| Category | Total | SAT | UNSAT |
|---|---:|---:|---:|
| missing | 92 | 45 | 47 |
| unfinished only | 1 | 0 | 1 |
| completed over budget | 4 | 1 | 3 |

The overlapping reasons are: no timing row 92, over 10 s 4, did not finish 4, timeout-only files 2, X251 other evidence 5. Per-input reasons and the rows behind them are in [`exclusions.csv`](../../experiments/results/j26-05-exclusions-comparisons/exclusions.csv) (`7c776cc2…`).

### The nine r1901 timeouts

`d9748eb30378b8eb` is the only unfinished-only input. All nine of its rows are in K20-22 `r1901.rows`: three each for v7k23, v7j and v7k23t, in rotated order. Every one is a timeout with printed clock 10.0 and no checker cost. The table's text, "only unfinished rows in the eight logs (9 timeouts, 0 deadlines; printed 10.0 placeholders, no time)", is rebuilt exactly. Its reason is "did not finish", not "no timing row". The nine positions are listed in [`traced.json`](../../experiments/results/j26-05-exclusions-comparisons/traced.json) (`93a34c9e…`).

### All 17 overruns of the 480 rows

All 17 are on checked originals.

| Original | Recorded call within 10 s? | Over rows (clock + checker) |
|---|---|---|
| 01257 | no (excluded) | K20-22 y2018[45]: 10.135 |
| 02298 | no (excluded) | S19-02 line 3: 11.148 |
| 02798 | no (excluded) | S19-02 lines 17, 18: 10.158, 10.897 |
| 02870 | no (excluded) | R19-02 lines 9, 12, 13, 16: 10.847, 11.755, 11.77, 11.740; S19-02 lines 24, 25: 11.765, 12.024 |
| 02582 | yes | D17-02 line 6: 12.156; K20-20 lines 5, 6: 12.933, 11.629; S19-02 line 7: 11.359 |
| 02830 | yes | D17-02 line 21: 11.923; K20-20 lines 21, 22: 11.275, 11.708 |

The 10 overruns on the four excluded originals are each listed in their `comparison_observation`, with sums rebuilt as decimals. The other 7 belong to 02582 and 02830, which also have a recorded call within 10 s. They do not change those originals' timing.

## The 215 comparison descriptions

H26-07's rule is applied to the raw rows of the call's own log:

| Kind | Raw condition | Originals |
|---|---|---:|
| paired, same run | another arm on the same digest in the same log with the same pair index | 3 (02401, 02807, 02903) |
| other arm, same log (unpaired) | another arm on the same digest in the same log, no common pair index | 9 |
| copied into the row (other run) | neither of the above, and the row itself carries `ag1` / `ag1_cpu` / `ag1_route` / `r19_08` / `t19_24` from earlier runs | 4 (K20-21) |
| missing | none of these | 199 (all K20-22 y2018, pooled, single arm) |

**Choice of observation.** Each original with another arm has several candidates: 4 other-arm rows for each paired input, and 2 for each unpaired input, 18 in all. The observation names the first candidate with the most required fields (clock, result, load and, for a certified row, checker cost, then exits on both sides). It is rendered as `<position> <arm> <result> <clock>`, and a timeout clock appears as "(printed 10.0 is a placeholder, no time)". `comparison_same_fields` and `comparison_qualifies` are rebuilt from the same candidate. No pair qualifies, because no row records an exit.

**Copied values.** These are rendered from the K20-21 row's own `r19_08` and `t19_24` fields, with a timeout's 10.0 marked as a placeholder. They are values from earlier runs, not observations of the K20-21 run, which is why their kind keeps them apart from pairs.

**Result: all 215 agree.** Each call, its other-arm candidates, the chosen row and any copied fields are in [`comparisons.csv`](../../experiments/results/j26-05-exclusions-comparisons/comparisons.csv) (`c9ccbba0…`).

## Controls on temporary copies

Each case copies the I26-07 directory and edits `coverage.csv` in the copy. The real directory was hashed before and after and did not change. See [`controls.json`](../../experiments/results/j26-05-exclusions-comparisons/controls.json) (`b732ff7a…`).

| Case | Result | First reason |
|---|:---:|---|
| unchanged copy | pass | — |
| **invented comparison:** 00003 (pooled, one arm) given an unpaired other-arm certified observation | reject | `comparison: table 'other arm, same log (unpaired)'; records 'missing'` |
| **invented comparison:** exclusion 02870 marked "paired, same run" | reject | `records 'not applicable (no timing call)'` |
| **invented comparison:** 4779d39e's copied K20-21 values shown as a same-run pair | reject | `records 'copied into the row (other run)'` |
| **erased timeout:** d9748eb3 shown as missing (r1901 dropped) | reject | `timing_missing: table 'no timing row'; records 'did not finish'`, plus the observation |
| **erased timeout:** "did not finish" dropped from 02870 | reject | `timing_missing: table 'over 10 s;X251: other evidence'; records 'over 10 s;did not finish;X251: other evidence'` |
| **erased timeout:** 02401's comparator timeout shown as `timeout 10.0` | reject | `comparison_observation` disagrees |
| **erased timeout:** a copied K20-21 timeout shown as `"cpu": "10.0"` | reject | `comparison_observation` disagrees |
| erased comparison: 02582's other-arm observation removed | reject | `comparison: table 'missing'; records 'other arm, same log (unpaired)'` |
| overrun dropped: 02870's last S19-02 row removed from the text | reject | `comparison_observation` disagrees |
| overrun re-summed: 01257 10.135 shown as 9.135 | reject | `comparison_observation` disagrees |

## Limits

- **Comparison kinds follow H26-07's rule.** One difference: the other-arm match uses the input digest instead of the printed id or name. On these logs the two give the same matches.
- **Observation text is checked, not its meaning.** The comparison descriptions are checked as text rebuilt from raw rows. No comparison qualifies, and none supports a speedup claim.
- **Nothing new was run.** No solving or timing.

Reproduce from the repository root: `python3 -B -m experiments.claude_j26_05_exclusions_comparisons`.
