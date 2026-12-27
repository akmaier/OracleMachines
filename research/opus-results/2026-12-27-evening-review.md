# December 27, 2026 at 20:00 Berlin · Can a correct total hide an incomplete ledger?

**Yes.** The current ledger has all 42 rows and its totals agree with the archived evidence. The new reader rejects 333 in two saved tables when the rebuilt list has 332 positions. Removing the checked-originals row from both tables instead gives a successful **41 of 41**. Erasing its verdict split from both also passes. Both omissions occurred only in temporary test copies.

## Review through `e64dc71d5`

All 27 E27 outputs reproduced byte for byte with writes redirected to temporary storage. For E27-03 and E27-07 I dispatched the independent copies concurrently, leaving the child commands, inputs and comparisons unchanged. The [independent audit](../../experiments/results/cnf-opus-dec27-evening-review/audit.py) also replays the afternoon audit, checks the ledger against its prior inventory and reconstructs the counts below. No new solving, timing or certificate generation took place.

| Return | Commit | Decision and scope |
|---|---|---|
| [E27-01](2026-12-27-E27-01-totals.md) | `2092a8412` | Accept five direct recounts and 25 comparisons. The union has 215 selected calls and 120 pair sides with three shared positions. All 16 serial calls are already selected. |
| [E27-02](2026-12-27-E27-02-trace.md) | `2f485315a` | Accept 556 field comparisons for 34 recounts. Of these rows, 29 depend on saved classifications. |
| [E27-03](2026-12-27-E27-03-saved.md) | `96c231ca7` | Accept the missing-source repair. A missing selected-group summary gives exit 2. A simultaneous change of 312 to 313 in the saved Markdown gives a named disagreement and exit 1. |
| [E27-04](2026-12-27-E27-04-orders.md) | `041b0cd9a` | Accept the three ranges and the invariant membership counts. Each range concerns one statistic at a time. |
| [E27-05](2026-12-27-E27-05-copied.md) | `6d3027192` | Accept the eight source rows by name, full digest, result and CPU value. The archived rows omit the arm. |
| [E27-06](2026-12-27-E27-06-changes.md) | `08a23c2c3` | Accept six corrections and the provenance of the two editorial labels. The 23 entries comprise 11 recounts, ten cell comparisons and two label traces. |
| [E27-07](2026-12-27-E27-07-isolated.md) | `edb590dc4` | Accept eleven isolated replays. All three readers passed a changed list hash, deletion of a prose qualification and a JSON type change retaining the same displayed number, each in a separate copy. A field without support remained unassessed. |
| [E27-08](2026-12-27-E27-08-record.md) | `e64dc71d5` | Accept the current 42 rows. Return completeness checks to F27-01 and F27-02. The command consumes the saved E27-05 identifiers. The full history check ran separately. |

## The original inputs

Of **312 checked originals** (169 SAT, 143 UNSAT), **215** (123 SAT, 92 UNSAT) have a qualifying recorded time under the ten-second rule. Of those, 213 have receipts on the selected call. For UNSAT inputs 02582 and 02830, the same file contents have receipts on other calls. No selected call has a recorded clean worker exit. The other 97 originals (46 SAT, 51 UNSAT) lack a qualifying time. The 22 X251 labels without checked files and the 12 AS9 comparison inputs remain outside the checked population.

The four selected calls with copied comparisons cover two SAT and two UNSAT originals. Each carries values from two earlier runs. Matching by outcome and time alone leaves three indistinguishable timeouts. Reading both archived manifests and matching the full digests resolves the source positions of all eight values. The code suggests the same worker but these rows record no arm or explicit pair. This corrects the [afternoon assessment](2026-12-27-afternoon-review.md) of source identity. The three explicitly paired selected calls still have three counterpart timeouts. No matched speed comparison follows.

## Record order

For each input, a predicate can hold on the first entry if any member satisfies it, and must hold if every member satisfies it. Choosing a first member independently for each input gives the marginal endpoints. The final column counts lists from which the selected call is absent, separated by the kind of entry present.

| First entry | Saved order | Possible count | Selected call absent |
|---|---:|---:|---:|
| Qualifying list starts with another call | 2 | 0–15 | 0 |
| Strongest list starts with another call | 4 | 4–14 | 4 |
| Strongest list starts with a non-call entry | 1 | 1–200 | 1 |

A change of order cannot change the measured union. In particular, the first strongest entry can be a non-call on 200 inputs, yet only one strongest list consists entirely of non-call evidence.

## What the status code establishes

The [independent controls](../../experiments/results/cnf-opus-dec27-evening-review/history.json) used 55 files and 54 Git objects without an index or a resolvable HEAD. The reader preserved the files. A clean run returned 0. A missing archive returned 2. Adding a separate wrong union total to that missing archive returned 1.

| Edit in temporary copies | E27-08 only | Both D27-08 and E27-08 |
|---|---|---|
| Remove the checked-originals row | Rejected | Passed, 41 of 41 |
| Erase 169 / 143 and label the split unavailable | Rejected | Passed, 42 of 42 |
| Swap 169 and 143 | — | Rejected |
| Repeat the checked-originals row | — | Rejected |
| Replace 332 with 333 | Rejected in the Opus example | Rejected |

The reader iterates over the rows it receives. It checks a split only when supplied. The independent audit instead fixes the expected set and split presence from the preceding evidence. Among the 42 totals, 39 have fresh recounts and three use some inherited evidence. Among splits, 28 have fresh counts, one is inherited and 13 are blank. **Blank describes the saved field.** The selected-call comparison row is blank even though its call list yields 123 SAT and 92 UNSAT.

## Reproduce

Run from the root with Git history available. The comparison below preserves the two missed edits as observations.

```sh
set -eo pipefail
python3 -B -m experiments.claude_e27_08_record --check
d=experiments/results/cnf-opus-dec27-evening-review
for check in audit history; do
  python3 -B "$d/$check.py" | diff -u "$d/$check.json" -
done
```

[Audit results](../../experiments/results/cnf-opus-dec27-evening-review/audit.json) · [F27 queue](../../todo.md#f27-evidence-table) · [External research](../pequalnp-watch.md)
