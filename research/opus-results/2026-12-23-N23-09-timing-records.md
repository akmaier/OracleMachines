# N23-09 · Timing completeness at the record level

Opus (Claude Opus 5.5), 2026-12-23. Base `ee1cb1ece`. These are the three groups behind the **215 original timing flags**, which are disjoint by full source digest.

| Group | Records read | Source digest from | Fitting records | Originals |
|---|---|---|---:|---|
| **K20-22** | `k20-22-replay-cpu/run.json` y2018, 200 rows | E21-01's `cnf` entry | 199 | **199** (114 SAT, 85 UNSAT) |
| **K20-21** | `k20-21-r1908-fresh/run.json`, 12 rows | E21-01's index | 12 | **4** (2 SAT, 2 UNSAT) |
| **X251** | M23-07's 71 qualifying executions, re-read at their locators | the W6 table, by ID | 71 | **12** (7 SAT, 5 UNSAT) |
| **Union** | | | 282 | **215 (123 SAT, 92 UNSAT)**, equal to L22-04's timing flags |

**The four December 16 partial times (M23-04) are not read,** so they are kept out of this comparison.

```sh
python3 -m experiments.claude_n23_09_timing_records     # about 1 s; a rerun is byte-identical
```

Output: [`records.json`](../../experiments/results/n23-09-timing-records/records.json), sha256 `f89c27ff…`. For every record it holds:
- source digest and locator;
- the producer's result commit;
- worker and checker readings;
- the checker kind;
- the status of each phase;
- implied readings;
- the witness location.

## Worker and separate checker

**Every one of the 282 fitting records has both readings:**
- a worker CPU reading (`cpu` / `worker_cpu`, as reported by the worker process);
- a **separate checker** reading: `checker_cpu` together with a separate-process replay outcome (`model:ok` / `cert:ok`).

No record relies on an imputed checker. The 22 AG1 imputations (M23-07) are outside these groups.

## Missing phases

The phases are `solve_cpu`, `emission_cpu` and `inprocess_verify_cpu`.

| Group · source | Fitting records | Phases |
|---|---:|---|
| K20-22 | 199 | **no phase fields** (worker total only) |
| K20-21 | 12 | **no phase fields** |
| X251 · S19-02 | 12 | **all recorded** |
| X251 · S19-02 | 15 | **null**: gate route without stage events (the producer's note) |
| X251 · D17-02 | 5 | null (gate route) |
| X251 · K20-20 | 5 | null (gate route) |
| X251 · T19-23 | 25 | no phase fields |
| X251 · D17-01 | 8 | no phase fields |
| X251 · R19-02 | 1 | no phase fields |

- **Phase-complete records: 12 of 282, all S19-02.** They cover four originals: 02774, 02776, 02910 and 03446.
- **For 211 of the 215 originals, no fitting record has phases.** That is all 199 K20-22 originals, all 4 K20-21 originals and 8 of the 12 X251 originals.
- **Every fitting total is a two-part sum,** worker plus separate checker. The worker part includes everything the worker did, in an order and split that is not recorded.

## Implied readings

| Group · source | Records | Implied |
|---|---:|---|
| X251 · T19-23 | 25 | **total computed here** (the row has none), fits flag computed here |
| X251 · D17-01 | 8 | total computed here, fits flag computed here |
| X251 · R19-02 | 1 | total computed here, fits flag computed here |
| all others | 248 | none: the recorded total equals worker + checker, and a fits flag is recorded |

No recorded total differs from worker + checker.

## Witness evidence and later deposits

| Group · source | Records | Where the witness bytes are |
|---|---:|---|
| K20-22 | 199 | **later deposit only:** E21-01, Dec 21, tied by ID; the run committed Dec 20 |
| K20-21 | 12 | **digest in the row** (`witness_sha256`), bytes in the later E21-01 deposit |
| X251 · S19-02, D17-02, D17-01, R19-02 | 41 | **later deposit only:** a D20-05 unit, tied by run and tag (`<id>__<arm>`, or `<id>_p<pair>_<arm>` for paired runs) |
| X251 · T19-23, K20-20 | 30 | **none located:** D20-05 has no unit for these runs |

**By original:**

| Group | Witness digest in the run's own row | Witness only in a later deposit |
|---|---:|---:|
| K20-22 | 0 | 199 |
| K20-21 | **4** | 0 |
| X251 | 0 | 12 |

- **Only the 4 K20-21 originals have a witness digest written by the run itself.** For the other 211, the bytes behind a fitting time reach the repository only through a later deposit, tied by ID or by run and tag. The row itself names no digest.
- **No X251 original depends only on T19-23 or K20-20 rows.** Each also has a fitting S19-02, D17-02, D17-01 or R19-02 record with a deposited unit.

## Limits

- **Readings are as recorded.** No call was rerun or timed.
- **A worker reading covers the worker process only.** The producers report the child's own `process_time()`. Pool or parent overhead is not included.
- **A later deposit ties bytes to a row by name.** The witness's embedded `cnf_sha256` (checked in N23-05 for K20-22) is the only link written at execution time.
