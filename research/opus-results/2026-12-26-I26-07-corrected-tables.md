# I26-07 — Corrected reader tables, with a change log

Task (todo.md I26-07): after I26-01 through 04, provide a per-original replacement for H26-08 and the companion position counts. Compare every field against the frozen tables, list corrections by source, preserve all 22 unresolved labels separately and check the verdict subtotals. Keep metadata for rows outside the 312.

**Module and base.** [`experiments/claude_i26_07_corrected_tables.py`](../../experiments/claude_i26_07_corrected_tables.py) (`d3737648…`), base `629d68c1b`. It runs in under a second, and two runs gave byte-identical outputs. The frozen H26 tables are read and pinned, never rewritten.

**Inputs**, each pinned by full sha256:

- the frozen tables:
  - H26-08 `coverage.csv`, `coverage.json` and `unresolved.csv`;
  - H26-05 `originals.csv` and `interpretation.json`;
  - H26-04 `union.json`;
  - E25-05 `timing_companion.csv`;
- the P24-08 `unknowns.json`, the source of the 22 labels;
- the I26 results:
  - I26-01 `positions.csv`;
  - I26-02 `originals.csv`;
  - I26-03 `exclusions.csv` and `t19_15.csv`;
  - I26-04 `pairs.csv`.

## The replacement table

[`coverage.csv`](../../experiments/results/i26-07-corrected-tables/coverage.csv) has one row per checked original (312). It keeps every H26-08 column under the same name, with corrected values, and adds 16 columns:

| Group | New columns | Source |
|---|---|---|
| timing | `timing_category` (within 10 s / missing / unfinished only / completed over budget) | I26-03 |
| rows | `rows_all_sections`, `rows_fit`, `rows_over`, `rows_unfinished`, `sections_with_rows` | I26-01 (all 480 rows) |
| positions | `positions_verified`, `positions_selected_files`, `positions_selected_call`, `positions_other_call_identical`, `positions_different_files`, `positions_no_verified_record` | I26-02 |
| pairs | `explicit_pairs`, `explicit_pairs_outcomes`, `explicit_pairs_two_certified`, `explicit_pairs_qualifying` | I26-04 |

[`positions.csv`](../../experiments/results/i26-07-corrected-tables/positions.csv) gives the companion position counts per original. For every original, they are asserted equal to the frozen counts:

| Corrected count | Frozen count it equals |
|---|---|
| `positions_fit` | H26-05 `positions`, and the sum of E25-05 `positions_*` |
| `positions_selected_files` | H26-05 `matched` |
| `positions_selected_call` | E25-05 `positions_exact` |
| `positions_other_call_identical` | E25-05 `positions_same_run_tag` + `positions_other_run_bytes` |
| `positions_different_files` | E25-05 `positions_different_set` |
| `positions_no_verified_record` | E25-05 `positions_unsupported` |

## Change log

Every field of the 312 frozen H26-08 rows was compared with the corrected row. Every difference, and every corrected summary count, is listed in [`changes.csv`](../../experiments/results/i26-07-corrected-tables/changes.csv), 17 entries:

| Frozen table | Where | Frozen | Corrected | Source |
|---|---|---|---|---|
| H26-08 `coverage.csv` | `d9748eb30378b8eb` `timing_missing` | no timing row | **did not finish** | I26-01 / I26-03: nine K20-22 r1901 timeouts |
| H26-08 `coverage.csv` | `d9748eb30378b8eb` `comparison_observation` | missing: no row in the eight timing logs | **unavailable: only unfinished rows (9 timeouts; placeholders, no time)** | I26-01 / I26-03 |
| H26-08 `coverage.csv` | `comparison_observation` of 02401, 02583, 02807, 02871, 02895, 02903 | `… timeout 10.0` | `… timeout (printed 10.0 is a placeholder, no time)` | I26-04 / I26-05 |
| H26-08 `coverage.csv` | `comparison_observation` of 4779d39ea2f2b052, abd18d3ca409479a (copied K20-21 comparators) | `"cpu": "10.0"` on a timeout | `"cpu": "10.0 (placeholder, no time)"` | I26-04 / I26-05 |
| H26-05 `originals.csv` | column `matched` | summary label "252 matched positions" | the column is `positions_selected_files` (246); `positions_verified` (252) is given separately; **every value agrees** | I26-02 |
| H26-05 `interpretation.json` | `kinds['252 matched positions']` label | 252 matched positions | 246 selected-file positions (252 verified positions) | I26-02 |
| H26-04 `union.json` | `rows.total` | 399 | **480** | I26-01: r1901 (9) and T19-15 (72) not read |
| H26-04 `union.json` | `rows.by_class.failed` | 100 | **121** | I26-01: + 9 r1901 + 12 T19-15 timeouts |
| H26-04 `union.json` | fit rows outside the 312 | not counted | **60** | I26-01 / I26-03: T19-15 on AS9 inputs |
| H26-08 `coverage.json` | outside: `no timing row` | 93 (45 / 48) | **92 (45 / 47)** | I26-03 |
| H26-08 `coverage.json` | outside: `did not finish` | 3 (0 / 3) | **4 (0 / 4)** | I26-03 |

