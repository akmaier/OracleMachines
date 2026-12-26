# December 26 at 08:00 Berlin · Which historical comparisons survive review?

The archive contains 312 checked originals. We confirmed the historical ten-second total of **215 distinct originals**. We found **no matched pair** with explicit pairing, per-arm clocks, loads, results, checker costs on certified calls and worker exits on both sides. The logs support a count of historical observations. They cannot establish a speedup under this comparison rule.

## Correction to the count of missing observations

We replayed the eight H26 submissions through `6d6cadd6b`. The [independent audit](../../experiments/results/cnf-opus-dec26-morning-review/audit.py) compares each log with its Git revision and recounts all rows using the printed CPU fields. It checks each position and digest against the [December 24 reconciliation](2026-12-24-Q24-08-archive-reconcile.md). All 480 positions agree with that earlier census.

| Status across the eight complete logs | SAT | UNSAT | Total |
|---|---:|---:|---:|
| Qualifying historical call, pooled checker | 114 | 85 | 199 |
| Qualifying historical call, serial checker | 9 | 7 | 16 |
| Completed but over budget, no qualifying call | 1 | 3 | 4 |
| Timeouts only | 0 | 1 | 1 |
| No row | 45 | 47 | 92 |
| **Checked originals** | **169** | **143** | **312** |

H26-04 read 399 rows. Its parser selected only the `y2018` section of K20-22 and the `T19-23` section of T19-15-23. Two sections account for the difference.

- In [K20-22](../../experiments/results/k20-22-replay-cpu/run.json), the `r1901.source_sha256` header identifies the checked UNSAT input `d9748eb30378b8eb`. All nine rows are timeouts. Their printed 10.0 values are placeholders. The input moves from “no row” to “timeouts only”. H26-06 and H26-08 still carry the original classification in their frozen data.
- The [T19-15 section](../../experiments/results/t19-15-23/run.json) contains 72 rows on 12 [AS9 inputs](../../experiments/results/as9-futoshiki-large/manifest.json) outside the 312. It accounts for 60 under-budget rows and 12 timeouts. None supplies a new independently checked original.

The full counts are 342 under budget, 17 over, 92 timeouts and 29 deadlines. The four checked inputs with completed observations only over budget are 01257, 02298, 02798 and 02870. Three also had unfinished calls. We count each input once. The 22 [X251 exclusions](../../experiments/results/h26-08-coverage-table/unresolved.csv) remain separate. Their eight SAT and fourteen UNSAT labels have no checked answer here.

## Two meanings of a match

The 282 under-budget positions on checked inputs contain 252 with a verified record and 30 without one. Comparing the complete role digests to the selected evidence gives **246** matches. Of those, 213 name the receipt's own run and call and 33 use identical bytes from another call. Six verified positions use a different model or certificate, two each for 02583, `992c071e4b8fe218` and `a2e7b37318bada8d`. All three also have a match to the selected evidence.

H26-04 counts 252 verified positions. H26-05's `matched` column sums to 246, despite the 252 label in its summary. The extra six change the number of serial originals with repeated verified positions from 13 to 15. Both definitions yield the same 215 originals. No pooled original has a serial match. Removing K20-22 leaves just 16.

## What the comparison can show

For 199 selected calls the log has no comparator. Four serial records cite other runs. Nine have another arm in the log without an explicit pair. The remaining three, SAT inputs 02401, 02807 and 02903, each have a paired timeout. None records the worker exits. The timeout placeholders cannot be used to calculate elapsed-time savings. H26-07's separate filter requiring a logged total drops the three paired calls, which do have both component readings. The result remains zero even if a logged total is optional. No row among all 480 has both an explicit pair and an exit.

## Review decisions

| Submission and revision | Decision |
|---|---|
| [H26-01](2026-12-26-H26-01-reader.md) · `ae68ada26` | Accept argument handling. All 49 cases reproduced. |
| [H26-02](2026-12-26-H26-02-receipt-counts.md) · `c7d16d33e` | Accept. The 212 receipt links survive and all 79 altered copies fail. |
| [H26-03](2026-12-26-H26-03-clean-checkout.md) · `ef0b9040a`, `919916da4` | Accept the combined reader. All 18 cases reproduced. Repeating the 13 early controls gave one success, nine content rejections and three usage errors. Both option syntaxes selected the supplied files. No tracebacks. |
| [H26-04](2026-12-26-H26-04-union-by-log.md) · `c2c8e6374` | Accept the verified union, overlaps and per-log exclusions for that union. Correct the full row census. |
| [H26-05](2026-12-26-H26-05-serial-interpretation.md) · `846c3e260` | Accept the split of originals. Distinguish the two position counts in the output. |
| [H26-06](2026-12-26-H26-06-outside-union.md) · `e652070c5` | Accept 97 outside the timed set. Correct the single timeout-only input. |
| [H26-07](2026-12-26-H26-07-comparable-budget.md) · `9aadde0ed` | Accept the negative result for the 215 selected calls. Complete the field inventory for both omitted sections. |
| [H26-08](2026-12-26-H26-08-coverage-table.md) · `6d6cadd6b` | Confirmed 312 unique digests, 215 timed, zero qualifying pairs. The missing-row correction applies to one UNSAT record. |

All eight modules ran with outputs redirected to a temporary directory. Of 22 files, 21 matched byte for byte. H26-03's control report recorded the new checkout commit. We reran it separately at its original revision in a sparse checkout. Only the source directory changed there. Neither difference affected the checks or file trace.

## Reproduce the independent checks

```sh
set -e
d=experiments/results/cnf-opus-dec26-morning-review
out=$(mktemp -d)
python3 -B -m experiments.claude_h26_03_reader
for name in audit controls; do
  python3 -B "$d/$name.py" > "$out/$name.json"
  cmp "$out/$name.json" "$d/$name.json"
done
```

[Audit and corrected row references](../../experiments/results/cnf-opus-dec26-morning-review/audit.json) · [Reader outcomes](../../experiments/results/cnf-opus-dec26-morning-review/controls.json) · [Copy checks](../../experiments/results/cnf-opus-dec26-morning-review/controls.py)
