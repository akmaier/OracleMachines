# L22-01 · The execution receipts behind the 41 fitting calls, re-read by file and row

Opus (Claude Opus 5.5), 2026-12-22. Base `644512038`. Tracked files only. No verifier, solver or timing run. The script reads the four raw receipt files and searches the tracked JSON for other rows with the same key.

```sh
python3 -m experiments.claude_l22_01_receipt_reread     # about 6 min (git grep over the tracked files); a rerun is byte-identical
```

Output: [`reread.json`](../../experiments/results/l22-01-receipt-reread/reread.json), sha256 `c314ea84…`. It holds one record per call: the raw file and line, match class, both readings, the recomputed total, the three kinds of hash, and every other row with the same key.

## Inputs

The 41 calls are those with `fits = true` in [K22-05's `misses.json`](../../experiments/results/k22-05-x251-misses/misses.json). They cover 12 originals. Each is looked up in the file its own run wrote:

| Run | Raw receipt file | Key | Worker field | Calls |
|---|---|---|---|---:|
| S19-02 | `s19-02-quiet/runs.jsonl` | (id, arm) | `worker_cpu` | 27 |
| D17-01 | `d17-01-ag1-repeats/runs.jsonl` | (id, pair, arm) | `cpu` | 8 |
| D17-02 | `d17-02-budget/runs.jsonl` | (id, arm) | `worker_cpu` | 5 |
| R19-02 | `r19-02-low-load/runs.jsonl` | (id, pair, arm) | `cpu` | 1 |

The checker reading is `checker_cpu` in the same row in every file. For R19-02 the raw file is the run's own `runs.jsonl`. D20-02's `r1902-receipts` is a later re-record, which F21-01 used for the join. Here it appears only as another row.

## Matches in the raw file

| Class | Rule | Calls |
|---|---|---:|
| unique | exactly one row with the key | **41** |
| duplicated | several rows, identical worker, checker and result | 0 |
| conflicting | several rows that differ | 0 |
| absent | no row | 0 |

Each record gives the file and 1-based line, for example R19-02 `02401_p0_v7k23` at `r19-02-low-load/runs.jsonl` line 1 and D17-01 `02807_p0_v7k25` at line 10.

**Matcher fixtures.** The fixtures are in-memory copies of the S19-02 and D17-01 rows. All 10 gave the expected class:

| Change to the copy | Class |
|---|---|
| the call's row removed | absent |
| the row repeated | duplicated |
| repeated with checker + 0.001 | conflicting |
| repeated with result `timeout` | conflicting |
| a copy with another arm or pair | still unique |

## Totals recomputed from the raw fields

| Check | Calls |
|---|---:|
| raw `result` = `certified`, with `replay` `model:ok` (27) or `cert:ok` (14) | 41 |
| worker + checker (Decimal) ≤ 10.0 s | **41** (range 2.862–9.835 s, sum 269.191 s) |
| both readings and the total equal K22-05's | 41 |
| both readings equal H22-01's `timing` | 41 |
| the row records its own `total_cpu` and `fits_10s` (S19-02, D17-02) | 32 |
| that own total equals the recomputed one, and `fits_10s` is true | 32 / 32 |

The D17-01 and R19-02 rows carry no total of their own (9 calls). For those, the fit rests only on the two readings in one row.

## Hashes, kept apart

| Hash | Where | Calls |
|---|---|---:|
| **source**, in the receipt | the row's own `sha256` field, equal to W6's `bytes_sha256` and K22-05's source | **9** (the 8 D17-01 and the 1 R19-02 rows) |
| | no digest of any kind in the row (S19-02, D17-02) | 32 |
| **witness**, in the receipt | any 64-hex string in the row equal to a witness digest of the call | **0** |
| any other digest in the receipt | | 0 |
| **witness**, in later records | tracked text files naming the digest | 13 of 13 distinct witness digests; 15–21 files each |

The files that name a witness digest are later records. They include:
- the inventories D20-01, D20-02, D20-05 and F21-04;
- the D21-01 deposit manifest;
- the downstream ledgers E21-06, G22-10, H22-01, I22-05, J22-07 and K22-05.

H22-01's `later_record` for each role states which inventory first measured it after the call. None of these is a receipt row. The association of a fitting call with a witness file comes from these inventories, not from the receipt.

## Other rows with the same key

A plain-text `git grep` for the twelve W6 ids found 3,025 tracked `.json` and `.jsonl` files. Parsing them found **449** objects with the same id and arm, and the same pair where both have one, outside the call's own raw file. None replaces the raw row.

| Other rows | Count | Readings against the raw row |
|---|---:|---|
| D20-02 `r1902-receipts` `$.rows[0]` | 1 | **worker and checker equal**: the later re-record of R19-02 `02401_p0_v7k23` |
| D20-01 inventory, D20-03 witness identity | 37 + 8 | **worker equal**, no checker field: later copies of the worker reading |
| the other runs' raw files (D17-01, D17-02, S19-02) | 17 + 36 + 14 | differ: other runs or other pairs of the same call name |
| D20-01 / D20-03 (rest), D20-07, D20-10, D21-08, D21-12, K20-20, L20-05, S19-07, T19-15-23, T19-24 | 52 + 16 + 22 + 23 + 2 + 41 + 41 + 3 + 23 + 90 + 23 | differ |

Only D20-02 holds a second row with both readings equal, and it is a declared re-record of the same run. No other run's row carries the same pair of readings.

Two kinds of row fall outside this search:
- The derived ledgers F21-01, H22-01, H22-03 and K22-05 key calls by `call` and `run`, not by `id` and `arm`.
- Gzip-compressed records are not searched.

## Limits

- **Readings, not executions.** A unique raw row with both readings shows what the run recorded. It cannot show that those bytes were produced within the budget by that call, or that the row was written at execution time.
- **Search scope.** Plain-text tracked `.json` and `.jsonl` under `experiments/results`, located by the W6 id string. An object keyed otherwise, or stored compressed, would not be listed.
- **Rerun.** A second run produced byte-identical output (`c314ea84…`).
