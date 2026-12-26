# J26-02 — Selected time and clock type on every original

Task (todo.md J26-02): derive the printed sum, the serial or pooled label and the timing category from the recorded call and receipts. Check the blank fields on all exclusions. Reject 4.902 changed to 14.902, a false clock type and a default timeout value.

**Module and base.** [`experiments/claude_j26_02_selected_times.py`](../../experiments/claude_j26_02_selected_times.py) (`0f6b106a…`), base `57e5eb727`. It runs in about 1 s. Two runs gave byte-identical outputs. The I26-07 `coverage.csv` (pinned) is read only.

**Inputs,** each pinned by sha256:

- **The eight logs,** through I26-01 `history` and `census` (module pinned).
- **The archive:** the U24-08 archive table, the AS9 manifest and the Q24-08 reconcile.
- **Recorded calls and receipts:**
  - F25-08 `companion.csv`, the recorded call per original;
  - I26-02 `positions.csv`, which says which fit positions carry the selected files.
- **Producers:** B25-06 `clock_scope.json`, which gives each log's producing driver and commit. The driver sources themselves are read with `git show` at those commits.

## How each field is derived

| Field | Derivation (never from the table) |
|---|---|
| `timing_call` | F25-08's position for the original. It must be a raw fit row on the original's digest. |
| `timing_clock_plus_checker` | The raw row's printed clock + checker CPU, added as decimals. It must be below 10 and must equal F25-08's component sum and, where printed, its logged total. F25-08's clock field and value must equal the raw ones. |
| serial or pooled (in `timing`) | From the driver at the log's own commit: a section is pooled when its calls are submitted to an executor. |
| `timing_logs` | The logs holding a fit position with the selected files (I26-02, "verified, selected files, …"). This is what H26-04 called "matched". Each such position is confirmed as a raw fit row on the digest. |
| `timing_category` | "within 10 s" for a recorded call. Otherwise, from the raw rows: missing (no row), unfinished only (only timeouts or deadlines), or completed over budget (completed only over 10 s). |
| exclusions | `timing` is "none within 10 s". `timing_call`, `timing_clock_plus_checker` and `timing_logs` are blank. `timing_missing` names exactly the raw conditions: "no timing row" iff there is no row, "over 10 s" iff a completed row is over budget, and "did not finish" iff an unfinished row exists. The other reasons (X251 other evidence, timeout-only files) pass through to J26-05. |

### Clock type from the drivers

| Log | Commit | Driver | Executor in the section's code | Clock |
|---|---|---|---|---|
| `k20-22-replay-cpu/run.json` y2018 | `e990a4ff9` | `claude_k20_22_replay_cpu.py` | line 96: `with ThreadPoolExecutor(3) as ex:` | **pooled** |
| `k20-22-replay-cpu/run.json` r1901 | `e990a4ff9` | same | none | serial |
| `d17-01-ag1-repeats`, `d17-02-budget`, `k20-21-r1908-fresh`, `r19-02-low-load`, `s19-02-quiet` | their own | per B25-06 | none | serial |

This agrees with B25-06's per-log `pooled` flag and with F25-08's reading for every one of the 215 recorded calls. See [`drivers.json`](../../experiments/results/j26-02-selected-times/drivers.json) (`8f43e11b…`), which records each driver's sha256 at its commit.

## Result

**All 312 rows agree with the records.** In every row, each of `timing`, `timing_call`, `timing_clock_plus_checker`, `timing_logs` and `timing_category` equals the derived value, and every derivable reason in `timing_missing` matches.

| Timing | Originals | SAT | UNSAT |
|---|---:|---:|---:|
| within 10 s, pooled | 199 | 114 | 85 |
| within 10 s, serial | 16 | 9 | 7 |
| **within 10 s** | **215** | 123 | 92 |
| missing | 92 | 45 | 47 |
| unfinished only | 1 | 0 | 1 |
| completed over budget | 4 | 1 | 3 |

- **Selected sums** run from 0.648 (00564) to 9.777 (`abd18d3ca409479a`). The next highest are 9.678 (`992c071e…`) and 9.673 (01463).
- **Exclusions:** all 97 have blank timing values. Their derivable reasons agree with the raw rows.

Per-original values are in [`originals.csv`](../../experiments/results/j26-02-selected-times/originals.csv) (`672a95e4…`). Each row gives the source field name, clock, checker and raw row counts.

**`timing_logs` covers selected-file matches only.** Five originals (02583, 02807, 02871, 02895 and 02903) also have fit rows in K20-20 (1 each) and T19-23 (5 each). None of those 30 positions has a verified record (I26-02), so the column correctly omits both logs. It names the logs with a selected-file match, not every log with a fit row.

## Controls on temporary copies

Each case copies the whole I26-07 directory and edits `coverage.csv` in the copy. The real directory was hashed before and after and did not change. See [`controls.json`](../../experiments/results/j26-02-selected-times/controls.json) (`5c3accd1…`).

| Case | Result | First reason |
|---|:---:|---|
| unchanged copy | pass | — |
| **02401 sum 4.902 → 14.902** | reject | `timing_clock_plus_checker: table '14.902', records '4.902'` |
| **false clock type:** 02401 (R19-02, serial driver) labelled pooled | reject | `timing: table 'within 10 s, pooled', records 'within 10 s, serial'` |
| **false clock type:** 00003 (K20-22 y2018, `ThreadPoolExecutor(3)`) labelled serial | reject | `timing: table 'within 10 s, serial', records 'within 10 s, pooled'` |
| **default timeout value:** d9748eb3 (only r1901 timeouts) given 10.0 as its sum | reject | `timing_clock_plus_checker: table '10.0', records ''` |
| **default timeout value:** d9748eb3 given its first r1901 timeout as the selected call, 10.0, "within 10 s, pooled" and a timing log | reject | wrong `timing`, `timing_call`, `timing_clock_plus_checker` and `timing_logs` |
| exclusion 01257 (completed over budget) given a sum of 9.999 | reject | `timing_clock_plus_checker: table '9.999', records ''` |
| exclusion 01257: "over 10 s" replaced by "did not finish" | reject | derivable reasons disagree with the raw rows |
| 02401 selected call blanked | reject | `timing_call: table '', records 'r19-02-low-load/runs.jsonl line 1 $'` |

## Limits

- **The clock type is a property of the producer.** "Pooled" means the driver ran three calls at a time in one parent process. It says nothing about how much the CPU readings were affected.
- **Fields in scope.** Only the timing fields are checked here. Pair and comparator endpoints are J26-01; row identity, summary counts and the non-derivable reasons are J26-03 to J26-05.
- **Nothing new was run.** No solving or timing; the drivers are read as source text only.

Reproduce from the repository root: `python3 -B -m experiments.claude_j26_02_selected_times`.
