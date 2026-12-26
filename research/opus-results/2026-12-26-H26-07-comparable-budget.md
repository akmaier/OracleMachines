# H26-07 — The same historical budget, on comparable observations

**[08:00 review](2026-12-26-morning-review.md).** The field inventory below covers the 399 rows in the selected sections. It omits nine r1901 timeouts and 72 T19-15 rows. The full 480-row check confirmed that no row records both an explicit pair and a worker exit. A printed 10.0 on an unfinished call is a placeholder.

Task (todo.md H26-07): for each log, document which components, exits, limits and checker costs were recorded. Recount the existing ten-second comparison by original, for SAT and UNSAT, with the same required fields on every included call. List exclusions, including pooled readings, and flag missing comparator observations. If no pair qualifies, preserve that result. No new runs or estimates.

**Module and base.** [`experiments/claude_h26_07_comparable_budget.py`](../../experiments/claude_h26_07_comparable_budget.py) (`4a568536…`), base `e652070c5`. It runs in about 1 s, and two runs gave byte-identical outputs.

**Inputs.** The F25-08 companion (`1f4c2073…`, the 215 selected calls) and the eight timing logs, each pinned by sha256 and read with F25-02's parser (imported unchanged).

**Outputs**, in `experiments/results/h26-07-comparable-budget/`:

| File | sha256 | Holds |
|---|---|---|
| [`fields.csv`](../../experiments/results/h26-07-comparable-budget/fields.csv) | `1d4fc3dc…` | per log and outcome (certified, did not finish): the clock field, counts of clock, checker, total, other components, exit, load, a limit field, how the limit shows, pairing fields and comparator fields |
| [`recount.csv`](../../experiments/results/h26-07-comparable-budget/recount.csv) | `34205d04…` | the comparison recounted level by level, with each level's exclusions |
| [`comparators.csv`](../../experiments/results/h26-07-comparable-budget/comparators.csv) | `ea5c0845…` | the 215 selected calls: comparator kind, the closest comparator observation and its fields, copied comparator values, whether the required fields match, exit on both sides, whether the pair qualifies |
| [`budget.json`](../../experiments/results/h26-07-comparable-budget/budget.json) | `353f115b…` | the totals, the copy test and the file digests |

## What each log records

| Log | Clock | Checker (certified) | Logged total | Other components | Exit | Limit | Pairing | Comparator in the row |
|---|---|---|---|---|---|---|---|---|
| D17-01 | `cpu` | yes | — | — | — | timeouts print `cpu` 10.0 | `pair`, `order`, `position` | `ag1`: a result label only |
| D17-02 | `worker_cpu` | yes | `total_cpu` | — | — | timeouts print 10.0 | — | `ag1_cpu`, `ag1_route` |
| K20-20 | `worker_cpu` | yes | `total_cpu` | — | **every row** | deadlines print 10.0; exit `returncode -24, signal 24` | — | `ag1_cpu`, `ag1_route` |
| K20-21 | `cpu` | yes | `total` | — | — | (no unfinished rows) | `run` | `r19_08`, `t19_24`: result and cpu |
| K20-22 | `cpu` | yes | `total` | — | — | (no unfinished rows) | — | **none** |
| R19-02 | `cpu` | yes | — | — | — | timeouts print 10.0 | `pair`, `order`, `position` | `ag1`: a result label only |
| S19-02 | `worker_cpu` | yes | `total_cpu` | `solve_cpu`, `emission_cpu`, `inprocess_verify_cpu` on 13 of 33 certified rows | — | timeouts print 10.0 | — | `ag1_cpu`, `ag1_route` |
| T19-23 | `cpu` | yes | — | — | — | (no unfinished rows) | `run` | none |

- **No row has a limit field.** The ten-second limit shows only indirectly: a run that did not finish prints its clock as 10.0, and K20-20's exit records give signal 24. No row records the checker's own limit.
- **Every row records a load**, and every certified row records the checker cost.
- **The AG1 values are copies, not observations.** Each of the 38 (input, arm) pairs carrying `ag1_cpu` has a single value, repeated unchanged in D17-02, K20-20 and S19-02, so it does not come from those runs. K20-21's `r19_08` and `t19_24` likewise name other runs and record only a result and a clock: no checker, load or exit.

## The existing comparison, recounted by original

The existing comparison counts the 215 selected calls with clock + checker ≤ 10 s, as in F25-08; every value is re-read and asserted. Each level below requires the same fields on every included call:

