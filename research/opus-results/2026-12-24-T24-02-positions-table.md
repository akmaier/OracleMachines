# T24-02 — The 282 timing positions in a lossless table

Task (todo.md T24-02): use the eight pinned logs. Include the full position, batch, source digest, producer tag, comparison label and indexed witness roles. Require a reversible mapping to the original positions. Include a reordered copy and a duplicate-key control. Preserve the 30 positions with no match.

Script: `experiments/claude_t24_02_positions_table.py`. Output: `experiments/results/t24-02-positions-table/positions.json` (sha256 `110867f3…`, identical on rerun). It holds a summary and a table with one row per position.

Inputs, all read only:

- the eight producing logs, each pinned by sha256 and asserted equal to its single committing revision;
- P24-08's 282 calls and I22-05's index, both pinned;
- the evening review's 252 checks, pinned, used for a cross-check;
- W6's id table and R19-08's manifest for source digests.

No producer, solver or checker was run.

## The table

Each row has these fields:

| Field | Meaning |
|---|---|
| `log`, `position` | the producing log and the full position (`… $.T19-23[0]`, `… line 10 $`, `… $.y2018.rows[175]`) |
| `batch` | the run the log belongs to |
| `source` | full input digest (W6 or R19-08, rebuilt from the raw row) |
| `verdict` | SAT or UNSAT |
| `producer_tag` | the name the producer gave the call: `<id>_<run>` (T19-23), `<name>_<run>` (K20-21), `<id>` (K20-22), otherwise `<id>__<arm>` or `<id>_p<pair>_<arm>` |
| `label` | the comparison label P24-08 carries (`call`) |
| `row_run` | the row's own `run` field, where the log has one |
| `roles`, `index_ref` | role → sha256 of the I22-05 reference with the same source, batch and producer tag, and its index position (`$.rows[i].refs[j]`) |
| `other_batch_refs_same_label` | for a position with no match: how many I22-05 references in other batches share its label |

The eight logs:

| Log | Batch | Commit | Positions | SAT / UNSAT | Matched |
|---|---|---|---:|---|---:|
| `k20-22-replay-cpu/run.json` | K20-22 | `e990a4ff9` | 199 | 114 / 85 | 199 |
| `s19-02-quiet/runs.jsonl` | S19-02 | `ce3bc2e98` | 27 | 13 / 14 | 27 |
| `t19-15-23/run.json` | T19-23 | `ad0395385` | 25 | 25 / 0 | **0** |
| `k20-21-r1908-fresh/run.json` | K20-21 | `da8e5cc9f` | 12 | 6 / 6 | 12 |
| `d17-01-ag1-repeats/runs.jsonl` | D17-01 | `13f524a01` | 8 | 8 / 0 | 8 |
| `d17-02-budget/runs.jsonl` | D17-02 | `e98aae10d` | 5 | 5 / 0 | 5 |
| `k20-20-exit-records/runs.jsonl` | K20-20 | `04466ac3d` | 5 | 5 / 0 | **0** |
| `r19-02-low-load/runs.jsonl` | R19-02 | `19d14586c` | 1 | 1 / 0 | 1 |
| **Total** | | | **282** | **177 / 105** | **252** |

- 215 originals.
- The producer tag differs from the comparison label only in T19-23 (25 rows).
- Role sets of the 252 matches:
  - `cnf + model.json`: 147;
  - `cnf + cert.json`: 49;
  - `cnf + cert.json + rup`: 56.
- **Cross-check:** for every matched row, the roles equal the hashes of the evening review's check for the same (batch, producer tag). Both sets hold 252 entries.

## Reversible mapping

| Key | Distinct over 282 |
|---|---:|
| position | 282 |
| (batch, producer tag) | **282** |
| (source, batch, comparison label) | 262 |

- `build` maps (batch, producer tag) to a position and refuses any table in which two positions share a key.
- `rebuild` re-reads every row at its position in the pinned log. It recomputes the producer tag and source from the raw row before building, so the table reproduces itself from the logs.
- The comparison label is not a key.

## Controls (disposable copies)

| Control | Result |
|---|---|
| Reordered copy (reversed, then sorted by tag) | same mapping |
| T19-23 row `$.T19-23[1]` given the `run` field of `$.T19-23[0]` | refused: duplicate key `('T19-23', '02583_0')` for `$.T19-23[0]` and `$.T19-23[1]` |
| Comparison label used as the key | refused: duplicate key `('T19-23', '02871__v7k25')` for `$.T19-23[10]` and `$.T19-23[11]` |
| One row removed | 281 positions; only `$.T19-23[0]` is lost |

## The 30 positions with no match

These keep `roles: null` and stay in the table.

| Batch | Positions | Why no match | Same-label references in other batches |
|---|---:|---|---:|
| T19-23 | 25 | no I22-05 reference has the producer tag `<id>_<run>` | 4 each |
| K20-20 | 5 | no I22-05 reference has batch K20-20, although its tag equals its label | 4 each |

Each of the 30 positions has exactly four same-label references, all from other batches (D17-02, S19-02, S19-07 and `T19-24-S19-07`). The table records the count and attaches none of them. T24-03 takes up those 30 joins.

Two example rows with the same comparison label:

| Position | Batch | Producer tag | Label | Roles |
|---|---|---|---|---|
| `t19-15-23/run.json $.T19-23[0]` | T19-23 | `02583_0` | `02583__v7k25` | none (4 other-batch refs) |
| `s19-02-quiet/runs.jsonl line 10 $` | S19-02 | `02583__v7k25` | `02583__v7k25` | `cnf 92c5ef9a…`, `model.json 8bfcc530…` at `$.rows[150].refs[3]` |

No count changes: 282 positions (177 SAT, 105 UNSAT), 215 originals, 252 matched and 30 unmatched.

Reproduce from the repository root: `python3 -m experiments.claude_t24_02_positions_table`.
