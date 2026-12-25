# E25-05 — Explicit timing receipts for the 215 timed originals

Task (todo.md E25-05): give a companion file with the selected receipt and at least one matched qualifying invocation per original. Separate exact run and producer-tag matches from equal bytes in another call. Verify 02582 and 02830 against the original clocks, and reject transfers of time across runs.

Script: [`experiments/claude_e25_05_timing_companion.py`](../../experiments/claude_e25_05_timing_companion.py), base `907b5aae5`. It runs in about 6 s, and two runs give byte-identical output.

**Outputs**, in `experiments/results/e25-05-timing-companion/`:

| File | Rows | sha256 | Holds |
|---|---:|---|---|
| [`timing_companion.csv`](../../experiments/results/e25-05-timing-companion/timing_companion.csv) | 215 | `00b463cd…` | per timed original: receipt (file, path, run, call); best matched qualifying position (class, run, tag, log position, clock class, recorded final CPU, literal `total_cpu` where present, verified record); count of its positions per class |
| [`positions.csv`](../../experiments/results/e25-05-timing-companion/positions.csv) | 282 | `44a78233…` | every qualifying position: class, run, tag, log, clock class, exit, final CPU, checker CPU, total CPU, fits_10s, verified record |
| [`companion.json`](../../experiments/results/e25-05-timing-companion/companion.json) | — | `a3ae9f58…` | input pins, counts, the 02582 / 02830 clock check, validation and controls |

**Inputs**, each pinned by full sha256:

- the C25-07 manifest (receipts);
- C25-05's positions (log, clock class, final CPU);
- P24-08's 282 calls;
- the Dec 23 evening review's verified records;
- D25-06's records;
- the afternoon audit;
- D25-02's history references.

Producer tags come from the unchanged noon review module, whose stdout must equal its `audit.json`.

**Reading empty totals.** The [evening review](2026-12-25-evening-review.md) found that these CSVs read only `total_cpu`. Of the 282 positions, 37 have this field, 211 use `total` and 34 have only component readings. Among the 215 chosen calls the counts are 9, 203 and 3. E25-06’s `exec_total` preserves both spellings. The 199 pooled readings remain pooled.

## Classes

A position is supported only by a verified record with the same **run, producer tag and input digest**. The classes keep exact identity apart from equal bytes:

| Class | Meaning | Positions | Originals with one |
|---|---|---:|---:|
| `exact` | same run and tag as the selected receipt, same set of role digests | 213 | 213 |
| `same_run_tag` | same run, another tag, same set | 18 | 8 |
| `other_run_bytes` | another run, same set: equal bytes in another call | 15 | 7 |
| `different_set` | verified, but another set of role digests | 6 | 3 |
| `unsupported` | no verified record for that run, tag and digest | 30 | 5 |

The position counts equal the afternoon audit's timing counts (asserted).

**The matched invocation.** For each original, the companion names one matched qualifying invocation:

- the first `exact` position if there is one;
- otherwise `same_run_tag`;
- otherwise `other_run_bytes`.

Within a class, the receipt's own tag comes first. The result:

| Match | Clock | Originals |
|---|---|---:|
| exact | pooled, no exit (K20-22) | 199 |
| exact | serial, no exit | 14 |
| other_run_bytes | serial, no exit (S19-02) | 2: 02582, 02830 |

So every one of the 215 has a matched qualifying invocation. Only 213 match their receipt's own call, as the afternoon audit found.

## 02582 and 02830 against the original clocks

Both receipts are D17-02 calls. Their lines were read from `d17-02-budget/runs.jsonl` and `s19-02-quiet/runs.jsonl` in the working tree. Each was also read from the history revision recorded by D25-02, and the two versions are identical (asserted).

| Input | Tag | Log | Line | Result / replay | Worker CPU | Checker CPU | Total CPU | fits_10s |
|---|---|---|---:|---|---:|---:|---:|---|
| 02582 | `02582__v7k23t` | D17-02 (receipt) | 6 | certified / cert:ok | 8.846 | 3.31 | **12.156** | false |
| | | S19-02 (match) | 6 | certified / cert:ok | 5.947 | 2.37 | **8.317** | true |
| 02830 | `02830__v7k23` | D17-02 (receipt) | 21 | certified / cert:ok | 9.942 | 1.981 | **11.923** | false |
| | | S19-02 (match) | 21 | certified / cert:ok | 7.12 | 1.427 | **8.547** | true |

**What this shows:**

- No D17-02 position of either original is among the 282 qualifying positions.
- The companion's matched clock is the S19-02 position's own: final CPU 5.947 / 7.12, total 8.317 / 8.547.
- The totals equal the afternoon audit's `same_tag_different_run` values.

**Time does not transfer.** The S19-02 calls are separate executions that produced the same bytes. They support the timing classification of the input. They do not make the D17-02 receipt calls fit ten seconds.

## Validation and controls

A validator re-derives each companion row from the positions and records. It checks that:

- the position is a qualifying position of that original;
- its run and tag are the ones recorded at that position;
- the clock is the one recorded at that position;
- the class is one of the three same-set classes;
- an `exact` claim has the receipt's own run and tag.

All 215 rows pass. Each control is a changed copy of a row, and each is rejected:

| Control | Rejection |
|---|---|
| Transfer: 02582's S19-02 clock claimed for its D17-02 receipt call (run set to D17-02, class `exact`) | `position belongs to S19-02 02582__v7k23t, not D17-02 02582__v7k23t` |
| Relabel: 02807's D17-02 `02807__v7k25` position (equal bytes; the receipt is D17-01) claimed as `exact` | `exact match claimed for another run or tag` |
| Different set: `a2e7b37318bada8d`'s K20-21 `a2e7b37318bada8d_2` position offered as the match | `position is different_set` |

## Limits

- **No timing was redone.** The clocks are those recorded in the logs, and pooled K20-22 readings stay pooled, unattributed to individual calls.
- **`final_cpu` is C25-05's recorded field** (`worker_cpu` for D17-02, S19-02 and K20-20; `cpu` elsewhere). Total CPU is listed only where the log records it.
- **Support means a verified record with the same identity at that position.** The 30 unsupported positions and the 6 with different sets are kept in `positions.csv`, but never used as a match.

Reproduce from the repository root: `python3 -m experiments.claude_e25_05_timing_companion`.
