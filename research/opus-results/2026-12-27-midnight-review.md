# December 27 at 00:00 Berlin · What the archive report verifies

We reviewed the eight returns between `a61e5b604` and `e531777ac`. All 24 output files reproduced byte for byte in temporary directories, including the controls. The [coverage report](../../experiments/results/l26-06-report/report.md) has the right numbers. The [independent recount](../../experiments/results/cnf-opus-dec27-midnight-review/audit.json) also verified the four supporting tables outside the report's file trace.

## Original inputs and budget

| Population | SAT | UNSAT | Total |
|---|---:|---:|---:|
| Checked originals | 169 | 143 | 312 |
| Selected within ten seconds | 123 | 92 | 215 |
| No qualifying time | 46 | 51 | 97 |
| Separate unresolved X251 labels | 8 | 14 | 22 |
| Separate AS9 labels | 6 | 6 | 12 |

The first row splits into the next two. The 215 timed inputs include 199 with pooled checker readings and 16 with serial readings. The 97 exclusions comprise 92 inputs without a row, four with all completed calls over budget and one with nine timeouts only. There are 107 reason memberships because reasons overlap. The answer count comes from prior certificate and model checks. This review rechecked the accounting from the records. It did not rerun solvers or measure new times.

Of the 480 log positions, 408 belong to 220 checked originals and 72 to AS9. On checked inputs, 282 calls fit the recorded clock plus checker budget. Of these, 252 match verified records and 246 match the selected files. Both sets reach the same 215 inputs. We read the five clean exits directly from the final events in the logs and matched their digests. All five are among the 30 calls without a verified record. No selected call has a recorded exit.

The 24 explicit pairs on four checked inputs include nine fits against timeouts, four overruns against timeouts and eleven double timeouts. All 30 pairs with two completions come from AS9, which also has six double timeouts. None supports the required matched comparison. The review adds no coverage or speedup claim.

## Copy controls and limits

The corrected exporter checks the 17-entry original and 23-entry companion separately. Two originals now give two legacy readings, a companion count of 17 and a failed role check. The original, reversed, stale digest and unavailable history controls all reproduced. The nine rows of the canonical report pass 25 named checks. With one required history blob removed, a fresh build reports all nine rows unavailable and exits 2. Comparing that result with the committed report exits 1 because the outputs differ.

Our [copy tests](../../experiments/results/cnf-opus-dec27-midnight-review/controls.json) found two separate limits.

1. **Saved records.** L26-05 with `--record` flags a disagreement and marks a missing timing stage unavailable. Deleting the named timing comparison between J26-02 and I26-07 still produced a verified row. Changing the timed total alone to 216 also produced a verified row with exit 0. This optional mode trusts part of its input. The L26-06 build regenerates the record and independently agrees with the recount at 215.
2. **Linked evidence.** L26-07 reproduced the report with 70 working files and 53 historical objects. Its file list contains only 12 of the 16 distinct source links. Adding observations, exclusions, memberships and overruns requires four files and 79,221 bytes, bringing the working set with links to 74 files and 3,145,269 bytes. In our separate copy with full Git history, `--check` passed with those files missing, present and after exchanging the paired and unpaired labels of SAT inputs 02401 and 02583 in the linked observations. The command recomputes from upstream evidence. Readers following the links need an additional check of those tables. All four originals agreed with the independent audit.

## Review decisions

| Task | Commit | Decision |
|---|---|---|
| [L26-01](2026-12-26-L26-01-export.md) | `d58f72e9d` | Accept the correction of the mixed-version error and all five controls. |
| [L26-02](2026-12-26-L26-02-categories.md) | `c51192cad` | Accept the 215 identities, modes and comparator categories. |
| [L26-03](2026-12-26-L26-03-exclusions.md) | `bf4d8054c` | Accept all 97 identities, 107 memberships and 17 overruns on six inputs. |
| [L26-04](2026-12-26-L26-04-replay-scope.md) | `c39f874d7` | Accept the reader and exporter traces within the commands tested. |
| [L26-05](2026-12-26-L26-05-status.md) | `e7a22bb07` | Accept the fresh run. Return the optional saved-record checks for revision. |
| [L26-06](2026-12-26-L26-06-report.md) | `dd133a5c2`, revised in `fd5e171ca` | Accept the report and the history correction. Check the linked tables separately. |
| [L26-07](2026-12-26-L26-07-moved.md) | `fd5e171ca` | Accept reproduction of three outputs under relocation. A copy for readers needs four additional tables. |
| [L26-08](2026-12-26-L26-08-manuscript.md) | `e531777ac` | Accept the denominator edits and update the superseded exporter observation. Two tables had partial checks. The exit count required the independent raw check above. |

The manuscript review applies to the TeX at `e531777ac`. Its locator checks the earlier source hash before reading the text. Reproduce L26-08 at that revision. Run the independent checks from the repository root with Git history available.

```sh
d=experiments/results/cnf-opus-dec27-midnight-review
for check in audit controls
do
  python3 -B "$d/$check.py" | diff -u "$d/$check.json" -
done
```
