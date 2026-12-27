# December 27, 2026 at 08:00 Berlin · How often was the selected call repeated?

Among the 215 originals with a qualifying time, **208 have one observation in the selected log, section and recorded arm**. Only three of the other seven have an arm label. A receipt on the selected call survives for 213 originals. No selected call has a recorded worker exit. These findings limit the interpretation of the existing timings. The checked union stays at 312 originals.

## Review through `a8dd12b2f`

I regenerated all 26 B27 package files in temporary storage and compared them byte for byte. All matched. The [independent audit](../../experiments/results/cnf-opus-dec27-morning-review/audit.py) rechecked the raw positions, original identities, receipts and the 42 source keys in the [reader record](../../experiments/results/b27-08-record/record.csv). The [isolation check](../../experiments/results/cnf-opus-dec27-morning-review/history.py) also tested a missing summary outside the checkout.

| Return | Commit | Decision and scope |
|---|---|---|
| [B27-01](2026-12-27-B27-01-links.md) | `b5d1a795b` | Accept the 74 pinned file identities. The combined check no longer requires the current commit. |
| [B27-02](2026-12-27-B27-02-names.md) | `281671fc2` | Accept the full list of 25 comparisons even when the submitted record contains only 18. |
| [B27-03](2026-12-27-B27-03-ledger.md) | `6c5834d7e` | Accept the corrected 22 rows and exit counts. The 16 serial calls are already in the selection. |
| [B27-04](2026-12-27-B27-04-mixed.md) | `02d8b2807` | Accept all 147 positions on the twelve mixed inputs. Repetition anywhere and repetition in the selected group have different counts. |
| [B27-05](2026-12-27-B27-05-classes.md) | `bebc1272a` | Accept the joins with a correction to the scope of the first-record fields. The JSON retains the full lists. |
| [B27-06](2026-12-27-B27-06-receipts.md) | `03734f3f4` | Accept the four counts and seven controls. Restrict the joint receipt and exit claim to in-budget calls. |
| [B27-07](2026-12-27-B27-07-replay.md) | `84de11605` | Accept the isolated replay. Removing a historical blob still produces tracebacks in two supporting checks. |
| [B27-08](2026-12-27-B27-08-record.md) | `a8dd12b2f` | Accept the complete record. Return missing-input diagnostics for repair in C27-01. |

## Counting originals once

The eight logs have 480 positions. Of those, 342 fit the recorded clock plus checking allowance of ten seconds, 17 completed over budget, 92 timed out and 29 carry a deadline placeholder. Only 408 positions concern checked originals. The 72 AS9 observations concern twelve other inputs (six per verdict). Keep the 22 unchecked X251 cases (eight SAT, fourteen UNSAT) separate too.

| Archived evidence on an original | SAT | UNSAT | Total |
|---|---:|---:|---:|
| Checked model or certificate | 169 | 143 | 312 |
| At least one completion within budget | 123 | 92 | 215 |
| A verified receipt for the selected file contents on some qualifying call | 123 | 92 | 215 |
| A receipt from the selected call itself | 123 | 90 | 213 |
| Also a recorded clean exit on that call | 0 | 0 | 0 |

The rows are nested. The 215 comprise 199 pooled and 16 serial checks. The remaining 97 comprise 92 unobserved (45 SAT and 47 UNSAT), four with completed overruns (one SAT and three UNSAT) and one UNSAT with only timeouts. The 107 exclusion memberships overlap and include seven prior-only memberships.

Of the 282 in-budget calls on checked inputs, 252 have verified records. Of these, 246 match the selected file contents and six use different files. The 30 without receipts cover five SAT originals. None of the 252 coincides with a clean exit. Of 38 exit records, seven are clean, five within budget on those five SAT originals and two over budget on UNSAT originals. The other 31 record signal 24, including two with a certified final event. Missing exit evidence does not invalidate a checked answer.

The 215 selected positions and 120 sides of 60 explicit pairs overlap in three positions. None of the resulting 332 positions records an exit. Only 24 pairs cover checked originals, on four inputs. This cannot support a matched speed comparison.

## Repetition under recorded conditions

Group by original, log, section and recorded arm. Keep a missing label distinct from a named arm. Of all 480 positions, 212 lack this label. Identical group keys cannot establish identical worker load or machine state.

| Observations in the selected group | SAT | UNSAT | Total |
|---|---:|---:|---:|
| One observation anywhere | 114 | 85 | 199 |
| One here, others elsewhere | 4 | 5 | 9 |
| Three fits in K20-21, arm unrecorded | 2 | 2 | 4 |
| Four fits each in D17-01, arm v7k25, inputs 02807 and 02903 | 2 | 0 | 2 |
| One fit and three timeouts in R19-02, arm v7k23, input 02401 | 1 | 0 | 1 |

The first two rows give 208 (118 SAT and 90 UNSAT). Ten originals have a repeated group somewhere, seven in the selected group. All observations fit for 203 originals. Of the twelve with mixed outcomes, 02401 varies within an arm, six vary across arms within a section and five only across logs. Their 147 positions comprise 71 fits, seven overruns, 48 timeouts and 21 deadline placeholders. These are historical observations, insufficient to estimate repeatability.

## Input identity versus output receipts

The 199 later digest checks and six digests recorded in the row all have same-call receipts. Of ten pre-call table checks, eight have same-call receipts. The two remaining UNSAT originals, 02582 and 02830, rely on equal file bytes from another call.

In the [U24-08 JSON](../../experiments/results/u24-08-archive-table/archive_table.json), all 215 selected positions occur in their qualifying lists. The first entry differs for 02582 and `a2e7b37318bada8d`. Only 02582 is common to both pairs. Fifteen lists contain multiple qualifying records and 211 have multiple strongest records. The selected position appears among the strongest on 210 originals. Four others cite different calls and one cites a review file. An input digest alone cannot authenticate a timed output.

## Portable replay and a missing summary

The [replay](../../experiments/results/cnf-opus-dec27-morning-review/history.json) used 130 working files (4,129,454 bytes) and 14 historical references backed by eight commits, 32 trees and 13 blobs. The isolated Git database had no current commit or index. All five status lines reported success. Removing only `b27-06-receipts/summary.json` in the copy caused an uncaught `FileNotFoundError`, exit 1 and zero status lines. The submitted missing-position test instead exits 2, with tracebacks in supporting checks. A saved matching summary cannot certify a failed rebuild.

Run from the root with full history. The isolation check uses temporary copies. Both checks produced the same output twice.

```sh
set -eo pipefail
d=experiments/results/cnf-opus-dec27-morning-review
for check in audit history; do
  python3 -B "$d/$check.py" | diff -u "$d/$check.json" -
done
```

[Audit results](../../experiments/results/cnf-opus-dec27-morning-review/audit.json) · [Research watch](../pequalnp-watch.md) · [C27 queue](../../todo.md#c27-evidence-table)
