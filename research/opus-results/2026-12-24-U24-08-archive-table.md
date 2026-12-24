# U24-08 — One reproducible table for the archive

**December 25 review.** For 02583, 02871 and 02895 the first qualifying CSV link points to a table check. The qualifying row containing the digest appears later in the JSON list. The [review](2026-12-25-midnight-review.md) lists the three supporting paths. The location column from U24-03 describes the earlier invocation index.

Task (todo.md U24-08): reconcile the archive and qualifying-call inventories with U24-01 to 05. Give one row per original with links to the qualifying and strongest records separately. Check all verdict totals and preserve 30 unsupported joins, the 41 X251 misses, two timeout-only files and AS9 limits. Include the 02830 and 02582 controls.

Script: `experiments/claude_u24_08_archive_table.py`. Outputs, both identical on rerun:

- **`experiments/results/u24-08-archive-table/archive_table.csv`** (sha256 `672d55a9…`): one line per original, with the first link of each kind;
- `experiments/results/u24-08-archive-table/archive_table.json` (sha256 `f3596690…`): every link and the summary.

**Inputs, all read only and pinned:**

- R24-08 and L22-04;
- the noon review's audit: the replay of all 312, the witness matches and the timeout-only files;
- the evening review's audit;
- T24-02 and T24-08;
- S24-03, S24-04 and S24-08, and P24-08;
- U24-01 to U24-05;
- R24-05's map from run to record file, imported unchanged.

No producer, solver or checker was run.

## Columns

| Column | Meaning |
|---|---|
| `id`, `source`, `verdict` | W6 or X253 id (otherwise the first 16 characters of the digest), full source digest, L22-04 verdict |
| `replay` | replayed in the noon review of Dec 24 (all 312) |
| `timed`, `timing` | has a qualifying position (215); serial (16) or pooled (199) |
| `qualifying_class`, `qualifying_records`, `first_qualifying_record` | the strongest input evidence among the qualifying calls (U24-05); the number of qualifying positions and the first one |
| `strongest_class`, `strongest_records`, `first_strongest_record` | the strongest evidence over all records, witness first (S24-08 with U24-01's moves); the records that carry it, with the **exact JSON path of the digest** where one exists, and the run and call |
| `input_digest_location_u24_03` | where the input digest sits in the files the original's own entries name: on the call itself, on an enclosing input row, in a file header, or absent |
| `x251_miss`, `timeout_only`, `unsupported_join_positions` | the retained limits, per original |
| `notes` | the 02830 and 02582 controls, and the K20-20 events |

Example links:

- `k20-20-exit-records/runs.jsonl line 21 $.exit.last_event.sha256 [K20-20 02830__v7k23, over 10 s]`
- `cnf-opus-dec14-review/w6-audit.json $.selected_replay[5].v7j.checked_artifact_sha256 [K22-04 (Dec 14 review) 02582__v7j, complete]`
- `k20-21-r1908-fresh/run.json $.rows[3].witness_sha256 [K20-21 992c071e4b8fe218_0, qualifying]`

## Totals (all asserted)

| Strongest class (all 312) | Total | SAT | UNSAT |
|---|---:|---:|---:|
| witness digest, every witness file identified | 24 | 9 | 15 |
| witness digest, not every witness file identified | 2 | 0 | 2 |
| input digest: producing row | **70** | 44 | 26 |
| input digest: file header | 1 | 0 | 1 |
| table + check | **10** | 1 | 9 |
| table only | 200 | 115 | 85 |
| short label | 5 | 0 | 5 |
| **Total** | **312** | **169** | **143** |

- Producing row and table + check equal the evening audit (70 / 10). Every other class equals S24-08.
- 215 originals are timed (123 SAT / 92 UNSAT): 16 serial and 199 pooled.
- Their qualifying classes are digest in own row 6, pre-call table and check 10, and worker digest in witness 199 (U24-05). Their qualifying records add up to exactly the 282 positions.
- Every one of the 312 rows has at least one strongest-record link.

## Retained limits

| Limit | Kept as |
|---|---|
| 30 unsupported joins | `unsupported_join_positions` on 5 originals: T19-23 25 and K20-20 5, which have no indexed witness from their own run |
| 41 X251 misses | 19 inside the 312, flagged per row: 12 qualifying timing, 5 other completed evidence, 2 files only after timeouts. The other 22 are unavailable and outside the 312, listed in the JSON summary. |
| Two timeout-only files | `timeout_only` on 02498 and 02902. These are the same two inputs as the X251 "files only after timeouts". |
| AS9 | 72 rows in `t19-15-23/run.json $.T19-15`: 60 certified on 10 generated inputs with no source digest. None is in the 312 and none gets replay credit (U24-02). |

## Controls

| Original | Qualifying | Strongest | Note in the table |
|---|---|---|---|
| **02830** (UNSAT) | pre-call table and check (S19-02 lines 21–23) | input digest: producing row, from K20-20 lines 21 and 22 (**over 10 s**) | U24-01: the digest is only in calls over budget; the qualifying calls rely on the table check |
| **02582** (UNSAT) | pre-call table and check (S19-02 lines 5 and 6) | witness digest, every file identified, from the Dec 14 review's v7, v7j and v7k (**not timed**) | U24-04: the review certificate `1798322b…` differs from the timed certificate `2d34805d…`, which was hashed later |

The four originals that K20-20 events moved (02583, 02871, 02895 and 02830) link to the exact `exit.last_event.sha256` path, marked as qualifying or over 10 s.

## How the U24 rows fit in

| Report | Contribution to the table |
|---|---|
| U24-01 | the 02830 move and the K20-20 links (70 / 10) |
| U24-02 | the 198 positions outside the 282 add no further class; the AS9 location |
| U24-03 | `input_digest_location_u24_03`; no file-boundary gains |
| U24-04 | the 02582 note |
| U24-05 | `qualifying_class` and the reasons the two summaries differ |
| U24-06, U24-07 | storage and checker cost; no column, because neither changes a class |

**Counts:** 312 originals (169 / 143), 215 timed (123 / 92), 282 qualifying positions, 70 / 10 and 6 / 10 / 199. All are as in U24-01 to U24-05.

Reproduce from the repository root: `python3 -m experiments.claude_u24_08_archive_table`.