**Fields with no change in any of the 312 rows:**

- `id`, `source`, `verdict`;
- the three `answer_*` columns;
- `timing`, `timing_call`, `timing_clock_plus_checker`, `timing_logs`;
- `check`, `check_receipt`;
- `comparison`, `comparison_same_fields`, `comparison_qualifies`.

I26-05 found no printed time, total or flag to correct.

## Verdict subtotals (asserted)

| | Total | SAT | UNSAT |
|---|---:|---:|---:|
| Checked originals | 312 | 169 | 143 |
| Within 10 s | 215 | 123 | 92 |
| Missing (no row in the eight logs) | 92 | 45 | 47 |
| Unfinished only | 1 | 0 | 1 |
| Completed over budget | 4 | 1 | 3 |
| Reason: did not finish (overlapping) | 4 | 0 | 4 |
| Reason: timeout-only files (overlapping) | 2 | 0 | 2 |
| Reason: X251 other evidence (overlapping) | 5 | 1 | 4 |

**Position totals over the 312:**

- **Positions:** 282 fit, 252 verified, 246 with the selected files, 213 from the selected call.
- **Explicit pairs on the 312:** 24, none qualifying. `comparison_qualifies` is false in all 312 rows.

## Rows outside the 312

- **The 12 AS9 inputs** ([`outside_312.csv`](../../experiments/results/i26-07-corrected-tables/outside_312.csv)). Each row keeps its metadata: digest, manifest name, `n`, `k`, kind, and the manifest truth, labelled as not a checked answer. It also gives the rows, fit and timeout counts, and its three explicit pairs. They account for every position outside the 312 (asserted).
- **The 22 unresolved X251 cases** ([`unresolved.csv`](../../experiments/results/i26-07-corrected-tables/unresolved.csv)). This file is byte-identical to H26-08's (asserted). Each label equals P24-08's `truth` for that digest: 8 SAT, 14 UNSAT. None is in the 312, and the labels are not checked answers.

## Outputs

In `experiments/results/i26-07-corrected-tables/`:

| File | sha256 |
|---|---|
| [`coverage.csv`](../../experiments/results/i26-07-corrected-tables/coverage.csv) | `f06bbfcc…` |
| [`positions.csv`](../../experiments/results/i26-07-corrected-tables/positions.csv) | `5863ea8c…` |
| [`changes.csv`](../../experiments/results/i26-07-corrected-tables/changes.csv) | `f39dcc1c…` |
| [`outside_312.csv`](../../experiments/results/i26-07-corrected-tables/outside_312.csv) | `3eda2806…` |
| [`unresolved.csv`](../../experiments/results/i26-07-corrected-tables/unresolved.csv) | `3e80921e…` (= H26-08) |
| [`tables.json`](../../experiments/results/i26-07-corrected-tables/tables.json) | `fe2a8ce2…` |

## Limits

- **Joins of existing results only.** Nothing was solved, timed or replayed. The frozen H26 tables remain as they were; this table replaces them for readers.

Reproduce from the repository root: `python3 -B -m experiments.claude_i26_07_corrected_tables`.
