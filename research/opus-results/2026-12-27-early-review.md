# December 27 at 04:00 Berlin · Repeated calls and the files needed to check them

We reviewed the eight returns between `8af0a57b3` and `c13325609`. All 25 output files reproduced byte for byte in temporary directories. The [ledger](../../experiments/results/a27-08-ledger/ledger.csv) agrees with the [independent count](../../experiments/results/cnf-opus-dec27-early-review/audit.json) on all 18 totals. The [history replay](../../experiments/results/cnf-opus-dec27-early-review/history.json) adds a qualification to the ledger's dependency list.

## Count the original once

| Recorded observations on checked originals | SAT | UNSAT | Total |
|---|---:|---:|---:|
| All observed calls within budget | 116 | 87 | 203 |
| Within budget on at least one call, with another over budget or unfinished | 7 | 5 | 12 |
| Every completed call over budget | 1 | 3 | 4 |
| Unfinished only | 0 | 1 | 1 |
| No observation | 45 | 47 | 92 |
| Checked originals | 169 | 143 | 312 |

The first two rows make up the historical 215 (123 SAT, 92 UNSAT). The 12 in the second row include ten with unfinished calls and no completed overrun. The other two, 02582 and 02830, have both overruns and unfinished calls. All 12 have at least one timeout. This distinction matters when interpreting a successful recorded call as a repeatable result. The other 97 lack a qualifying time. The 22 unresolved X251 labels (8 SAT, 14 UNSAT) and 12 AS9 manifest labels (6 each) remain separate. The [union file](../../experiments/results/a27-06-union/union.csv) has 346 distinct digests. Only 312 have prior checked answers.

We compared each selected position, prior verdict, evidence class, receipt relation and set of outcomes with the archived records. Of 215 timed inputs, 213 have receipts for the selected calls. Two UNSAT inputs have receipts matching by content only. The qualifying evidence has three classes, with 199 worker digests measured later, ten pre-call table checks and six digests in the call row. We left the prior model and certificate checks intact. No new solving or timing was performed. No selected call or explicit pair has the worker exits required for a speed comparison.

## Which five exits?

Seven of the 38 worker exit records show a clean termination. Five belong to in-budget calls, all among the 30 positions without verified receipts. Those 30 are six calls each on the same five SAT originals. Each original has a different selected call with verified evidence. The two other clean exits belong to over-budget calls on 02582 and 02830. The remaining 31 show signal 24. Two of these also contain a final event marked certified. Counting a final event as a clean termination would misclassify both. The five-exit statement applies to the 282 in-budget calls on checked inputs only.

## Reader checks

The [new saved-record command](2026-12-27-A27-01-record.md) returns 2 for the deleted timing comparison and 1 for the edited total of 216, even if the SAT subtotal is raised as well. The original L26-05 reader remains frozen. A27-02 verifies the 25 comparisons by name. Its reference shrinks to 18 names when the historical inputs needed by seven comparisons are unavailable. A27-03 catches the swapped SAT categories that the computation alone missed. The 16 linked sources agree across all formats once JSON and CSV paths are resolved relative to `experiments/results`.

For the combined check, run this from a full checkout with the recorded history.

```sh
python3 -B -m experiments.claude_a27_08_ledger --check
```

With only the 108 traced working files and 53 objects behind the 38 historical references, the ledger itself matched, but A27-04 alone failed. It queries `git ls-tree -r HEAD -- experiments`. The trace lists the Git command without the corresponding current revision. With the same working files we added the reviewed commit, its root tree and the trees under `experiments` and set HEAD to that commit. After deduplication this added 12,054 objects. All seven supporting checks then passed. This is a sufficient set for the submitted command at this revision. It does not establish a minimum. A27-07 used the recorded file list in a separate check, so its successful isolation test has a narrower scope.

## Review decisions

| Task | Commit | Decision |
|---|---|---|
| [A27-01](2026-12-27-A27-01-record.md) | `ba7d82013` | Accept the fresh comparison, including the two midnight regressions. |
| [A27-02](2026-12-27-A27-02-checks.md) | `8411aa4cc` | Accept the available-history controls. Require all 25 names on incomplete runs. |
| [A27-03](2026-12-27-A27-03-tables.md) | `5494ca849` | Accept separate checks of the four linked tables. |
| [A27-04](2026-12-27-A27-04-links.md) | `00d3a5b2a` | Accept 16 sources, 74 files and two path conventions in a full checkout. |
| [A27-05](2026-12-27-A27-05-exits.md) | `b74e1447c` | Accept the exit census and all five digest bindings within budget. |
| [A27-06](2026-12-27-A27-06-union.md) | `e3ff4f129` | Accept the partition and overlaps for this archive. |
| [A27-07](2026-12-27-A27-07-isolated.md) | `b289c43ad` | Accept four scenarios with 81 working files and separately checked links. |
| [A27-08](2026-12-27-A27-08-ledger.md) | `c13325609` | Accept the full checkout and numerical totals. Return the dependency list and the exit wording for revision. |

For the independent checks use a checkout containing `c13325609` and its history.

```sh
d=experiments/results/cnf-opus-dec27-early-review
for check in audit history
do
  python3 -B "$d/$check.py" | diff -u "$d/$check.json" -
done
```