| Required on every included call | Kept: total (SAT / UNSAT) | Excluded at this level |
|---|---|---|
| clock and checker | **215 (123 / 92)** | — |
| + a logged total | **212 (120 / 92)** | SAT 02401 (R19-02), 02807 and 02903 (D17-01): these logs print no total |
| + a serial reading | **13 (6 / 7)** | **the 199 pooled K20-22 readings** (114 SAT, 85 UNSAT) |
| + a recorded exit | **0** | the remaining 13: SAT 02583, 02871, 02895, 03446, 4779d39ea2f2b052, abd18d3ca409479a; UNSAT 02582, 02774, 02776, 02830, 02910, 992c071e4b8fe218, a2e7b37318bada8d |

**Exits.** Only K20-20 records exits, and none of its qualifying positions is a selected call (H26-04: all five are unmatched). Requiring an exit therefore leaves no original.

## Comparator observations

For each selected call, the comparator is another arm on the same input, classed as follows:

| Comparator | Selected calls (SAT / UNSAT) | What it is |
|---|---|---|
| **paired, same run** | 3 (3 / 0) | the other arm in the same `pair` of the same run: 02401 (R19-02), 02807 and 02903 (D17-01) |
| other arm, same log, unpaired | 9 (4 / 5) | another arm's row for the same input in D17-02 or S19-02, with no pairing field |
| copied into the row (other run) | 4 (2 / 2) | the K20-21 originals: `r19_08`, `t19_24` |
| **missing** | **199 (114 / 85)** | **every pooled K20-22 reading**: the log has no second arm and no comparator field |

**The closest comparator for each of the 16 serial calls**, taken from `comparators.csv`:

| Original | Verdict | Selected arm, clock + checker | Comparator | Comparator result |
|---|---|---|---|---|
| 02401 | SAT | `v7k23`, 4.902 | paired `v7k25`, R19-02 line 2 | timeout (10.0) |
| 02807 | SAT | `v7k25`, 5.405 | paired `v7k23`, D17-01 line 9 | timeout (10.0) |
| 02903 | SAT | `v7k25`, 6.424 | paired `v7k23`, D17-01 line 25 | timeout (10.0) |
| 02583 | SAT | `v7k25`, 4.054 | `v7k23`, D17-02 line 8 | timeout (10.0) |
| 02871 | SAT | `v7k25`, 5.335 | `v7k23`, D17-02 line 26 | timeout (10.0) |
| 02895 | SAT | `v7k25`, 4.920 | `v7k23`, D17-02 line 29 | timeout (10.0) |
| 03446 | SAT | `v7k23`, 9.255 | `v7k23t`, S19-02 line 37 | certified, 9.201 + 0.065 |
| 02582 | UNSAT | `v7k23t`, 8.317 | `v7k23`, S19-02 line 5 | certified, 6.972 + 2.307 |
| 02774 | UNSAT | `v7k23`, 6.693 | `v7k23t`, S19-02 line 12 | certified, 6.093 + 0.624 |
| 02776 | UNSAT | `v7k23`, 6.465 | `v7k23t`, S19-02 line 15 | certified, 6.093 + 0.602 |
| 02830 | UNSAT | `v7k23`, 8.547 | `v7k23t`, S19-02 line 22 | certified, 7.849 + 1.414 |
| 02910 | UNSAT | `v7k23`, 9.263 | `v7k23t`, S19-02 line 34 | certified, 8.944 + 0.311 |
| 4779d39ea2f2b052 | SAT | `cdcl`, 9.470 | copied: R19-08 timeout 10.0; T19-24 certified 9.517 | no checker, load or exit |
| abd18d3ca409479a | SAT | `cdcl`, 9.777 | copied: R19-08 and T19-24 timeout 10.0 | no checker, load or exit |
| 992c071e4b8fe218 | UNSAT | `cdcl`, 9.678 | copied: R19-08 certified 9.702; T19-24 certified 9.016 | no checker, load or exit |
| a2e7b37318bada8d | UNSAT | `cdcl`, 9.525 | copied: R19-08 certified 9.801; T19-24 certified 9.128 | no checker, load or exit |

**Same required fields, without exits.** Twelve selected calls (7 SAT, 5 UNSAT) have a comparator observation from the same log with the same required fields: clock, result and load on both sides, plus the checker on each certified side. Only three of these twelve are explicitly paired in the same run (02401, 02807 and 02903, all SAT), and in each the comparator timed out at 10.0. The other nine come from the same log without a pairing field.

**Qualifying pairs: none.** A qualifying pair needs both observations from the same run, explicitly paired, with clock, result, load, the checker for each certified side, and an exit record. **No pair qualifies, for either verdict.** The three paired comparisons lack exits on both sides, and the only log with exits (K20-20) has no selected call.

## Limits

- **Historical records only.** No run, timing or estimate was added. "Timeout (10.0)" is the clock the log printed.
- **Comparator semantics are as recorded.** The arm names and comparator fields are taken as the logs print them. This task does not decide which arm is the old router.

Reproduce from the repository root: `python3 -B -m experiments.claude_h26_07_comparable_budget`.
