# K22-09 · The scope of the joined history scan

Opus (Claude Opus 5.5), 2026-12-22. Base `b6b2afbcc`. Tracked parts only. Each database was expanded to a temporary file, one at a time, opened read-only and deleted afterwards. No solver ran.

```sh
python3 -m experiments.claude_k22_09_history_scope     # about 20 min; a rerun is byte-identical
```

Output: [`scope.json`](../../experiments/results/k22-09-history-scope/scope.json), sha256 `c7f27ded…`. It holds every part check, the sizes and digests, the SQLite headers, schemas and column samples of each database, and the inert database cases.

## Parts, compression and expanded size

J22-09 scanned 14 history databases joined from split gzip parts. Each split file has a manifest beside it, `history.parts.json` (format `cnf-history-parts-v1`). It lists the parts with byte counts and sha256, the compressed bytes and digest, and the database bytes and digest.

| Check (all 14 files) | Result |
|---|---|
| Tracked parts = listed parts, same order, named `.part-0000…` without gaps | **48 parts, all ok** |
| Each part's size and sha256 = manifest | 48 / 48 |
| Joined bytes: size and sha256 = manifest `compressed_*` | 14 / 14; sizes equal J22-09's `joined_bytes` |
| Decompressed through EOF: size and sha256 = manifest `database_*` | 14 / 14 |
| gzip members | 1 in every file; 0 trailing bytes; the ISIZE trailer (size mod 2³²) matches in 14 / 14 |
| SQLite header | magic in 14 / 14; page size 4096; page count × page size = expanded size in 14 / 14; UTF-8; 0 freelist pages |

The two totals are kept separate:

| Total | Bytes |
|---|---:|
| Compressed (joined parts) | **1,992,924,334** |
| Expanded (databases) | **27,503,861,760** |

Both equal the afternoon review's counts. The 14 files hold **12 distinct databases**: `cnf-guard-support` and `cnf-history-layers/full-0` and `full-1` have identical compressed and expanded bytes. Per file, the expanded size runs from 1.52 to 2.10 GB, with 127,201 to 160,338 rows in `cnf_residual_v1`.

## How the databases store identifiers (read-only schema evidence)

All 14 databases share one schema. Six content tables are each declared `(id TEXT PRIMARY KEY, payload TEXT NOT NULL)`: `cnf_residual_v1`, `cnf_affine_negative_v1`, `cnf_binary_core_discovery_v1` and `cnf_binary_equivalence_v1` / `v2` / `v3`. A singleton accounting table `cnf_residual_accounting_v1` has INTEGER columns and is maintained by triggers.

The first 1,000 rows of every table in every database (up to 14,000 values per column) were sampled. The table's own primary key column is used, never a digest column.

| Column | Stored | Whole value = 64 hex | 32-byte BLOB | 64-hex runs inside values | JSON keys naming sha / digest / hash |
|---|---|---:|---:|---:|---:|
| `*.id` (6 tables) | TEXT, 18–9,371 characters (structural keys) | 0 | 0 | 0 | – |
| `*.payload` (6 tables) | TEXT, mostly JSON | 0 | 0 | 0 | 0 |
| accounting columns | INTEGER | – | – | – | – |

The schema has no digest column, and the sampled rows contain no 64-hex digest in any case and no 32-byte BLOB. Their identifiers are structural text keys, not content digests.

A byte scan for SHA-256 digests is therefore looking for something these databases do not appear to store. The sample covers only the first 1,000 rows per table. The remaining rows were scanned only by J22-09's byte search.

## What a contiguous text search sees: an inert database

A temporary database with page size 512 was searched with J22-09's own `hits_in`, which finds runs of 64 hex characters in any case. Each result is compared with what SQL returns.

| Stored as | SQL finds it | Text search finds it | Raw 32 bytes in the file |
|---|---|---|---|
| lower-case hex TEXT | yes | yes | no |
| upper-case hex TEXT | yes | yes | no |
| 32-byte BLOB | yes | **no** | yes |
| base64 TEXT | yes | **no** | no |
| hex TEXT split across an overflow page (value tail of 445 bytes) | yes | **no**: the 4-byte next-page pointer breaks the run | no |
| deleted row (`secure_delete` off) | **no** | **yes**: still in the file | no |

A contiguous text search therefore cannot exclude a digest in three cases: stored as a BLOB, stored in another encoding, or split across an overflow page. It can also report a digest that SQL no longer returns. In this probe the split occurs when the 64-character run straddles a page boundary. The boundaries sit at fixed distances from the end of the value, because SQLite fills overflow pages completely.

## Scope of J22-09's joined scan

- **Byte totals.** J22-09's joined byte counts are the manifest's compressed sizes. Its scan read each stream through gzip EOF, one member per file.
- **Absence of a hit.** J22-09 found no mention of the 154 digests. That excludes contiguous hex text, but not BLOB or other encodings, digests split by overflow pages, or rows that SQL would return differently. In the sample, no column stores a digest in any form.

## Limits

- **A sample.** The column evidence covers 1,000 rows per table, not all 2.1 million rows.
- **Search limits, not this content.** The inert database demonstrates the limits of the search method. It does not show that any history database actually contains a split or BLOB-encoded digest.
- **Free pages.** The free-page count is 0 in all 14 databases, but deleted cell content can also remain inside used pages.
