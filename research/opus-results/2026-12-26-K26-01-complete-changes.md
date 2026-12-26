# K26-01 — The complete 23-entry change log

Task (todo.md K26-01): supply the complete 23-entry change log as a companion. Derive the six omissions from the archived rows and H26-04. Preserve all 17 correct entries and the four original data CSVs. Rebuild the summary on a temporary copy. Check all 23 differences in both directions and require no J26-07 omission notices.

**Module.** [`experiments/claude_k26_01_complete_changes.py`](../../experiments/claude_k26_01_complete_changes.py) (`467fca4f…`), base `f9b26c27f`. It imports J26-06 (`6aa6744d…`) and I26-01 (`1c57e3e4…`) unchanged and runs the J26-07 reader (`23970de7…`) as a subprocess. All three are pinned by sha256. The run takes about 7 s, and two runs gave byte-identical outputs.

**Outputs** in [`experiments/results/k26-01-complete-changes/`](../../experiments/results/k26-01-complete-changes/):

| File | sha256 | Content |
|---|---|---|
| `changes.csv` | `5774895a…` | the 23 entries, same header as I26-07 |
| `tables.json` | `12b376bd…` | the I26-07 manifest with `changes` and the `changes.csv` digest rebuilt |
| `verification.json` | `3a94a684…` | the derivation, both-direction check, reader runs and 24 controls |

**What the companion contains.** It replaces only I26-07's `changes.csv` and `tables.json`. The four data CSVs (`coverage.csv`, `positions.csv`, `outside_312.csv`, `unresolved.csv`) are not copied. The companion manifest pins them under the same digests as I26-07, and the run asserts those digests are unchanged. To read the complete tables, combine the four I26-07 CSVs with the two companion files.

## The six added entries

They are derived in two independent ways:

- **Frozen values** are read directly from the frozen H26-04 `union.json` by field path. They agree with J26-06's rebuild over the 399 rows H26-04 read, which reproduces the frozen file exactly.
- **Corrected values** are J26-06's rebuild over all 480 rows of the eight logs (I26-01 census).

Each explanation is generated from the positions that cause the change, not written by hand.

| Field | Frozen | Corrected | Source (generated) |
|---|---:|---:|---|
| `log_originals.by_status.failed` | 19 | 20 | new (log, original) pair k20-22-replay-cpu/run.json r1901.rows × d9748eb30378b8eb, only 9 timeout rows, status failed |
| `log_originals.pairs` | 260 | 261 | + 1 pair (the same); the other 72 unread rows (T19-15) are outside the 312 |
| `outside_union.not_observed_in_any_log.UNSAT` | 48 | 47 | d9748eb30378b8eb (UNSAT) now has rows in k20-22 r1901.rows; UNSAT count |
| `outside_union.not_observed_in_any_log.total` | 93 | 92 | the same; total count |
| `outside_union.observed_detail.d9748eb30378b8eb` | absent | `{"k20-22-replay-cpu/run.json": {"failed": 9, "status": "failed"}}` | 9 timeout rows in k20-22 r1901.rows and no other log row |
| `rows.by_reason.failed: timeout` | 71 | 92 | + 9 K20-22 r1901 timeouts + 12 T19-15 timeouts (rows H26-04 did not read) |

**Facts the run asserts:**

- Exactly one (log, checked original) pair is new: the 81 unread rows add a pair only for d9748eb3 (UNSAT).
- That original had no row in the 399 rows H26-04 read.
- All 9 of its rows are timeouts.
- None of the 72 T19-15 rows is on a checked original.

**Placement.** The six entries are inserted after the last existing H26-04 entry, so entries for the same table stay together. The 17 I26-07 entries are unchanged and in their original order. Their `source` text is kept verbatim, including explanations shared by several entries (one by 8, two by 2 each). Every added explanation is distinct, giving 14 distinct explanations in all.

## Checks on the rebuilt copy

The summary is rebuilt on a temporary copy of I26-07. Only `changes.csv` and two parts of `tables.json` were replaced: `changes` (`total` 23, `by_source` with 14 explanations, `by_field` with 15 fields) and `files["changes.csv"]`. The run asserts that every other key of `tables.json`, including the other four file digests, is unchanged.

| Check | Result |
|---|---|
| J26-06, both directions | 23 actual differences, 23 entries; each difference has exactly one entry with both values, and every entry is an actual difference. All five kinds (omitted, repeated, wrong old, stale digest, substantive) are empty. |
| J26-07 reader on the companion copy | exit 0, every stage OK, **no `note: known` line** |
| J26-07 reader on the unchanged I26-07 directory | exit 0, six `note: known (J26-06)` lines (unchanged) |
| I26-07 directory | all six digests are unchanged before and after the run |

**Controls.** Each of the six added entries was altered in four ways on further copies, with the summary rebuilt each time: removed, repeated, given a wrong frozen value, or given a wrong corrected value. J26-06 reports each of the 24 copies under exactly one kind: omitted, repeated, wrong old or substantive.

## Limits

- **The J26-07 reader cannot tell a complete log from a partial one.** Removing one of the six entries gives J26-06 "omitted". J26-07 would still print it as a known note and exit 0, because its list of known omissions is pinned. Separating the legacy 17-entry log from the complete 23-entry one is K26-06's task.
- **Explanations are checked as written, not bound to their causes.** J26-06 compares counts of explanations, not which explanation belongs to which entry. Binding each entry to its source is K26-03.
- **The task label is unchanged.** `tables.json` still says `task: I26-07`, because the reader checks that wording. This file is the companion record of what changed.

Reproduce from the repository root with Git history available:

```sh
python3 -B -m experiments.claude_k26_01_complete_changes
```
