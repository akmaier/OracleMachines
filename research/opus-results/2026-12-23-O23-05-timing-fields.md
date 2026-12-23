# O23-05 · Where each timing field comes from

Opus (Claude Opus 5.5), 2026-12-23. Base `07ebb3043`.

**Inputs, all read only:**
- N23-09's 283 timing records, resolved to their own rows in the eight logs;
- each producer's code at the log's result commit (`git show`), with code snippets asserted;
- N23-09's `record()` classifier, imported unchanged, for the controls.

No producer, checker or solver was run.

```sh
python3 -m experiments.claude_o23_05_timing_fields     # about 2 s; a rerun is byte-identical
```

Output: [`fields.json`](../../experiments/results/o23-05-timing-fields/fields.json), sha256 `3e425f7a…`. It holds, for each log: the code evidence, the field classes with counts, the recomputation checks and the two controls.

## The two measured readings and their boundaries

| Reading | Measured by | Boundary | Code (asserted at each result commit) |
|---|---|---|---|
| **worker** (`cpu` / `worker_cpu`) | the worker process's own clock, reported in its final event | the worker's `process_time()` from its start to the final event, including in-process verification, under a 10 s `RLIMIT_CPU`. When the worker is killed, the parent writes **10.0** (not a measurement) | AE6.call `cpu=fin['cpu']` and `to = pr.returncode in (-24, -9, 152, 137)`; D17-02 / K20-20 `worker_cpu=fin['cpu'] if fin else 10.0`; worker clock (v7k25) `say = … cpu=round(time.process_time(), 3)` with `setrlimit(RLIMIT_CPU, (10, 11))` |
| **checker** (`checker_cpu`) | the **parent**, as the difference of two `RUSAGE_CHILDREN` readings around the checker subprocess | everything reaped by the parent in that window: the checker's interpreter start, imports, file reading and verification. **Inside a thread pool, sibling workers or checkers reaped in the window are charged as well** (D21-04) | X207 `replay` → `subprocess.run([sys.executable, verifier, …])` or `verify_model` in a child; K20-22 `replay` with `r0` / `r1 = resource.getrusage(resource.RUSAGE_CHILDREN)` around `subprocess.run(cmd, …)` |

## The eight logs

| Log (result commit) | Rows | Worker | Checker call | Concurrency | Total | Fits flag | Phases |
|---|---:|---|---|---|---|---|---|
| K20-22 `k20-22-replay-cpu` (`e990a4ff9`) | 200 | `cpu` (AE6.call) | K22 `replay` | **ThreadPoolExecutor(3)** | `total`, producer | producer | absent |
| K20-21 `k20-21-r1908-fresh` (`da8e5cc9f`) | 12 | `cpu` (K22.call → AE6.call) | K22 `replay` | serial | `total`, producer | producer | absent |
| S19-02 `s19-02-quiet` (`ce3bc2e98`; T19-24 runs D17-02's module) | 27 | `worker_cpu` | D17-02 `replay` → X207 | serial | `total_cpu`, producer | producer | **12 computed, 15 null** |
| D17-02 `d17-02-budget` (`e98aae10d`) | 5 | `worker_cpu` | D17-02 `replay` → X207 | serial | `total_cpu`, producer | producer | 5 null |
| K20-20 `k20-20-exit-records` (`04466ac3d`) | 5 | `worker_cpu` | K22 `replay` | serial | `total_cpu`, producer | producer | 5 null |
| T19-23 `t19-15-23` (`ad0395385`) | 25 | `cpu` (AE6.call) | X207 `replay`, timed in T19-15-23's `call` | serial | **absent** | **absent** | absent |
| D17-01 `d17-01-ag1-repeats` (`13f524a01`) | 8 | `cpu` (AE6.call) | `timed_replay` → X207 | serial | **absent** | **absent** | absent |
| R19-02 `r19-02-low-load` (`19d14586c`; D17-01's `main` with a load gate) | 1 | `cpu` (AE6.call) | `timed_replay` → X207 | serial | **absent** | **absent** | absent |

## Measured, computed and absent, over the 283 rows

| Field | Measured | Computed by the producer | Absent (computed downstream) | Null |
|---|---:|---:|---:|---:|
| worker CPU | **283** (final-event clock) | – | – | – |
| checker CPU | **283** (parent `RUSAGE_CHILDREN`) | – | – | – |
| total | – | **249** (`round(worker + checker, 3)`) | **34** (T19-23 25, D17-01 8, R19-02 1) | – |
| fits flag | – | **249** (`total <= 10 and replay ok`) | **34** | – |
| solve / emission / in-process verify | – | **12** (differences of the worker's stage CPU stamps; S19-02) | 246 | 25 (gate route, no stage events) |
| witness digest | **12** (K20-21: sha256 of the witness file, taken by the producer right after the call) | – | 271 | – |

**Recomputation:**
- all 249 recorded totals equal `round(worker + checker, 3)`;
- all 249 recorded fits flags equal `total <= 10 and replay ok`;
- replay labels: 178 `model:ok`, 105 `cert:ok`.

**Exposure:** the 200 K20-22 rows were timed inside a ThreadPoolExecutor(3), so their checker readings can include sibling children (D21-04). The other 83 rows were timed serially.

## Does the replay label alone predict a separate checker?

**Controls.** One qualifying row per log was copied twice: once with `checker_cpu` removed, once with `replay` removed.

| Copy (8 each) | Label-only rule | N23-09 `record()` | Producer code |
|---|---|---|---|
| original row | separate checker | separate process, fit | separate checker process; reading present |
| **checker_cpu removed** | **separate checker** | **absent, not fit** | separate checker process ran; **its reading is absent**, so there is no total |
| **replay label removed** | **no checker** | **checker reading, process not recorded; fit = True** | a separate checker process ran with its reading present; **its outcome is absent** |

### What the controls show

- **In all eight producers, the label is written only by a replay in a child process.** So within these logs a label does imply that a separate checker ran. It does not carry the checker's time. Without the reading there is no total and no fit. N23-09 correctly does not infer a reading from the label.
- **The label alone also cannot stand in for the code.**
  - The rule "label ⇒ separate checker" is true here only because the producer code says so.
  - The same string is copied into later records, for example E21-06 / E21-11 labels (N23-02).
  - There, the label records a check that happened elsewhere.
- **Gap found in N23-09's fit rule.** With the replay label removed, N23-09 still sets **fit = True**, because its fit rule uses `result == 'certified'` and worker + checker ≤ 10, and does not check the replay outcome. The producers' own `fits_10s` requires `replay.endswith('ok')`.
  - All 283 original rows carry an `ok` label, so no original count changes.
  - On a copy without an outcome, N23-09 would credit an unverified fit.

## Impact on original counts

None:
- the readings and totals reproduce for all 283 rows;
- the 34 downstream totals remain computed, not recorded;
- the 200 K20-22 checker readings remain exposed to thread-pool contamination, as D21-04 found.

## Limits

- **Only the v7k25 worker's clock was traced to `process_time()`.** The other arm modules' event clocks (v7k23, v7k23t) report through their own `say` / event code, which was not traced line by line; AE6.call takes `fin['cpu']` the same way.
- **A `RUSAGE_CHILDREN` reading covers the checker's whole process**, including interpreter start. It cannot be split into phases from the row.
- **The result commit is the commit that added each log.** That the run used exactly that code is assumed, as in N23-07.
