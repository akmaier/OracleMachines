# F25-02 — Corrected timing fields, beside E25-05

Task (todo.md F25-02): correct the timing fields without overwriting E25-05. Keep the source field names, the original values and the pooled flag. Reconcile the 37 `total_cpu`, 211 `total` and 34 component-only rows, and the 9 / 203 / 3 split for the chosen calls. Report any difference at the printed precision. Test conflicting totals, a missing component, a swapped run and a zero field.

Script: [`experiments/claude_f25_02_timing_fields.py`](../../experiments/claude_f25_02_timing_fields.py), base `449fb491b`. It runs in about a second, and two serial runs gave byte-identical outputs. E25-05's files are pinned and left unchanged.

**Outputs**, in `experiments/results/f25-02-timing-fields/`:

| File | sha256 | Holds |
|---|---|---|
| [`timing_fields.csv`](../../experiments/results/f25-02-timing-fields/timing_fields.csv) | `ad743ad6…` | one row per position (282): the clock, checker and total fields under their source names and printed values, the component sum, total − sum, every other `*_cpu` field, the pooled flag, and E25-05's `total_cpu` cell |
| [`companion_totals.csv`](../../experiments/results/f25-02-timing-fields/companion_totals.csv) | `e54640ee…` | one row per chosen call (215), keyed like E25-05, with the source total field and value, E25-05's old cell and the correction |
| [`timing_fields.json`](../../experiments/results/f25-02-timing-fields/timing_fields.json) | `4a7ffb69…` | input and log pins, counts, precision, the 02582 / 02830 receipt runs and the controls |

**Inputs**, each pinned by full sha256:

- E25-05's `positions.csv`, `timing_companion.csv` and `companion.json`;
- E25-06's `fields.csv`;
- C25-05's positions;
- the Dec 25 evening audit;
- D25-02's history references.

Each log equals its D25-02 history revision and the evening audit's pin. Numbers are read as printed, using JSON decimals rather than floats, so `7.12` stays `7.12`.

## Fields by log

The clock is the field C25-05 uses: `worker_cpu` for D17-02, S19-02 and K20-20, and `cpu` elsewhere.

| Log | Clock | Total field | Positions | Chosen |
|---|---|---|---:|---:|
| `d17-02-budget/runs.jsonl` | `worker_cpu` | `total_cpu` | 5 | 3 |
| `s19-02-quiet/runs.jsonl` | `worker_cpu` | `total_cpu` | 27 | 6 |
| `k20-20-exit-records/runs.jsonl` | `worker_cpu` | `total_cpu` | 5 | 0 |
| `k20-21-r1908-fresh/run.json` | `cpu` | `total` | 12 | 4 |
| `k20-22-replay-cpu/run.json` (pooled) | `cpu` | `total` | 199 | 199 |
| `d17-01-ag1-repeats/runs.jsonl` | `cpu` | none | 8 | 2 |
| `r19-02-low-load/runs.jsonl` | `cpu` | none | 1 | 1 |
| `t19-15-23/run.json` | `cpu` | none | 25 | 0 |
| **Total** | | `total_cpu` 37 · `total` 211 · none 34 | **282** | **9 · 203 · 3** |

No row has both total fields.

**Reconciliation.** For all 248 logged totals, the total equals clock + `checker_cpu` exactly, as printed. There are 0 differences at the printed precision. The totals are printed to 3 places in 217 rows, 2 places in 24 and 1 place in 7; trailing zeros are dropped in the source.

**Components only.** For the 34 rows without a total, the sum is given in `component_sum` and the total cell stays empty.

**Other fields.** The 37 `worker_cpu` rows also carry `ag1_cpu`, `solve_cpu`, `emission_cpu` and `inprocess_verify_cpu`, some printed as `null`. These are kept as printed and are not part of the total. One of them, S19-02 line 37, prints `emission_cpu` as `0.0` in the source.

**Agreement with earlier tables.** All clock and checker values equal C25-05 and E25-05. E25-05's `total_cpu` cell equals the source wherever the source field is `total_cpu`, and is blank otherwise. E25-06's `exec_total` equals the source total under either name.

## The chosen calls

| Correction | Chosen calls |
|---|---:|
| Unchanged: `total_cpu`, copied by E25-05 | 9 |
| Filled: source field `total`, blank in E25-05 | 203 |
| No logged total: components only | 3 |

Of E25-05's 206 blank totals, 203 are filled from `total`. The other 3 rows have no logged total.

**Pooled flag.** It is unchanged: 199 chosen calls are pooled K20-22 readings, and 16 are serial.

**02582 and 02830.** These keep their S19-02 totals (8.317 s and 8.547 s). Their D17-02 receipt runs printed 12.156 s and 11.923 s, are over 10 s, and are not credited.

## Controls

Log controls change one row in a disposable copy of the original log. Companion controls change a copy of `companion_totals.csv`, which is then validated against the original logs.

The validator's rules:

- Clock and checker must be present and positive.
- A row may have at most one total field.
- A logged total must be positive and must equal clock + checker as printed.
- In a companion row, the run, tag, timing cells and pooled flag must equal the log at that row's own qualifying position.

| Control | Copy | Rejected with |
|---|---|---|
| Conflicting totals: `total_cpu` = `total` + 0.1 added (K20-22, 00003) | log | conflicting total fields; `total_cpu` 0.788 differs from the sum 0.688 by 0.100; companion row 00003 rejected |
| Missing component: `checker_cpu` removed (K20-21 `$.rows[2]`) | log | component missing; total 9.47 cannot be reconciled; companion row rejected |
| Swapped run: 02582 credited to its D17-02 receipt run | companion | run/tag D17-02 is not the log's S19-02 at the matched position |
| Swapped run: 02582 given its D17-02 receipt times (8.846 + 3.31 = 12.156) | companion | clock, checker, total and sum differ from the log (5.947, 2.37, 8.317) |
| Swapped run: 02582 and 02830 times crossed | companion | both rows: all four cells differ from the log |
| Zero field: `total` printed as 0 (K20-22, 00003) | log | `total` is 0, not a positive reading |
| Zero field: `checker_cpu` printed as 0.0 (R19-02, 02401) | log | `checker_cpu` is 0.0, not a positive reading |
| Zero field: the empty total of a components-only row written as 0 (02401) | companion | total `'0'` differs from the log `''` |

## Limits

- **These are historical readings.** The 199 K20-22 checker readings still combine work across processes, and pooling is carried as a flag, not resolved.
- **Sub-component fields are not reconciled.** The `worker_cpu` sub-fields are kept as printed and are not checked against `worker_cpu`.
- **No new runs.** No solver or checker was run and no timing was redone.

Reproduce from the repository root: `python3 -m experiments.claude_f25_02_timing_fields`.
