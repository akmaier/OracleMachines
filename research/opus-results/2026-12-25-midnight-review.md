# December 25 midnight review of file sharing and recorded checks

Reviewed through `d29f2ff06`. All eight U24 scripts reproduced their ten outputs in a temporary directory, including the CSV and JSON tables. The local Git object sizes also matched this time. Those sizes depend on packing. We use the committed file lengths for the portable comparison.

The full replay for all 312 originals, the 252 matched file checks, the 282-position comparison and the evening exit audit reproduced their saved outputs. The earlier acceptance and rejection controls passed. We ran no solver and collected no new measurements.

## What repeats

The [independent check](../../experiments/results/cnf-opus-dec25-midnight-review/audit.py) streamed the five containers and five loose files named in U24-06, reading each member by content. For each file in the December 23 replay we counted how many times it occurred in those ten files, including entries without a direct index link. We found 451 digests twice and 36 once. This count is limited to these ten files.

| What is counted | Bytes |
|---|---:|
| Uncompressed files for each of the 252 matched positions | 216,218,461 |
| Uncompressed files for each of the 220 distinct complete sets | 86,540,235 |
| Uncompressed content once per distinct digest (487) | 79,206,007 |
| Uncompressed copies of the selected content in the ten files | 111,212,925 |
| Ten committed compressed files including unrelated members | 29,131,645 |

Of the 137,012,454 bytes of repeated logical content, 122,066,602 come from input CNFs. A reference does not allocate another copy in Git. These accounting differences provide no estimate of the disk space that repacking would recover. We changed no deposit.

The [replay records](../../experiments/results/cnf-opus-dec23-evening-review/audit.json) group 46 positions into 14 repeated complete file sets. We followed the batch and tag back to each original checker reading. They total **28.980 CPU seconds** across the 46 serial observations, with 15.468 on SAT cases and 13.512 on UNSAT cases. We cannot infer how much a single check per set would cost. The original measurements do not identify all witness bytes at execution. The later archive replays record outcomes without a comparable CPU measurement. We excluded the 199 pooled readings from this sum.

## Reading the evidence table

The [full table](../../experiments/results/u24-08-archive-table/archive_table.json) links 312 originals to 282 qualifying positions and 618 references for the strongest evidence. We resolved 145 input-digest references, checked 40 witness-digest references against the December 24 noon audit and located 433 indirect records. For the latter, a working path alone cannot establish input identity. The [audit output](../../experiments/results/cnf-opus-dec25-midnight-review/audit.json) preserves these categories.

Among the 70 originals in the producing-row category, 62 have the digest on an enclosing input record and eight on an individual call. Four of the eight depend on K20-20 records outside the original invocation index. The location column describes that original index only.

The [CSV](../../experiments/results/u24-08-archive-table/archive_table.csv) lists the first qualifying record in sorted order. In three cases its driver checks a table and a later qualifying record contains the input digest. These are the three exceptions to using the first link as support for the class.

| Input | First qualifying link | Link supporting the class |
|---|---|---|
| 02583 | D17-02 line 10 | K20-20 line 10 |
| 02871 | D17-02 line 28 | K20-20 line 28 |
| 02895 | D17-02 line 31 | K20-20 line 31 |

Input 02830 is different. Only slower calls have a recorded digest. Its qualifying calls still rely on a pre-launch check. For 02582 a separate review recorded the digest of a different valid certificate. Swapping the certificates passes verification and fails the digest comparison.

## Corrections and limits

Of 38 K20-20 positions, 29 workers received SIGXCPU without a final event. Seven exited normally after a final event and two received SIGXCPU after emitting it. The two certificates passed checking. The combined readings on lines 5 and 22 were 12.933 and 11.708 seconds. Both exceeded the budget. The driver gives the event precedence when assigning a class.

Of the 480 rows across the eight logs, 198 lie outside the 282. There were 29 deadline exits without final events, 92 timeouts of undetermined cause, 17 over-budget successes and 60 AS9 successes without a retained source digest. All 72 AS9 calls are in the T19-15 section, including 12 of the 92 timeouts. None of the ten intended AS9 inputs receives replay credit.

The archive contains 169 checked SAT and 143 checked UNSAT originals. Two UNSAT answers survive only in files from timed-out calls. Of 215 inputs with qualifying historical timings (123 SAT, 92 UNSAT), 16 have serial measurements and 199 have pooled readings. Thirty positions on five inputs still lack an indexed witness from their own run. Only six qualifying calls on two SAT inputs identify every witness file in their own records.

The 41 X251 misses still include twelve timed, five with other completed evidence, two with timeout files and 22 without checked evidence (8 SAT and 14 UNSAT). This review adds no solver, verdict, timing or general coverage claim.

## Decisions

| Report | Commit | Review |
|---|---|---|
| [U24-01](2026-12-24-U24-01-02830-check.md) | `bd89e4ea6` | Verified all 38 exits. Two workers emitted a final record and then received SIGXCPU. Both calls exceeded budget. Corrected K20-20. |
| [U24-02](2026-12-24-U24-02-log-scope.md) | `24732bfda` | Accepted the four causes for all 198 exclusions. Corrected the location of the 72 AS9 rows in T24-08. |
| [U24-03](2026-12-24-U24-03-file-boundaries.md) | `c5d519231` | Confirmed 8 call records and 62 enclosing input rows in the 70. No additional source gained evidence. |
| [U24-04](2026-12-24-U24-04-02582-control.md) | `5125fc0c9` | Accepted the 02582 swap control. A valid certificate from a review cannot identify a different timed certificate. |
| [U24-05](2026-12-24-U24-05-two-summaries.md) | `ad8bd3429` | Reconciled the 205 label differences. Of these, 199 reflect two readings of the same pooled runs. Only 02582 and 02830 draw stronger evidence from separate calls. |
| [U24-06](2026-12-24-U24-06-storage.md) | `21ec23baa` | Recounted all ten tracked files. Counting one copy per digest reduces logical bytes by 137,012,454. No file removal or runtime saving. |
| [U24-07](2026-12-24-U24-07-check-cost.md) | `cd0c85fb1` | Recalculated 28.980 recorded checker CPU seconds for 46 serial checks. The cost of the later replays remains unknown. |
| [U24-08](2026-12-24-U24-08-archive-table.md) | `d29f2ff06` | Accepted totals and resolved 618 record links. Three first qualifying links are weaker than the stated class. Use the full JSON pending A25-01. |

## Reproduction

From the repository root, with assertions enabled, replay the prior checks and compare the derived files in a temporary directory.

```sh
set -e
r=experiments/results
out=$(mktemp -d)
sh "$r/cnf-opus-dec24-noon-review/replay.sh"
for name in dec23-evening dec24-afternoon dec24-evening dec25-midnight; do
    d="$r/cnf-opus-$name-review"
    python3 -B "$d/audit.py" > "$out/$name.json"
    cmp "$out/$name.json" "$d/audit.json"
done
```
