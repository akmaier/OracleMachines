# U24-03 — Evidence lost at file boundaries

Task (todo.md U24-03): for the 312 originals, compare the pinned inventory with the tracked producer logs referenced by those same entries. Distinguish an enclosing header or sibling row from a digest on the call itself. Check for additional nested source fields outside the eight timing logs. State the searched scope and report zero gains if appropriate.

Script: `experiments/claude_u24_03_file_boundaries.py`. Output: `experiments/results/u24-03-file-boundaries/boundaries.json` (sha256 `797da9c6…`, identical on rerun).

**Inputs, all read only and pinned:**

- R24-08's reconcile: the 312 originals and their 670 invocations, each naming its run;
- R24-05's map from run to record file, imported unchanged;
- S24-03's `candidates()`, imported unchanged, for D17-01, R19-02, K20-13 and R19-01;
- S24-03, S24-04 and U24-01 for the revised class of each original;
- S24-03's per-invocation output, used only for comparison.

Each record file was compared with its first commit's blob, and all 19 are unchanged. No producer, solver or checker was run.

**Verdict: zero gains.**

- **Gains: 0.** No file referenced by an original's own entries holds its digest at a level above its revised class.
  - Below "producing row" there are 216 originals: 10 "table + check", 200 "table only", 5 "short label" and 1 "file header".
  - For 215 of them, the digest appears in none of the referenced files.
  - The 216th holds it only in R19-01's file header, which is the class it already has.
- **The one boundary loss is the one already found.** K20-20's log is not named by any R24-08 invocation. Its four final-event digests are the only digests on the call itself that the inventory's file references miss, and U24-01 has already counted them.
- **Nested source fields outside the eight timing logs: 0.** The only fields nested inside a row in the 11 record files of the 13 other runs are dec16-review's `arms.<arm>.artifact_sha256`, and those are witness digests.
- **"Producing row" covers two different situations.** Of the 70 originals:

  | Where the digest sits | Originals | SAT / UNSAT |
  |---|---:|---|
  | On the call itself: the call's own row (D17-01, R19-02) | 4 (02807, 02903, 02870, 02401) | 3 / 1 |
  | On the call itself: K20-20 exit event, in a log no invocation names | 4 (02583, 02830, 02871, 02895) | 3 / 1 |
  | **Only on the enclosing input row**: one row per input holds several arm calls and the digest sits beside them, not in any call's entry (K20-13, dec16-noon) | **62** | 38 / 24 |

  02807 and 02903 also have K20-20 events.

## Invocation level (670)

| Run | Level | Invocations |
|---|---|---:|
| D17-01, R19-02 | the call itself | 8, 9 |
| dec16-noon proof runs (`proof-audit.jsonl`), d17p11 | the call itself | 12, 2 |
| dec16-noon paired, K20-13, dec16-review | enclosing input row | 80, 36, 8 |
| R19-01 | file header (`$.sha256`) | 9 |
| d1711, g22-11 (no record of their own; S24-03 `FOREIGN`) | another execution's record | 2, 4 |
| Y20-18 200, K20-22 200, S19-02 36, K20-21 12, K22-04 9 (no record file), D17-02 9, S19-07 8, T19-24-S19-07 8, AJ11 7, K20-13 5, T19-24-R19-08 3, Z20-23/W20-11 3 | absent from the file | 500 |

No call has a digest only on a sibling row. On the 140 invocations S24-03 classed, the levels here agree with S24-03 in every case.

## Against the revised class (312 originals)

| Revised class | Strongest level in the referenced files | K20-20 event | n |
|---|---|---|---:|
| witness digest (R24-08) | the call itself | — | 12 |
| witness digest | enclosing input row | — | 4 |
| witness digest | absent | 02582 | 1 |
| witness digest | absent | — | 9 |
| producing row | the call itself | 02807, 02903 | 2 |
| producing row | the call itself | — | 2 |
| producing row | enclosing input row | — | 62 |
| producing row | **absent** (only K20-20) | yes | 4 |
| file header | file header (R19-01; K20-22 `$.r1901` also) | — | 1 |
| table + check | absent | — | 10 |
| table only | absent | — | 200 |
| short label | absent | — | 5 |

Digests in files that an original's own entries do not name:

| Where | Originals | Effect |
|---|---|---|
| D17-01 timeout rows | 02870, 02401 | none: both already have a digest on the call itself |
| K20-20 events | 02807, 02903, 02582, and the four moved originals | the four moved originals are already counted (U24-01); nothing else rises |

## Fields holding a digest (the 11 record files outside the eight timing logs)

| File | Path | Position | What |
|---|---|---|---|
| `cnf-opus-dec16-noon/paired.jsonl` | `$[].sha256` | row top level | source (53) |
| `cnf-opus-dec16-noon/proof-audit.jsonl` | `$[].sha256`, `$[].proof_sha256` | row top level | source (12), proof (12) |
| `cnf-opus-dec16-review/review.json` | `$.cold_runs[].sha256` | row top level | source (4) |
| `cnf-opus-dec16-review/review.json` | `$.cold_runs[].arms.{v7j, v7k23}.artifact_sha256` | **nested** | witness (7) |
| `k20-13-base-gate/run.json` | `$.rows[].sha256` | row top level | source (24) |
| `r19-01-pebbling-low-load/run.json` | `$.sha256` | header | source (1) |

The other six record files hold no 64-hex value: Y20-18, S19-07, T19-24-S19-07, T19-24-R19-08, AJ11 and Z20-23. The d1711 and g22-11 runs map to `paired.jsonl`, and d17p11 maps to `proof-audit.jsonl`.

## Searched scope

- The 19 files of R24-05's `EIGHT` (the eight timing logs) and `PRODUCER` (the 11 record files of the 13 other runs), read in full at every depth.
- Not searched: any other file, scratch directories, deposits and later inventories. Those are covered by T24-03, T24-07 and S24-04.

**Counts:** 312 originals, 670 invocations, 70 / 10 (U24-01) and 215 timed are unchanged.

Reproduce from the repository root: `python3 -m experiments.claude_u24_03_file_boundaries`.
