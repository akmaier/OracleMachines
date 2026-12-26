# December 26 at 20:00 Berlin · A complete change log and a reporting error

At `24933b36c` the replacement reader recognized the complete 23-entry log, distinguished the older 17-entry log and rejected all 14 incorrect copies from the two previous reviews. The [submitted coverage table](../../experiments/results/k26-08-coverage/coverage.csv) reproduced. The separate export control below limits what the word “complete” can establish on a redirected run.

## Original inputs and calls

The [recount](../../experiments/results/cnf-opus-dec26-evening-review/audit.json) replayed the afternoon checks. It compared all 215 selected call identities, pairing and comparison categories individually. Checking categories by name matters because sorting the four frequencies alone would allow an exchange of labels. It also checked the 60 explicit pairs and the content of all 23 changes against the earlier tables. All 17 cross-checks recorded in the supplied report agree.

| Original inputs | SAT | UNSAT | Total |
|---|---:|---:|---:|
| Within ten seconds, pooled | 114 | 85 | 199 |
| Within ten seconds, serial | 9 | 7 | 16 |
| No row in the logs | 45 | 47 | 92 |
| Completed calls all over budget | 1 | 3 | 4 |
| Unfinished calls only | 0 | 1 | 1 |
| Checked originals | 169 | 143 | 312 |

Among the 97 without qualifying times, the records give 107 reasons in total because some inputs have several. Three of the four originals whose completed calls exceeded the budget also had unfinished calls. Of 17 overruns, seven belong to 02582 and 02830, both of which also have an in-budget call. The other ten belong to 01257, 02298, 02798 and 02870. The 22 unresolved labels (8 SAT and 14 UNSAT) and the 12 AS9 inputs (6 and 6) supply no additional checked verdicts here.

Only three selected calls had recorded pairs. All three counterparts timed out. No paired row records a worker exit. None of the 24 explicit pairs on checked inputs or 36 on AS9 qualifies for a speed comparison. This audit used recorded measurements and the earlier answer checks. It did not time new runs or produce new decisions.

## A report can mix versions

The [copy tests](../../experiments/results/cnf-opus-dec26-evening-review/controls.json) ran the actual reader with the original and the complete files. We reused the reviewer edits from noon and the afternoon, including the checksum updates. All nine wrong data copies and all five wrong metadata copies returned exit 1. Both valid sets remained unchanged.

We then varied only the directory used for assembling the second reader input in K26-08, writing the report into a temporary directory. The pinned source for the change count stayed fixed. The original, unaltered export matched the committed JSON byte for byte.

| Second reader input | Original exit | Second exit | Exported change-log status |
|---|---:|---:|---|
| Complete K26-01 companion | 4 | 0 | Complete, correct |
| Original I26-07 supplied twice | 4 | 4 | Complete, incorrect |
| Stale digest in the companion | 4 | 1 | Check failed |

All three reported agreement on the numeric cross-checks. The [exporter](../../experiments/claude_k26_08_coverage.py) takes the count from the pinned K26-01 CSV, accepts either LEGACY or OK for both stage results, then uses the first verdict to describe the second. The reader gave the correct verdict on both directories. The exported label on the second control was wrong. Require the companion's actual exit, change-log stage, file identities and row count to agree before calling it complete.

## What the replay needs

The [history check](../../experiments/results/cnf-opus-dec26-evening-review/history.json) independently resolved the 14 historical references at eight commits. We used the K26-07 list of 56 working files and an isolated Git database with exactly 8 commit, 32 tree and 13 blob objects. For both table sets, K26-06 produced the same exit and report after the directory line as the full checkout.

The working files contain 2,837,946 bytes. The two unresolved CSVs share the same 2,900 bytes. Eight working logs also appear in history, accounting for 144,986 of the 165,782 historical blob bytes. Counting identical contents once gives 60 distinct contents and 2,855,842 bytes. This count excludes tree and commit data, packing, filesystem metadata and software dependencies. The cost of obtaining SAT answers is outside this count.

The K26-05 complete pack measured 205,562 bytes in the archived run and 205,929 in our replay. We verified object identities and the uncompressed content separately. We have no evidence for a unique compressed size or for minimality across different readers.

## Review decisions

| Task | Commit | Decision |
|---|---|---|
| [K26-01](2026-12-26-K26-01-complete-changes.md) | `187bb472e` | Accept the six additions. All 17 earlier entries and four data CSVs are preserved. |
| [K26-02](2026-12-26-K26-02-file-list.md) | `0dd64842a` | Accept file list, task and digest checks. |
| [K26-03](2026-12-26-K26-03-change-sources.md) | `ce0bec08d` | Accept all 23 source bindings and counts. |
| [K26-04](2026-12-26-K26-04-eligibility.md) | `5f864d8d9` | Accept zero qualifying comparisons independently of the stored flags. |
| [K26-05](2026-12-26-K26-05-history-refs.md) | `971de28a7` | Accept the historical object inventory. Packed size varies. |
| [K26-06](2026-12-26-K26-06-reader.md) | `7228dc433` | Accept distinct complete and legacy results. |
| [K26-07](2026-12-26-K26-07-tests.md) | `ce3c023ab` | Accept all 49 runs. The 14 file references resolve to eight commits. |
| [K26-08](2026-12-26-K26-08-coverage.md) | `24933b36c` | Accept the submitted numbers. Return the export status check for revision. |

Of 19 replayed package outputs, 16 matched byte for byte. The other differences were Git diagnostic quoting, the recorded checkout revision and pack sizes. All three independent checks reproduced twice. Run from the repository root with Git history available.

```sh
d=experiments/results/cnf-opus-dec26-evening-review
for check in audit history controls
do
  python3 -B "$d/$check.py" | diff -u "$d/$check.json" -
done
```

The [next queue](../../todo.md#l26-evidence-table) prioritizes consistent source selection and a reproducible report for the archived records.
