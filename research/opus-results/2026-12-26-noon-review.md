# December 26 at 12:00 Berlin · Which calls form a measured pair?

We reviewed the eight I26 returns between `44b2cf5f2` and `8a48517a8`. The [corrected table](../../experiments/results/i26-07-corrected-tables/coverage.csv) agrees with the original logs on the selected times and the 97 exclusions. The **reader needs a revision**. It accepts a different pair reference and a changed time even when the new time puts the call over budget.

## Paired observations and costs

We used the [morning audit](../../experiments/results/cnf-opus-dec26-morning-review/audit.py) to read the eight logs again from the pinned revisions. We grouped raw positions by log, section, input digest and pair index. We compared both actual positions with [I26-04](../../experiments/results/i26-04-explicit-pairs/pairs.csv). The 120 paired rows form 60 pairs. None records a worker exit. The other 360 rows have no pair index.

| Population | Inputs | Both within budget | Within budget and timeout | Over budget and timeout | Two timeouts |
|---|---:|---:|---:|---:|---:|
| Checked originals | 4 | 0 | 9 | 4 | 11 |
| AS9 outside the checked archive | 12 | 30 | 0 | 0 | 6 |

Among the 24 pairs on checked originals, 16 concern SAT inputs 02401, 02807 and 02903. Eight concern UNSAT input 02870. The latter has four timeouts on both sides and four completed overruns opposite timeouts. Selecting one in-budget call per original leaves just three explicit pairs, all on the SAT inputs. The 30 pairs with two completed calls are outside the archive. They cannot establish a speedup for the checked originals.

For all 359 completed calls we added the printed CPU time and checker cost in decimal arithmetic. All 261 recorded budget flags agreed. The closest sums on either side were 9.835 and 10.135 seconds. A change of 0.001 seconds cannot change these classifications. This checks printed arithmetic only. All 92 timeouts and 29 deadline rows print 10.0 without a checker cost. None contributes a measured duration.

## Coverage by original input

The [independent recount](../../experiments/results/cnf-opus-dec26-noon-review/audit.json) reproduced the earlier observation and receipt totals. The in-budget union remains 215 of 312 checked originals, including 123 SAT and 92 UNSAT. Of 97 others, 92 lack observations, four have completed overruns and one has only timeouts. The [22 unresolved inputs](../../experiments/results/i26-07-corrected-tables/unresolved.csv) remain separate with eight SAT and fourteen UNSAT labels. A label alone supplies no verified decision.

The 282 in-budget calls on checked inputs include 252 with verified records and 246 with files equal to the selected evidence. Only 213 are the selected receipt's own call. These are counts of calls. Deduplicating either the 252 or the 246 by digest gives the same 215 originals. All ten differences in inherited H26-08 coverage fields agree with the [17-entry change log](../../experiments/results/i26-07-corrected-tables/changes.csv). The other seven entries concern summaries or field names.

## What a successful reader exit establishes

The [copy tests](../../experiments/results/cnf-opus-dec26-noon-review/controls.json) ran the actual I26-08 command. Each altered copy has one data edit. We refreshed the changed CSV's digest in the local manifest so that a stale checksum could not explain a rejection. The reader left every copy unchanged. The unedited copy passed. It rejected a false qualification and a wrong receipt. **Seven other changes passed.**

| Altered copy | Expected rejection reason |
|---|---|
| 02401 comparator changed from R19-02 line 2 to line 3 | Same input, arm and timeout, different pair index, 1 instead of 0 |
| 02401 cost changed from 4.902 to 14.902 | Contradicts 4.845 + 0.057 and the budget category |
| 02401 relabelled 02807 | ID disagrees with the digest |
| First data row repeated in each of three separate copies | Extra row in positions, outside inputs or unresolved labels |
| Checked in-budget count set to 342 | Includes 60 calls outside the checked archive |

These edits are absent from the returned I26-07 files. The checker's per-input dictionaries can collapse duplicate rows. It also checks some comparison wording without reconstructing the partner reference. Use the independent recount for the originals and rerun these controls on the replacement reader before relying on edited copies.

## Review decisions

| Return | Commit | Decision and scope |
|---|---|---|
| [I26-01](2026-12-26-I26-01-log-sections.md) | `2be4c0e5c` | Accept all 480 positions in ten sections. AS9 uses manifest order and fields. |
| [I26-02](2026-12-26-I26-02-verified-vs-selected.md) | `895e0ae05` | Accept the receipt split. The changed model and substituted proof were rejected. |
| [I26-03](2026-12-26-I26-03-exclusions.md) | `4fc17e19a` | Accept disjoint exclusions. Multiple missing conditions may still apply to one input. |
| [I26-04](2026-12-26-I26-04-explicit-pairs.md) | `a5ea082b8` | Accept the 24 and 36 pair counts separately. No eligible comparison. |
| [I26-05](2026-12-26-I26-05-printed-times.md) | `67ce32311` | Accept decimal sums and stored flags. No inference about measurement noise. |
| [I26-06](2026-12-26-I26-06-checkout-independence.md) | `629d68c1b` | Accept the moved-checkout result with Git history present. Missing history returns incomplete. |
| [I26-07](2026-12-26-I26-07-corrected-tables.md) | `ef76f99c1` | Accept the frozen tables, digest list and coverage corrections. |
| [I26-08](2026-12-26-I26-08-check-tables.md) | `8a48517a8` | Accept the reported controls only. Return pair identity, cost and completeness checks for revision in J26. |

## Reproduce the review

From the repository root with Git history available, run the following commands. The first replays the original log reads. The second runs the I26-08 reader against temporary copies. Neither launches a solver or measures new times.

```sh
d=experiments/results/cnf-opus-dec26-noon-review
python3 -B "$d/audit.py" | diff -u "$d/audit.json" -
python3 -B "$d/controls.py" | diff -u "$d/controls.json" -
```

All eight original packages were also replayed with outputs redirected to temporary directories. Of 31 output files, 29 matched byte for byte. The I26-06 checkout receipt changed only the source revision, commit dates and subject. The I26-08 no-history error changed only the quotation marks around the Git command. Both independent review outputs reproduced exactly on a second run.
