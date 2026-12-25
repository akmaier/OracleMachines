# A25-03 — Where each input digest sits

Task (todo.md A25-03): for the 70 input-row cases, give the call or enclosing-row location explicitly. Include the four K20-20 upgrades that look absent in the earlier invocation-only view. Keep the one header case distinct. Check which of the 62 enclosing rows actually have multiple arms.

Script: `experiments/claude_a25_03_source_location.py`. Outputs, both identical on rerun:

- `experiments/results/a25-03-source-location/locations.csv` (sha256 `ea28e63e…`): one line per original (71);
- `experiments/results/a25-03-source-location/locations.json` (sha256 `a2ac1dce…`): every digest field, every indexed call and every enclosing row with its arms.

**Inputs, all read only and pinned:**

- S24-03's located invocations: call path, producing row and digest field;
- U24-01: the K20-20 rows and the four originals they moved;
- U24-03: the earlier view, built from the invocations only;
- U24-08's table, for ids and classes;
- the producer records, read field by field.

No producer, solver or checker was run.

## Result

| Location of the full source digest | Originals | SAT | UNSAT |
|---|---:|---:|---:|
| on the call itself | 4 | 3 | 1 |
| on the call itself, only in a K20-20 final event | 4 | 3 | 1 |
| on an enclosing input row (every one holds two arms) | 62 | 38 | 24 |
| **producing row, total** | **70** | 44 | 26 |
| file header (kept separate) | 1 | 0 | 1 |

Every listed field was read from the tracked file and equals the source.

### On the call itself (4)

| Original | Digest fields |
|---|---|
| 02401 (SAT) | `r19-02-low-load/runs.jsonl line 1 $.sha256` |
| 02870 (UNSAT) | `r19-02-low-load/runs.jsonl` lines 9–16 `$.sha256` |
| 02807 (SAT) | `d17-01-ag1-repeats/runs.jsonl` lines 10, 11, 14, 15 `$.sha256`; also `k20-20-exit-records/runs.jsonl line 20 $.exit.last_event.sha256` (within 10 s) |
| 02903 (SAT) | `d17-01-ag1-repeats/runs.jsonl` lines 26, 27, 30, 31 `$.sha256`; also K20-20 line 32 (within 10 s) |

### Only in a K20-20 final event (4)

The earlier view shows each of these as absent, because no inventory entry references the K20-20 log (U24-03). Each digest sits on the call record itself, in `$.exit.last_event.sha256`:

| Original | Field | Budget |
|---|---|---|
| 02583 (SAT) | `k20-20-exit-records/runs.jsonl line 10 $.exit.last_event.sha256` | within 10 s |
| 02871 (SAT) | line 28 | within 10 s |
| 02895 (SAT) | line 31 | within 10 s |
| 02830 (UNSAT) | lines 21 and 22 | **over 10 s** (11.275 and 11.708 s) |

### On an enclosing input row (62)

The digest is a field of an input row (`$.sha256`), and the calls are arm entries nested inside that row. **All 62 rows hold two arms**, so in every case the digest is shared by two call entries and cannot be attributed to one call alone.

| Record | Arms in the row | Arms indexed for the original | The other arm | Rows |
|---|---|---|---|---:|
| `cnf-opus-dec16-noon/paired.jsonl` (`line N $`) | v7k22, v7k23 | both | — | 38 (SAT) |
| `k20-13-base-gate/run.json` (`$.rows[k]`) | v7k23, v7k59 | both | — | 12 (UNSAT) |
| `k20-13-base-gate/run.json` (`$.rows[k]`) | v7k23, v7k59 | v7k59 only | v7k23 timed out, not indexed | 12 (UNSAT) |

- Each of the 62 originals has exactly one enclosing row, so there are 62 distinct rows.
- For 50 rows, both arms are indexed calls of the same original. For the other 12, the second arm is a timeout that the index does not list.
- In no case is the row shared by two different originals. Each row holds one input digest.

### The file header (1)

Original `d9748eb30378b8eb` (UNSAT) has its digest only at `r19-01-pebbling-low-load/run.json $.sha256`, at the top of the file. The nine calls are rows under `$.rows`, and none of them carries a digest. The file holds one input, so the header identifies it for all nine calls. It stays a separate class, "elsewhere in the producing record: file header", and is not counted among the 70.

## Agreement with earlier results

- U24-03's split (62 enclosing, 4 call, 4 K20-20 event) is reproduced. For the 66 indexed originals, U24-03's location equals this one.
- The four K20-20 originals have no digest field in any record that an inventory entry references.
- The midnight review's statement "62 on an enclosing input record and eight on an individual call" holds. The eight are the four direct calls and the four K20-20 events.

**Counts:** 70 producing-row originals (44 SAT / 26 UNSAT) and one header case, unchanged.

Reproduce from the repository root: `python3 -m experiments.claude_a25_03_source_location`.
