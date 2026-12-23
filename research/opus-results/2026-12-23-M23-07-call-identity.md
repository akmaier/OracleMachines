# M23-07 · Call identity of the twelve X251 fitting inputs across logs and copies

Opus (Claude Opus 5.5), 2026-12-23. Base `84c63e0b7`.

**Universe:** L22-01's 41 fitting calls, plus every other row L22-01 found under the same `(id, pair, arm)` key. That is **276 distinct rows** in 16 files.

Each row is re-read from its file at the stored locator. Each producer is placed by its docstring: the producer either ran the worker (**execution log**) or re-recorded earlier logs (**ledger**). Each ledger row is matched to the execution it names, using the ledger's own fields: run, id, arm, pair, worker CPU and load. Nothing was run.

```sh
python3 -m experiments.claude_m23_07_call_identity     # < 1 s; a rerun is byte-identical
```

Output: [`identity.json`](../../experiments/results/m23-07-call-identity/identity.json), sha256 `86747793…`. It holds every row with its class, the ledger claims and matches, the per-input table and the keys with differing outcomes.

## Files

| Execution logs (one worker process per row) | Ledgers (re-records) |
|---|---|
| D17-01 repeats, D17-02 budget, S19-02 (T19-24 stage `d1702`), R19-02, S19-07, T19-23 (`t19-15-23`), T19-24's S19-07 rerun, K20-20 exit records, L20-05 v7k56 | D20-01 inventory, D20-02 R19-02 receipts, D20-03 witness identity, D20-07 upper audit, D20-10 T19-24 links, D21-08 timeouts, D21-12 stage receipts |

D20-10 records every one of T19-24's ten S19-07 reruns as a `fresh worker call (own process, own work directory)`. None reused an earlier worker.

## Identity of the 276 rows

| Identity | Rows | Fitting (certified, worker + checker ≤ 10) |
|---|---:|---:|
| **original receipt** (the 41 raw rows) | 41 | 41 |
| **repeated execution** (another execution-log row of the same key) | 101 | **30**: T19-23 25, K20-20 5 |
| **later copy** (the ledger's run, id, arm, pair, worker CPU and load match exactly one execution) | 112 | 1 (D20-02's re-record of 02401, the only copy that keeps the checker reading) |
| **copy of an execution outside these logs** (D20-07: AG1's `ag1_worker_cpu` with the checker imputed as 0.0) | 22 | – |
| unresolved provenance | **0** | – |

**Later copies, by ledger:**
- D20-01: 63;
- D21-12: 28;
- D20-10: 10, each row copying two executions (S19-07 and its T19-24 rerun);
- D20-03: 8;
- D21-08: 2 (themselves from D20-01);
- D20-02: 1.

No copy disagrees with its execution on any reading it keeps.

## Effect of de-duplication

| Count | Value |
|---|---:|
| records | 276 |
| distinct executions | **142** (41 original + 101 repeated) |
| fitting records | 72 |
| fitting executions | **71** (41 original + 30 repeated) |
| ledger rows that copy a fitting execution | 73 (all but one keep only the worker reading) |

- **Counting records instead of executions** adds the one D20-02 copy to the fits (72), and puts 73 further rows next to fitting executions.
- **Each execution keeps its own 10 s per arm per input.** De-duplication removes only copies. No two executions merge.
- **The 41 fitting calls** of L22-01 and K22-05 are the original receipts of the four raw runs: S19-02 27, D17-01 8, D17-02 5 and R19-02 1.
- **30 further fitting executions exist** for the same keys: T19-23's five-call series on the matching-model inputs, and K20-20's rerun of D17-02's driver. They are separate executions with their own readings. They do not add inputs, since all lie on the same twelve.

## Per input

| W6 | Records | Executions | Outcomes over executions | Fitting originals | Fitting executions |
|---|---:|---:|---|---:|---:|
| **02401** | 11 | 5 | certified 1, timeout 3, deadline 1 | 1 | 1 |
| 02582 | 17 | 6 | certified 5, timeout 1 | 2 | 2 |
| **02583** | 34 | 20 | certified 12, timeout 6, deadline 2 | 4 | 10 |
| 02774 | 21 | 9 | certified 3, timeout 3, deadline 3 | 3 | 3 |
| 02776 | 21 | 9 | certified 3, timeout 3, deadline 3 | 3 | 3 |
| 02807 | 22 | 14 | certified 14 | 6 | 12 |
| 02830 | 28 | 12 | certified 9, timeout 2, deadline 1 | 3 | 3 |
| 02871 | 24 | 15 | certified 11, timeout 3, deadline 1 | 3 | 9 |
| 02895 | 34 | 20 | certified 12, timeout 6, deadline 2 | 4 | 10 |
| 02903 | 22 | 14 | certified 14 | 6 | 12 |
| 02910 | 21 | 9 | certified 3, timeout 3, deadline 3 | 3 | 3 |
| 03446 | 21 | 9 | certified 3, timeout 3, deadline 3 | 3 | 3 |

**02401.** Its one fitting call is the R19-02 low-load receipt (`02401_p0_v7k23`: 4.845 + 0.057 s). The other four executions of that key did not certify:
- D17-01: timeout;
- D17-02: timeout;
- S19-02: timeout;
- K20-20: deadline.

D20-02's re-record repeats both readings, and D20-01 and D21-12 copy the timeouts.

**02583.** All four fitting originals are `v7k25` matching-model calls. The other fitting executions are T19-23's five `v7k25` calls (5 of 5 fit) and K20-20's `v7k25` rerun. The `v7k23` and `v7k23t` keys certify in only one execution each.

**Disagreement.** **21 keys** have different outcomes across their executions: certified in one run, and timeout or deadline in another. These are load-dependent repeats of one call, each with its own budget. They are not conflicting copies.

## Limits

- **Scope is L22-01's key set.** These are rows sharing `(id, pair, arm)` with a fitting call. Other arms of the same inputs that never fit are not in this universe.
- **Execution versus ledger follows each producer's stated protocol.** A producer that re-recorded while claiming to run, or the reverse, would be misplaced. No such case appears in the matches.
