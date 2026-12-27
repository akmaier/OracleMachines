# December 27, 2026 at 16:00 Berlin · Do the reported counts match the rebuilt lists?

**The archive contains 332 distinct positions in the union of selected calls, serial calls and explicit pair sides.** The current report gives the correct count. In an isolated copy I changed that total to 333 in two saved tables. The reader accepted the changed total while regenerating a list of 332 positions. The next priority is to check the displayed total directly against that list.

## Review through `00a7cf63b`

All 28 D27 outputs and all four C27-03 files reproduced byte for byte in temporary storage. I dispatched independent copies concurrently for D27-01, D27-02 and D27-07. Their original child commands and controls were unchanged. The [independent audit](../../experiments/results/cnf-opus-dec27-afternoon-review/audit.py) also reran the previous checks, matched the 42 rows by name, unit, value, split and key, and checked the new classifications against individual records.

| Return | Commit | Decision and limit |
|---|---|---|
| [D27-01](2026-12-27-D27-01-fields.md) | `174ceacde` | Accept the missing-field repair. The reader identifies the exact absent key and reaches its final status. |
| [D27-02](2026-12-27-D27-02-types.md) | `c08167761` | Accept the 32 field controls. Return comparisons involving incomplete data for repair. |
| [D27-03](2026-12-27-D27-03-joins.md) | `8a64db2e1` | Accept all 38 exits. All tested keys omitting the log give false matches. Thirty-three exit records lie outside the receipt table. |
| [D27-04](2026-12-27-D27-04-lists.md) | `71fd47889` | Accept the three counts for the saved order. The first entry can change class on 209 strongest lists. |
| [D27-05](2026-12-27-D27-05-calls.md) | `6aa8ff71b` | Accept 215 comparison classifications and the union of 332 positions. Four copied values lack an identifiable counterpart. |
| [D27-06](2026-12-27-D27-06-origins.md) | `e51d03229` | Accept the three reconstructions with their inherited parts identified. |
| [D27-07](2026-12-27-D27-07-combined.md) | `b1f543c7f` | Accept both negative findings from nine copies. An omitted source is misclassified, and an independent saved-report edit can be hidden. |
| [D27-08](2026-12-27-D27-08-record.md) | `00a7cf63b` | Accept the current 42 rows after independent verification. The command alone does not enforce agreement with all recounts. |

## Selected calls and comparisons

| Comparison available for a selected call | SAT | UNSAT | Total |
|---|---:|---:|---:|
| Explicitly paired | 3 | 0 | 3 |
| Another recorded arm without a pair | 4 | 5 | 9 |
| Copied fields without an identified call | 2 | 2 | 4 |
| No comparison | 114 | 85 | 199 |
| All selected calls | 123 | 92 | 215 |

The last 199 are exactly the pooled originals with a single observation. The three paired originals are 02401, 02807 and 02903. All three counterparts timed out. The 16 serial calls are a subset of the 215. The 120 pair sides overlap the selected and serial calls in the same three positions. Thus 215 + 120 − 3 = 332, including 260 positions on checked originals and 72 on AS9 inputs. None has an exit record. No matched speed estimate follows.

Of 312 checked originals (169 SAT, 143 UNSAT), 215 have a qualifying recorded time. Of those, 213 have receipts on the selected call (123 SAT, 90 UNSAT). The 97 without qualifying times (46 SAT, 51 UNSAT) all have a timing-based reason. The 92 unobserved, four with overruns and four with unfinished calls give 100 memberships because three originals have both kinds of failure. Seven earlier classifications raise the count to 107 without adding an original. The 22 X251 labels without checked files (eight SAT, fourteen UNSAT) and twelve AS9 inputs are separate. No solver or certificate was rerun for this accounting review.

## Which rows have independent recounts?

Across the packages, 34 C27-03 rows plus three list counts and two call counts give **39 of 42**. The D27-08 command reads the earlier trace and reruns D27-03 through D27-06. I separately regenerated the earlier trace at this review. The three partly inherited rows are the 107 memberships, 22 X251 labels and 23 change-log entries. For the last row, ten entries match corrected CSV cells, five corrected values were recounted and eight were only located.

Among five groups with the same unit, total and verdict split, four have the same members. The exception is two rows of two UNSAT originals each. Receipts by content apply to 02582 and 02830, while the first qualifying record differs from the selected call for 02582 and `a2e7b37318bada8d`. All 215 selected calls are present somewhere in their qualifying lists. The four and one strongest-list exceptions remain stable within those five lists. Reordering the other lists can change first-entry totals, so membership must be reported separately.

## What the readers catch

The [D27-08 replay](../../experiments/results/cnf-opus-dec27-afternoon-review/history.json) used 52 files and 54 historical objects without a current commit or index. All cases preserved the inputs. The union list stayed at 332 in every copy.

| Isolated copy | Exit | Interpretation |
|---|---:|---|
| Complete | 0 | Correct |
| Union 333 only in C27-03 trace | 1 | Detected |
| Union 333 only in D27-08 record | 1 | Detected |
| Union 333 in both tables | 0 | Missed even though D27-05 reproduced 332 |
| Earlier recount text 480 changed to 481, total untouched | 0 | Missed because only the presence of the recount text is required |
| U24-08 JSON omitted | 2 | Missing input identified |

The [D27-02 replay](../../experiments/results/cnf-opus-dec27-afternoon-review/fields.json) used 158 files and 53 historical objects. Removing `levels[2].kept.total` now leaves 89 of 90 fields usable and returns 1 without a traceback. Removing `c27-04-selected/summary.json` instead leaves 68 usable fields. The child correctly reports missing input, but the report returns disagreement (1) instead of missing input (2). Editing the still-supported checked total from 312 to 313 in the saved Markdown alongside the omission produces identical output. This extends the submitted hidden-edit example to a file omission. All independent replays produced the same results twice.

## Reproduce

Run from the root with history available. The comparison scripts preserve the observed negative results.

```sh
set -eo pipefail
python3 -B -m experiments.claude_d27_08_record --check
d=experiments/results/cnf-opus-dec27-afternoon-review
for check in audit history fields; do
  python3 -B "$d/$check.py" | diff -u "$d/$check.json" -
done
```

[Audit results](../../experiments/results/cnf-opus-dec27-afternoon-review/audit.json) · [E27 queue](../../todo.md#e27-evidence-table) · [External research](../pequalnp-watch.md)
