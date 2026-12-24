# A25-01 — A directly auditable companion to the archive table

Task (todo.md A25-01): provide a companion CSV for U24-08. Keep the first qualifying link and add a separate link that supports the qualifying class. Also separate the strongest record overall. Validate 02583, 02871, 02895 and the slower 02830 control. Keep the original table immutable.

Script: `experiments/claude_a25_01_auditable_table.py`. Outputs, both identical on rerun:

- **`experiments/results/a25-01-auditable-table/archive_table_links.csv`** (sha256 `ffab545c…`): one line per original;
- `experiments/results/a25-01-auditable-table/links.json` (sha256 `2f992294…`): every link, and the summary.

**Inputs, all read only and pinned:**

- U24-08's `archive_table.json` and `archive_table.csv`, both asserted unchanged (`f3596690…`, `672d55a9…`);
- T24-08's 282 positions, which give each position's own input class;
- the midnight review's audit (`38351096…`), for its three first links that differ;
- W6's id table;
- every producer record that a link names, resolved field by field from the tracked file.

No producer, solver or checker was run.

## Added columns

| Column | Meaning |
|---|---|
| `first_qualifying_record` | unchanged from U24-08: the first qualifying position in sorted order |
| `first_link_supports_class` | whether that position's own input class equals the original's qualifying class |
| `supporting_records`, `first_supporting_record` | the qualifying positions that carry the class, and the first of them **with the exact field** |
| `supporting_field` | what that field is and why it identifies the input |
| `strongest_records`, `first_strongest_record` | unchanged from U24-08: the strongest record overall |
| `first_strongest_is_qualifying` | whether that strongest record is itself one of the 282 qualifying positions |
| `first_qualifying_strongest_record` | the first strongest record that is also qualifying, or empty |

The supporting field depends on the batch, and every supporting link was resolved from the tracked file:

| Qualifying class | Batch | Field | Check on resolution | Links |
|---|---|---|---|---:|
| digest in own row | D17-01, R19-02 | `$.sha256` | equals the full source digest | 9 |
| digest in own row | K20-20 | `$.exit.last_event.sha256` | equals the full source digest | 5 |
| pre-call table and check | D17-02, S19-02 | `$.id` | AG1 / W6 id whose digest is the source; the driver asserted the file's sha256 against the ledger before the call | 17 |
| pre-call table and check | K20-21 | `$.rows[k].name` | equals the first 16 hex characters of the source; the driver asserted the file's sha256 against R19-08's manifest | 12 |
| worker digest in its witness | K20-22 | `$.y2018.rows[k].id` | W6 id whose digest is the source; the digest inside the witness was hashed later | 199 |

That gives 242 supporting links. The other 40 qualifying positions are 25 T19-23 positions (intended path only) and 15 positions whose class is weaker than their original's. All 185 strongest links that end in a digest field resolve to a 64-character hex digest, and the 145 input-digest links among them equal the source. These numbers match the midnight audit (145 input, 40 witness).

## Validation

**The three first links that differ are exactly the midnight audit's three**:

| Input | First qualifying link | Supporting link |
|---|---|---|
| 02583 | `d17-02-budget/runs.jsonl line 10 $` | `k20-20-exit-records/runs.jsonl line 10 $.exit.last_event.sha256` |
| 02871 | `d17-02-budget/runs.jsonl line 28 $` | `k20-20-exit-records/runs.jsonl line 28 $.exit.last_event.sha256` |
| 02895 | `d17-02-budget/runs.jsonl line 31 $` | `k20-20-exit-records/runs.jsonl line 31 $.exit.last_event.sha256` |

For the other 212 timed originals the first qualifying link already supports the class. In these three cases the supporting record is also the strongest record, and it is qualifying.

**Controls:**

- **02830 (the slower control):**
  - Qualifying class: pre-call table and check.
  - Supporting links: S19-02 lines 21, 22 and 23 (`$.id`).
  - Strongest record: K20-20 lines 21 and 22 (`$.exit.last_event.sha256`), both marked over 10 s. Neither is a qualifying position, so `first_qualifying_strongest_record` is empty.
- **02582:**
  - Qualifying class: pre-call table and check (S19-02 lines 5 and 6).
  - Strongest record: the untimed Dec 14 review. It is not qualifying.

**How the first strongest record relates to the qualifying positions (all 312):**

| Strongest class | First strongest is qualifying | Not qualifying |
|---|---:|---:|
| witness digest, every file identified | 2 | 22 |
| witness digest, not every file identified | 2 | 0 |
| input digest: producing row | 6 | 64 |
| input digest: file header | 0 | 1 |
| table + check | 4 | 6 |
| table only | 199 | 1 |
| short label | 0 | 5 |

For no original does a qualifying strongest record sit later in the list behind a first one that is not qualifying. The counts of originals with any qualifying strongest record equal the first column.

## Rejection controls (on copies)

| Control | Link | Result |
|---|---|---|
| first qualifying link used as support for 02583 | `d17-02-budget/runs.jsonl line 10 $.exit.last_event.sha256` | rejected (no such field) |
| wrong line | `k20-20-exit-records/runs.jsonl line 11 $.exit.last_event.sha256` | rejected (a deadline row, with no final event) |
| altered digest in a copied K20-20 log | line 10, digest reversed | rejected; the tracked file still passes |
| table id of another original | 02830's `s19-02-quiet/runs.jsonl line 21 $.id`, read as 02582 | rejected |

## Conventions

- `file line N $…` means line N (counted from 1) of a JSONL file, then a path inside that record.
- `file $[k]…` on a JSONL file means the k-th record, counted from 0 and skipping blank lines; this is the convention U24-08 uses for the Dec 16 noon proof audit.
- `file $.a[k].b` means a path in a JSON file.
- Arm names such as `.v7j` are object keys.

A25-02 will document and test these conventions for all links.

**Counts:** 312 originals, 215 timed, 282 qualifying positions; the class partitions are the same as in U24-08. U24-08's two files are unchanged.

Reproduce from the repository root: `python3 -m experiments.claude_a25_01_auditable_table`.
