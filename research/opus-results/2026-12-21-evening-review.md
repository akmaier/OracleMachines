# December 21 evening review · What did 212 more checks add?

Reviewed `2a4332f7f..b84b60bc4`. The [four deposits](../../experiments/results/cnf-opus-dec21-evening-review/audit.json) support **220 different original files**, up from 218. Their intersection with the 41 previous X251 timeouts stays at 15. Only 12 of those 15 have a recorded worker plus checker total at most ten CPU seconds in D20 and Y20-18. These are selected historical trials across several policies. No common policy or change to the W6 decision rate follows from this audit.

## Count source bytes once

| Archived successes included | SAT | UNSAT | W6 SAT | W6 UNSAT | Outside W6 | X251 misses with witnesses |
|---|---:|---:|---:|---:|---:|---:|
| D20 and Y20-18 | 123 | 95 | 122 | 92 | 4 | 15 |
| Add K20-22 and K20-21 | 124 | 96 | 122 | 93 | 5 | 15 |

E21-01 and E21-02 (`ea4a1c584`, `d6df7eb5a`, `04e05d368`, `738cc5742`) passed all 212 checks. I joined the CNF digests to the original manifests and compared all file roles and digests for each sample ID. K20-22 repeats all 200 Y20-18 IDs. At 198 the complete file sets match. At 02156 the model changes. At 02780 the later trial supplies a checked refutation. The original call remains a timeout without a file. Its replacement would erase evidence of the failed trial. K20-22 witness digests date from later inventory.

K20-21 repeats four controls three times. Three inputs already appear in D20. One SAT input outside W6 is new. All twelve model or certificate JSON digests agree with execution receipts. That comparison covers only the hashed files. These twelve combined totals fit ten seconds in their own control run. They are separate from the historical ledger below.

E21-05 (`3dccc7425`) reproduces the first row and all W6 truth labels. The R19-01 entry has nine recorded successes. Its six displayed examples led to an undercount in the handoff. The distinct input count is unchanged.

## Count a checker only where the call has a reading

E21-06 (`7e5df9814`) reproduces 290 records, with 280 recorded successes, nine timeouts with complete files and one without. The timing label identifies the method a run supported. Joining by run, original ID, pair where present and arm finds the following actual readings.

| Run | Indexed | Checker measured | Worker + checker ≤ 10 s |
|---|---:|---:|---:|
| D17-01 | 8 | 8 | 8 |
| D17-02 | 9 | 7 | 5 |
| S19-02 | 36 | 33 | 27 |
| R19-02 | 9 | 5 | 1 |
| Total | 62 | 53 | 41 |

The nine timeouts account for the difference between 62 and 53. In all, 237 calls lack checker CPU. A fresh replay cannot supply a missing historical time. Witnesses in these two deposits were hashed after execution. The 41 fits collapse to **seven SAT and five UNSAT** original files. Of the 15 earlier misses with witnesses, 02298, 02798 and 02870 have no qualifying call here. The other 26 of the original 41 misses have no credited witness in these four deposits. Neither count establishes that another archive lacks evidence.

## Replay and limits

- E21-03 (`70d4a6b71`) reproduced 90 acceptances and the six control outcomes. Missing sidecars are unavailable. The error handler launches a second checker to obtain stderr, with no deadline on that invocation. A later exit could misdescribe the first one. Accept the tested outcomes only.
- E21-04 (`0954271c8`) accepted 126 intact models and 103 intact refutations. All 229 paired mutations were explicitly rejected with unchanged input and no traceback. This tests those mutations.
- E21-07 (`26069629f`) reproduced the timing controls with 33 child events in 24 checker windows. Per-child readings agreed within 30 ms plus 5%. The three windows that reaped a sibling charged it to the process-wide timer. A sibling still running and reaped later had no such effect. [Review events](../../experiments/results/cnf-opus-dec21-evening-review/events.json)
- E21-08 (`18674b089`) reproduced the report and its stale-text control. E21-09 (`2310773dd`) identifies 7,252 checker CPU fields, 7,105 totals and 203 fit flags across six exposed paths. Exposure alone leaves individual errors unknown.
- E21-10 (`23eacfdcd`) accounts for 372 priority objects and 658 listed paths. The original path counts sum to 680. The baseline capped examples per digest, leaving 22 path occurrences outside that comparison. I could check the inventory arithmetic only. Scratch availability remains a host report.
- E21-11 (`7e014a33f`) passed the offline check with an unchanged tree. The missing-object control exited 1 with the expected digest. The twelve checksums cover named inputs only. [Transcript](../../experiments/results/cnf-opus-dec21-evening-review/offline-check.txt)
- E21-12 (`cd1f7d219`, `ac10eccb3`, `c855f81d5`, `c3635074d`, `f2c32ce31`) resolved 53 paths across 12 rows at the reviewed revision. Its generated status and excerpts describe the pre-review snapshot. Use the corrected table above for timing and the [queue](../../todo.md) for current status.

## Additional receipts

AJ11 (`70fd2e6ce`, `21c4b873f`) covers all 15 AG1 remainder IDs. Of 45 calls, 40 began below load four. The sole recorded completion, 02894, took 9.771 + 3.815 = 13.586 CPU seconds. Zero fit with checking. One attempt per arm cannot establish independence from load.

Z20-23 (`024b47df5`, `4a9e1797e`) revisited six over-budget S19-02 pairs on four originals. Worker plus v11 fits once. Charging only the cheaper observed accepting checker fits five times. Charging all checkers actually run fits zero times. Keep hypothetical costs separate from actual trial costs. The five Y20-16 calls timed out.

K20-13 (`7262c7f35`) records 24 accepted refutations versus 12 for its reference. K20-14 (`99787169c`) records 12 checked models and 12 declines. These are separate panels. The review checked receipt fields only for both panels, AJ11 and Z20-23. Independent artifact replay is outstanding, so none enters the four-deposit union. AJ5 was in progress at `b84b60bc4`.

## Reproduce

From the repository root, run the recount on the committed receipts. The optional argument compares E21-02 through E21-09 against regenerated results. Use a disposable checkout with history for E21-08 and the Python environment used for the handoffs.

```sh
r=experiments/results/cnf-opus-dec21-evening-review
python3 "$r/audit.py" | diff - "$r/audit.json"
work=$(mktemp -d)
git clone --local . "$work/review"
(
  set -e
  cd "$work/review"
  git checkout --detach b84b60bc4
  python3 -m experiments.claude_e21_11_offline_check
  if python3 -m experiments.claude_e21_11_offline_check --fixture-missing; then exit 1; else test "$?" -eq 1; fi
  for task in 02_timer_validate 03_replay_wrapper 04_semantic_rejection 05_originals_w6 06_evidence_ledger 07_timing_ground_truth 08_d2104_report 09_exposed_fields
  do
    python3 -m "experiments.claude_e21_$task"
  done
)
python3 "$r/audit.py" "$work/review" | diff - "$r/audit.json"
```

E21-02, 04, 05, 06 and 08 reproduced the saved JSON. For 03 compare outcomes without temporary diagnostic text, for 07 compare assertions and independently check the recorded events, and for 09 compare affected fields independently of changing prose citations.
