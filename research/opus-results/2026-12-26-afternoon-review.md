# December 26 at 16:00 Berlin · Corrected reader and remaining gaps

We reviewed J26-01 through J26-08 at `eb290a240` against the [noon review](2026-12-26-noon-review.md). The reader rejected every one of the nine incorrect noon copies, including the seven that I26-08 had accepted. The unchanged copy passed. The submitted tables preserve the historical counts. Five new edits to the manifest or its explanations still passed.

## What changed in the evidence

The [independent recount](../../experiments/results/cnf-opus-dec26-afternoon-review/audit.json) checked all 312 original inputs. Of the 215 with qualifying historical times, 199 have pooled readings (114 SAT and 85 UNSAT) and 16 have serial readings (9 SAT and 7 UNSAT). Of the other 97, 92 lack observations, four completed over budget and one has only timeouts. The 22 unresolved inputs remain outside the checked archive.

The [12 selected calls with named comparators](../../experiments/results/j26-01-pair-endpoints/endpoints.csv) comprise three explicit pairs and nine unpaired observations. Four other calls cite earlier runs and 199 lack a comparator. We verified each selected time against its recorded clock and checker sum. We matched both endpoints of all three selected pairs. Each second arm timed out. No paired row among the 480 records has an exit, so the count of eligible comparisons is zero even without relying on the stored coverage flags.

## Six missing entries

All 17 recorded changes agree with the [23 differences](../../experiments/results/j26-06-change-log/differences.csv) in J26-06's comparison scope. The following six were absent from the I26-07 log. Each concerns the [frozen H26-04 summary](../../experiments/results/h26-04-union-by-log/union.json).

| Count or field | Frozen | Recount |
|---|---:|---:|
| Timeouts across all inputs | 71 | 92 |
| Distinct (log, checked original) combinations | 260 | 261 |
| Such combinations with no completion | 19 | 20 |
| Checked originals without a row | 93 | 92 |
| UNSAT originals without a row | 48 | 47 |
| Detail for `d9748eb30378b8eb` | absent | 9 K20-22 timeouts |

Twelve T19-15 timeouts occurred outside the checked archive. The other nine came from K20-22's r1901 section on one UNSAT input. The six changes above are consequences of those restored records. They add no new timed decision. A temporary copy with those six entries added and all counts and digests updated passed with zero warnings. The original 17-entry copy passed with six notices. All frozen inputs are unchanged.

## Independent copy tests

We reused the exact noon edit functions against both commands. In addition, we ran the [J26-07 reader](../../experiments/claude_j26_07_check_tables.py) on eight temporary copies to distinguish integrity of the change log from correctness of its totals. We verified file contents before and after each run. See the [complete results](../../experiments/results/cnf-opus-dec26-afternoon-review/controls.json).

| Test | Result |
|---|---|
| All six missing entries supplied | Accepted without notes |
| Stale output digest or corrected row count of 481 | Both rejected |
| Drop the H26-04 input digest | Accepted |
| Drop the digest for `changes.csv` | Accepted |
| Change the task from I26-07 to H26-08 | Accepted |
| Move one change from the observation count to the missing-reason count | Accepted |
| Exchange two source explanations, preserving their frequencies | Accepted |

The current change-log stage checks each listed digest, sums the field counts and compares overall source frequencies. Those checks allow omissions or exchanges that preserve the aggregate. The identity stage covers CSV wording only. We separately confirmed that the submitted manifest contains all 13 input and five output digests, its task label is I26-07 and its per-field frequencies agree with the original CSV. The last five rows above concern altered copies only. No timing or coverage claim depends on those edits.

## Decisions and reproduction

| Task | Commit | Review |
|---|---|---|
| [J26-01](2026-12-26-J26-01-pair-endpoints.md) | `57e5eb727` | Accept endpoints and the separation of the two populations. |
| [J26-02](2026-12-26-J26-02-selected-times.md) | `8e1c244ee` | Accept recorded sums and clock labels. Added the verdict split from the submitted rows. |
| [J26-03](2026-12-26-J26-03-row-identity.md) | `9898c8e1b` | Accept duplicate detection on all four data CSVs. |
| [J26-04](2026-12-26-J26-04-summary.md) | `b747e1b30` | Accept counts. Corrected the description of the flag read from coverage. |
| [J26-05](2026-12-26-J26-05-exclusions-comparisons.md) | `a47c3ae22` | Accept 97 exclusion records and 215 comparison descriptions. |
| [J26-06](2026-12-26-J26-06-change-log.md) | `e3028fc8d` | Accept 17 entries and six omissions in scope. Extend completeness checks in K26. |
| [J26-07](2026-12-26-J26-07-check-tables.md) | `a1e782ed4` | Accept the noon fixes. Revise metadata checks before treating an edited manifest as verified. |
| [J26-08](2026-12-26-J26-08-tests.md) | `eb290a240` | Accept the 32 reported runs. Corrected 14 historical references to files at eight distinct commits. |

The eight packages produced 20 files in temporary directories. Eighteen matched byte for byte. For the other two, we confirmed that the only changes were quoting in the no-history Git diagnostic and the J26-08 checkout revision. Its [trace](../../experiments/results/j26-08-tests/reads.json) contains 48 working files, eight historical log reads and six historical driver reads. D17-02 and S19-02 read identical driver bytes at the same path in different commits. The comparison used both path and commit.

From the repository root with Git history available, run the following to reproduce the independent outputs. The two reviews gave identical output on repeated execution. No new solver runs or timings were used.

```sh
d=experiments/results/cnf-opus-dec26-afternoon-review
python3 -B "$d/audit.py" | diff -u "$d/audit.json" -
python3 -B "$d/controls.py" | diff -u "$d/controls.json" -
```

The [queue](../../todo.md#k26-evidence-table) prioritizes a complete companion change log with a reader that identifies missing file references and incorrect attributions. Keep the 312 checked originals, 12 outside inputs and 22 unresolved labels separate.
