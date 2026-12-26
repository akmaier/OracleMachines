# I26-05 — Each printed time against its total, its flag and the 10 s line

Task (todo.md I26-05): review the 17 overruns and all under-budget rows closest to 10 seconds. Check stored flags against decimal component sums and logged totals. List rounding ambiguities only where the producer's precision supports them. Confirm no timeout placeholder qualifies. Use no new measurements.

**Module and base.** [`experiments/claude_i26_05_printed_times.py`](../../experiments/claude_i26_05_printed_times.py) (`af0faab3…`), base `a5ea082b8`. It runs in about 1 s, and two runs gave byte-identical outputs.

**Inputs.**

- **Positions:** I26-01 `positions.csv` (`fdb35a9c…`) for each position's class and label.
- **Selected calls:** F25-08 `companion.csv` (`1f4c2073…`), the 215 selected calls.
- **The eight logs:** read at their history-pinned blobs through I26-01 (`1c57e3e4…`) and I26-04's `raw_rows()` (`d8a3c81f…`), both imported unchanged with their sha256 pinned.
- **Producer source text:** the lines that fix the printed precision are read as text and asserted present. Nothing is run.

## The producers' precision

| Producer | What it prints |
|---|---|
| K20-22 (`claude_k20_22_replay_cpu.py`) | `cpu = round(…, 3)`; `total = round(cpu + checker_cpu, 3)`; `fits_10s = total <= 10.0` (and replay ok) |
| D17-02, K20-20 | `total_cpu = round(worker_cpu + checker_cpu, 3)`; `fits_10s = total_cpu <= 10.0` (and replay ok) |
| D17-01, T19-15-23 | CPU from `getrusage`, `round(…, 3)` |
| K20-21, R19-02 | the K20-22 helper for replay and checker CPU (module docstrings) |
| S19-02 | the producer is not in `experiments/` under its task name, so precision is read from the printed values only: no value has more than three decimals |

**What follows from this.** Every CPU value is printed to 0.001 s. The logged total and the flag are computed from the already rounded values. So for each row, the flag follows from the printed numbers. The unknown unrounded sum lies within 0.001 of the printed sum (two terms, each within 0.0005). **The 10 s decision is open only when |printed sum − 10| ≤ 0.001.**

## The certified rows (359)

| Check | Rows | Result |
|---|---:|---|
| Printed clock + checker (Decimal) vs logged `total` (K20-21, K20-22) | 212 | all equal |
| vs logged `total_cpu` (D17-02, K20-20, S19-02) | 49 | all equal |
| No logged total (D17-01, R19-02, T19-15, T19-23) | 98 | decided by the printed sum |
| Stored `fits_10s` vs printed sum ≤ 10 | 261 (248 true, 13 false) | all agree |
| No stored flag | 98 | |
| More than three decimals in any printed CPU value | 0 | |
| **Rounding ambiguities**, \|sum − 10\| ≤ 0.001 | **0** | none to list |
| Printed components (`solve_cpu` + `emission_cpu` + `inprocess_verify_cpu`) vs the clock | 13 (S19-02) | the components are always 0.921 to 5.944 below `worker_cpu`, so they do not add up to the clock. Every total uses the clock, not the components. |

**The nearest rows on either side of the line:**

- **Closest under budget:** 9.835 (S19-02 line 26, 0.165 below 10).
- **Closest over budget:** 10.135 (K20-22 `y2018.rows[45]`, 01257, 0.135 above 10).

Both margins are more than a hundred times the rounding band.

## Review: the 17 overruns and every under-budget row at 9.5 s or more

