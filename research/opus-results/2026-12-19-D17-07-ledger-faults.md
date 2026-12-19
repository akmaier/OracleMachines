# D17-07 — ledger faults: a validating reporter rejects a missing or duplicated row and turns a checker error into an explicit unknown; the naive counts change silently in every case

Task (todo.md D17-07): inject a missing row, a duplicated row and a checker error into a temporary copy of AG1 and
AC17. Show that the reporting path either rejects the altered ledger or records an explicit unknown. Preserve canonical
hashes.

**Result: shown.** The reporter is `experiments/claude_d17_07_ledger_faults.py`. Its rows must match the manifest's key set exactly, and a certified artifact without an ok replay counts as UNKNOWN, giving the per-arm count as an interval.

- **Missing row:** REJECT, naming the missing key.
- **Duplicated row:** REJECT, naming the duplicated key.
- **Checker error:** OK_WITH_UNKNOWN, with that arm's count published as [decided, decided + 1].
- **Canonical hashes:** the committed ledgers were only read; their sha256 is identical before and after.
- **Naive counting** (certified and replayed rows, no key check, as the original summaries count) gives a wrong number without any warning in all three cases.

## Results

The faulted row is the first manifest row:

- AG1: `02186`, an undecided random UNSAT source;
- AC17: `2e4f8999…`, Langford n = 5, decided by all arms.

The checker error replaces the replay of the first certified arm with "error: verifier crashed":

- AG1: v7k23 on `02298`;
- AC17: v7k23 on `2e4f8999…`.

| ledger | fault | reporter | naive count |
|---|---|---|---|
| AG1 (41 rows; v7k23 / v7k23t / v7k25) | none | OK: 13 / 12 / 13 | 13 / 12 / 13 |
| | missing `02186` | **REJECT** (missing: 02186) | 13 / 12 / 13 on **40 rows**. Unchanged, because the row was undecided; the denominator silently shrinks. |
| | duplicate `02186` | **REJECT** (duplicate: 02186) | 13 / 12 / 13 on **42 rows** |
| | checker error, v7k23 on 02298 | **OK_WITH_UNKNOWN**: v7k23 [12, 13], unknown 02298 | **12** / 12 / 13, silently one fewer |
| AC17 (24 rows; v7k23 / v7j / v7k23t) | none | OK: 19 / 19 / 19 | 19 / 19 / 19 |
| | missing `2e4f8999…` | **REJECT** | **18 / 18 / 18** on 23 rows |
| | duplicate | **REJECT** | **20 / 20 / 20** on 25 rows |
| | checker error, v7k23 | **OK_WITH_UNKNOWN**: v7k23 [18, 19] | **18** / 19 / 19 |

| ledger | sha256 before = after | faulted copies' sha256 |
|---|---|---|
| AG1 `ledger.jsonl` | ✓ | in `run.json` |
| AC17 `eval.jsonl` | ✓ | in `run.json` |

Results are in `experiments/results/d17-07-ledger-faults/run.json`.

## Conclusion

D17-07: the archived reporting paths count whatever rows are present, so a lost, duplicated or unverifiable row changes a published number without notice. Two pieces are enough to make every such fault visible:

- a key-set check against the frozen manifest, which rejects;
- an UNKNOWN class for certified artifacts whose independent check failed, with intervals.

The D17-03 script already asserts the 41-row denominator. The reporter here should front every future summary.
