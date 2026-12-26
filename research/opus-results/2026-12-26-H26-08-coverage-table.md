# H26-08 — One coverage table for readers

**[08:00 review](2026-12-26-morning-review.md).** The archived CSV needs one classification correction. Input `d9748eb30378b8eb` has nine timeouts in K20-22 r1901. That leaves 92 originals without an observation, one observed only in timeouts and four over budget. The counts of checked answers, historical timings and qualifying pairs are unchanged.

Task (todo.md H26-08): after H26-04 through 07, join their outputs by digest. Separate replayable answers, historical timings, directly attributable checks and matched comparisons. Verify totals against the 312 checked originals. Report the 22 unresolved cases separately, and include one trace per verdict and one excluded example. Keep the raw logs and earlier reports unchanged.

**Module and base.** [`experiments/claude_h26_08_coverage_table.py`](../../experiments/claude_h26_08_coverage_table.py) (`451701ab…`), base `9aadde0ed`. It runs in under a second, and two runs gave byte-identical outputs.

**Inputs.** It reads only tables, each pinned by sha256:

- U24-08 `archive_table.csv` and the F25-08 `companion.csv`;
- H26-04 `log_originals.csv`;
- H26-05 `originals.csv`;
- H26-06 `outside.csv` and `x251_unavailable.csv`;
- H26-07 `comparators.csv`.

No raw log or earlier report is opened or rewritten.

**Outputs**, in `experiments/results/h26-08-coverage-table/`:

| File | sha256 | Holds |
|---|---|---|
| [`coverage.csv`](../../experiments/results/h26-08-coverage-table/coverage.csv) | `0bcf2167…` | **one row per checked original (312)**, with four separate groups of columns (below) |
| [`unresolved.csv`](../../experiments/results/h26-08-coverage-table/unresolved.csv) | `3e80921e…` | the 22 X251 misses without a checked file |
| [`coverage.json`](../../experiments/results/h26-08-coverage-table/coverage.json) | `04d3047c…` | the totals, the two traces, the excluded example and the file digests |

## The four columns, kept apart

| Group | Columns | Source |
|---|---|---|
| **Replayable answer** | `answer_replayed`, `answer_evidence`, `answer_record` | U24-08: all 312 replayed in the Dec 24 noon review; strongest evidence class and first record |
| **Historical timing** | `timing`, `timing_call`, `timing_clock_plus_checker`, `timing_logs`, `timing_missing` | F25-08 selected call within 10 s (pooled or serial), H26-04 logs with a matched position, H26-06 missing conditions |
| **Directly attributable check** | `check`, `check_receipt` | H26-05: whether the timing call is the receipt's own call or a call with equal bytes |
| **Matched comparison** | `comparison`, `comparison_observation`, `comparison_same_fields`, `comparison_qualifies` | H26-07: comparator kind and closest observation; same required fields; qualifying pair |

A row can have a replayable answer without a timing, and a timing without a comparison. No column implies another.

## Totals (all asserted)

| | Total | SAT | UNSAT |
|---|---:|---:|---:|
| **Checked originals, answer replayed** | **312** | **169** | **143** |
| Timing within 10 s, serial | 16 | 9 | 7 |
| Timing within 10 s, pooled | 199 | 114 | 85 |
| **Timing within 10 s, total** | **215** | **123** | **92** |
| No timing within 10 s | 97 | 46 | 51 |
| ↳ no row in the eight timing logs | 93 | 45 | 48 |
| ↳ observed, over 10 s | 4 | 1 | 3 |
| Check: receipt from the same call | 213 | 123 | 90 |
| Check: receipt by content (another call, equal bytes) | 2 | 0 | 2 |
| Comparison: paired, same run | 3 | 3 | 0 |
| Comparison: other arm, same log, unpaired | 9 | 4 | 5 |
| Comparison: copied into the row (other run) | 4 | 2 | 2 |
| Comparison: **missing** (every pooled reading) | 199 | 114 | 85 |
| Comparison with the same required fields (no exit) | 12 | 7 | 5 |
| **Qualifying matched comparison** | **0** | **0** | **0** |

**How the totals reconcile:**

- 215 + 97 = 312, and every digest appears exactly once.
- 213 + 2 = 215 timing calls.
- 3 + 9 + 4 + 199 = 215 comparisons, and the 97 untimed rows have no comparison.

The other missing-timing conditions overlap with these two (H26-06): did not finish 3, timeout-only files 2, X251 other evidence 5.

## The 22 unresolved cases

**These are kept out of the 312.** They are P24-08's X251 misses without a checked file, labelled 8 SAT and 14 UNSAT. None of them is among the 312 by digest. In [`unresolved.csv`](../../experiments/results/h26-08-coverage-table/unresolved.csv), each row lists the digest, the label, `checked_answer: none (no checked file)`, and timing and comparison `unavailable`. The labels are not checked answers.

## One trace per verdict

**SAT 02401** (`99dd29fe…`):

| Group | Link |
|---|---|
| Answer | replayed (Dec 24 noon); evidence: input digest in the producing row, `r19-02-low-load/runs.jsonl line 1 $.sha256` |
| Timing | serial, `r19-02-low-load/runs.jsonl line 1 $`, clock + checker 4.902. Its only matched position. In D17-01, D17-02, K20-20 and S19-02 its rows did not finish (8, 1, 1, 1), and R19-02 has 7 more such rows. |
| Check | receipt from the same call: R19-02 `02401_p0_v7k23`; record `$.records['99dd29fe…']` |
| Comparison | paired, same run: R19-02 line 2, arm `v7k25`, timeout (10.0). The required fields match, but there is no exit record, so the pair does not qualify. |

**UNSAT 02774** (`8b47d0d7…`):

| Group | Link |
|---|---|
| Answer | replayed; evidence: table + check, `s19-02-quiet/runs.jsonl line 11 $` (AG1 ledger) |
| Timing | serial, `s19-02-quiet/runs.jsonl line 11 $`, clock + checker 6.693. Three matched S19-02 positions. In D17-02 and K20-20 its rows did not finish (3 each). |
| Check | receipt from the same call: S19-02 `02774__v7k23`; record `$.records['8b47d0d7…']` |
| Comparison | same log, unpaired: S19-02 line 12, arm `v7k23t`, certified at 6.093 (+ 0.624). The fields match, but the observation is not paired and there is no exit, so it does not qualify. |

## One excluded example

**SAT 01257** (`1a6f8c77…`) has a checked answer but no timing within 10 s:

- **Answer:** replayed. Its evidence is a table only, at `k20-22-replay-cpu/run.json $.y2018.rows[45]` (K20-22, W6).
- **Timing:** none within 10 s. Its only row in the timing logs is that same K20-22 row, where cpu 8.437 + checker 1.698 = 10.135 is over budget, so `timing_missing` is `over 10 s`.
- **Check and comparison:** there is no timing call to attribute, so neither applies.

It is one of the four originals that were observed and are over budget. The other 93 untimed originals have no row in any of the eight timing logs.

## Limits

- **Historical records and existing replays only.** No producer, solver or checker was run, and nothing was timed.
- **The comparison column carries H26-07's rule unchanged.** No pair qualifies, and that is reported as such.

Reproduce from the repository root: `python3 -B -m experiments.claude_h26_08_coverage_table`.