| Printed sum | Clock + checker | Logged total, flag | Label | Position | Selected call |
|---:|---|---|---|---|:---:|
| 9.501 | 9.344 + 0.157 | total, true | SAT | K20-21 `rows[5]` | |
| 9.518 | 8.927 + 0.591 | total, true | UNSAT | K20-21 `rows[9]` | |
| 9.525 | 8.943 + 0.582 | total, true | UNSAT | K20-21 `rows[1]` | yes |
| 9.527 | 8.924 + 0.603 | total, true | UNSAT | K20-21 `rows[6]` | |
| 9.566 | 8.984 + 0.582 | total, true | UNSAT | K20-21 `rows[11]` | |
| 9.581 | 0.926 + 8.655 | total, true | UNSAT | K20-22 `y2018.rows[76]` | yes |
| 9.608 | 9.009 + 0.599 | total, true | UNSAT | K20-21 `rows[4]` | |
| 9.644 | 8.249 + 1.395 | total_cpu, true | UNSAT | S19-02 line 23 (v7k25) | |
| 9.673 | 9.125 + 0.548 | total, true | UNSAT | K20-22 `y2018.rows[22]` | yes |
| 9.678 | 9.063 + 0.615 | total, true | UNSAT | K20-21 `rows[3]` | yes |
| 9.700 | 9.535 + 0.165 | total, true | SAT | K20-21 `rows[10]` | |
| 9.777 | 9.613 + 0.164 | total, true | SAT | K20-21 `rows[0]` | yes |
| 9.794 | 9.617 + 0.177 | total, true | SAT | K20-21 `rows[7]` | |
| 9.835 | 9.272 + 0.563 | total_cpu, true | SAT | S19-02 line 26 (v7k23) | |
| **10.135** | 8.437 + 1.698 | total, false | SAT | K20-22 `y2018.rows[45]` | |
| 10.158 | 8.634 + 1.524 | total_cpu, false | UNSAT | S19-02 line 17 (v7k23) | |
| 10.847 | 7.64 + 3.207 | none | UNSAT | R19-02 line 9 (v7k23) | |
| 10.897 | 9.341 + 1.556 | total_cpu, false | UNSAT | S19-02 line 18 (v7k23t) | |
| 11.148 | 9.852 + 1.296 | total_cpu, false | UNSAT | S19-02 line 3 (v7k25) | |
| 11.275 | 9.463 + 1.812 | total_cpu, false | UNSAT | K20-20 line 21 (v7k23) | |
| 11.359 | 9.04 + 2.319 | total_cpu, false | UNSAT | S19-02 line 7 (v7k25) | |
| 11.629 | 8.39 + 3.239 | total_cpu, false | UNSAT | K20-20 line 6 (v7k23t) | |
| 11.708 | 9.929 + 1.779 | total_cpu, false | UNSAT | K20-20 line 22 (v7k23t) | |
| 11.740 | 8.272 + 3.468 | none | UNSAT | R19-02 line 16 (v7k23) | |
| 11.755 | 8.31 + 3.445 | none | UNSAT | R19-02 line 12 (v7k23) | |
| 11.765 | 8.308 + 3.457 | total_cpu, false | UNSAT | S19-02 line 24 (v7k23) | |
| 11.77 | 8.29 + 3.48 | none | UNSAT | R19-02 line 13 (v7k23) | |
| 11.923 | 9.942 + 1.981 | total_cpu, false | UNSAT | D17-02 line 21 (v7k23) | |
| 12.024 | 8.537 + 3.487 | total_cpu, false | UNSAT | S19-02 line 25 (v7k23t) | |
| 12.156 | 8.846 + 3.31 | total_cpu, false | UNSAT | D17-02 line 6 (v7k23t) | |
| 12.933 | 9.757 + 3.176 | total_cpu, false | UNSAT | K20-20 line 5 (v7k23) | |

- **All 17 overruns are over by their printed sum.** Wherever a total and flag were logged, they agree. The four R19-02 overruns print neither, so their printed sums (10.847 to 11.77) decide.
- **Five of the 14 under-budget rows at 9.5 s or more are selected calls.** All five are at least 0.223 s below the line, so none depends on rounding.
- The full list of 359 certified rows is in [`certified.csv`](../../experiments/results/i26-05-printed-times/certified.csv).

## Timeout placeholders

- **What the placeholders print.** All 121 unfinished rows (92 timeouts, 29 deadlines) print the clock as exactly 10.0, with no checker cost, no total and no true `fits_10s`.
- **Why none can qualify.** None of them is among the 342 under-budget positions or the 215 selected calls (asserted). Classification goes by the printed result, so a 10.0 that would be "≤ 10" on its own is never read as a time.
- **Copied comparator values are not timings of the call.** Some rows carry another run's CPU value: `ag1_cpu` (114 rows in D17-02, K20-20 and S19-02) and `r19_08.cpu` / `t19_24.cpu` (the 12 K20-21 rows). These are counted, and are not used as this call's time.

## Controls

Each control runs the same reconciliation on an in-memory copy with one change:

| Case | First problem reported |
|---|---|
| positive: unchanged rows | none |
| stored flag flipped on an overrun | `y2018.rows[45]: fits_10s True but printed sum 10.135` |
| logged total 0.001 above the printed sum | `K20-21 rows[0]: logged total 9.778 != 9.613 + 0.164 = 9.777` |
| checker cost 0.0 written onto a timeout placeholder | `D17-01 line 1: unfinished row prints clock 10.0, checker 0.0` |
| deadline placeholder clock changed to 9.999 | `K20-20 line 1: unfinished row prints clock 9.999` |
| a fourth decimal added to a checker cost and total | `K20-21 rows[0]: a printed value has 4 decimals` |

## Outputs

In `experiments/results/i26-05-printed-times/`:

| File | sha256 | Holds |
|---|---|---|
| [`certified.csv`](../../experiments/results/i26-05-printed-times/certified.csv) | `da55b737…` | the 359 certified rows: printed clock, checker, sum, margin, logged total and equality, stored flag and agreement, replay, precision, unrounded range, ambiguity, components, copied comparator fields |
| [`review.csv`](../../experiments/results/i26-05-printed-times/review.csv) | `efd19c63…` | the 31 reviewed rows (17 over, 14 at 9.5 s or more), with selected-call flags |
| [`unfinished.csv`](../../experiments/results/i26-05-printed-times/unfinished.csv) | `c449f62f…` | the 121 unfinished rows and their placeholders |
| [`controls.json`](../../experiments/results/i26-05-printed-times/controls.json) | `29b65ec8…` | the six controls |
| [`times.json`](../../experiments/results/i26-05-printed-times/times.json) | `dac63ef9…` | totals, producer lines, file digests |

## Limits

- **Printed values only.** No time was measured. Rounding is bounded by the printed precision; no claim is made about clock resolution or measurement noise.
- **S19-02's precision** is inferred from its printed values, because its producer was not located under its task name.

Reproduce from the repository root: `python3 -B -m experiments.claude_i26_05_printed_times`.
