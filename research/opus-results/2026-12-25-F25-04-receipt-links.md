# F25-04 — Do the receipt links lead to the advertised calls?

Task (todo.md F25-04): resolve every selected receipt path and every matching position from E25-05 directly in the pinned files. Compare run, tag, input and verdict. Flag any receipt field filled from a different source. Test crossed links for 02582 and 02830, an out-of-range index and a repeated tag from a different run.

Script: [`experiments/claude_f25_04_receipt_links.py`](../../experiments/claude_f25_04_receipt_links.py), base `c48b8504a`. It runs in about a second, and two serial runs gave byte-identical outputs. E25-05's files are pinned and left unchanged.

**Outputs**, in `experiments/results/f25-04-receipt-links/`:

| File | sha256 | Holds |
|---|---|---|
| [`receipt_links.csv`](../../experiments/results/f25-04-receipt-links/receipt_links.csv) | `402a10cb…` | one row per companion row (215): what each of its three links resolves to (run, call or tag, original, verdict, set), and how the receipt relates to the match |
| [`receipt_links.json`](../../experiments/results/f25-04-receipt-links/receipt_links.json) | `e752b8a6…` | pins, counts, the two rows whose receipt is another call, flagged cells, and the controls |

**Inputs**, each pinned by full sha256:

- E25-05's `timing_companion.csv` and `companion.json`;
- the Dec 23 noon `replay.json` (`9bf9c56c…`, 258 records);
- the Dec 23 evening verified records;
- the C25-07 manifest;
- F25-01's `digest_columns.csv`;
- the Dec 25 evening audit's log pins;
- D25-02's history references.

The six logs that the companion links to each equal their history revision.

## How the links are resolved

Each companion row has three links. Each is followed in its file by a small path resolver, with no lookup table. A missing key, an index past the end or a line past the end is an error.

| Link | Form | Read at the target |
|---|---|---|
| `receipt_file` + `receipt_path` | `$.records['<source>']` in the noon `replay.json` | `run`, `call`, `hashes` (cnf and witness, plus proof where needed), `label`, `timeout` |
| `match_position` | `<log> line N $` or `<log> $.<rows>[i]` | the run (from the log), the tag rebuilt from the row's own fields, the original (`id` or `name`), the verdict from the in-run replay (`model:ok` / `cert:ok`), and any input digest the row logs |
| `match_verified_record` | `cnf-opus-dec23-evening-review/audit.json $.verified[i]` | `run`, `call`, `hashes`, `label` |

The producers built tags as `<id>_<run>`, `<id>_p<pair>_<arm>`, `<id>__<arm>` or `<id>`, and the rebuilt tag uses the same rule.

**Checks on every row:**

- **Receipt.** Its run and call equal the companion's `receipt_run` and `receipt_call`, and it agrees with the manifest's receipt (run, call, path). Its input is the row's source, its label is the row's verdict, its file set is the selected set, and it records no timeout.
- **Position.** Its run and rebuilt tag equal `match_run` and `match_tag`. It names the same original, it is a certified call, its replay verdict is the row's verdict, and any input digest it logs is the source.
- **Verified record.** Its run and call equal the match, and its input, label and file set equal the source, the verdict and the selected set.

## Result

All 645 links (3 × 215) resolved. Every check held for all 215 rows.

| Receipt versus match | Rows |
|---|---:|
| Same call: same run and tag | 213 |
| Same tag, another run | 2 |

| Original | Receipt | Match | Position |
|---|---|---|---|
| 02582 | D17-02 `02582__v7k23t` | S19-02 `02582__v7k23t` | `s19-02-quiet/runs.jsonl line 6 $` |
| 02830 | D17-02 `02830__v7k23` | S19-02 `02830__v7k23` | `s19-02-quiet/runs.jsonl line 21 $` |

**Agreement between sources.** All 215 receipts hold the selected set. Three positions (D17-01 02807 and 02903, R19-02 02401) log their own input digest, and it equals the source. The other 212 positions identify their original by id or name only.

**No receipt field is filled from a different source.** Each `receipt_run` and `receipt_call` equals its own receipt. Each `match_run` and `match_tag` equals its own position and verified record. In the 213 same-call rows, the two sources agree, so they cannot be told apart. In the two other rows, every cell follows its own link.

## Controls

Each control edits a disposable copy of the companion, which is then checked against the original pinned files. A cell is **flagged** when it differs from its own link's target but equals another source.

| Control | Rejected rows | What the check found |
|---|---|---|
| Receipt links of 02582 and 02830 crossed | 02582, 02830 | `receipt_call` is not the linked receipt's call; receipt input is not the source; the receipt's file set is not the selected one; disagrees with the manifest receipt. `receipt_call` is flagged as matching the position, not the link. |
| Match positions and verified records crossed | 02582, 02830 | the rebuilt tag differs; the position names the other original; the verified record is the other call, with another input and file set. `match_tag` is flagged as matching the receipt. |
| `receipt_run` filled from `match_run` | 02582, 02830 | `receipt_run` S19-02 is not the receipt's D17-02; flagged as filled from the match position |
| Verified record index past the end (`$.verified[252]`, 252 records) | 02582 | index [252] out of range |
| Log line past the end (S19-02 line 39 of 38) | 02582 | line 39 out of range |
| Repeated tag from a different run: 02583's verified record pointed to S19-02 `02583__v7k25` (same tag and input, a separate record) instead of D17-02 | 02583 | verified record is S19-02/`02583__v7k25`, not D17-02/`02583__v7k25` |
| The same repeated tag: `match_run` changed to S19-02 | 02583 | `match_run` S19-02 is not the log's run D17-02; the verified record is D17-02 |

The retained records hold five call tags with the same input in both D17-02 and S19-02: 02583, 02807, 02871, 02895 and 02903, all `__v7k25`. So a tag and an input digest together do not identify a call; the run must match too.

## Limits

- **Links, not timings.** These checks resolve links and compare identities. No producer, solver or checker was run, and no timing was redone.
- **Where receipts come from.** The receipts are the Dec 23 noon replay's records. Their own provenance is covered by that review.

Reproduce from the repository root: `python3 -m experiments.claude_f25_04_receipt_links`.
