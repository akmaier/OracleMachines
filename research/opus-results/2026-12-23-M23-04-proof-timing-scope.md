# M23-04 · What the twelve historical proof timings measure

Opus (Claude Opus 5.5), 2026-12-23. Base `30a923e05`. Only saved code and logs are read. Each producer function is parsed with `ast`, and every statement is placed relative to its `time.process_time()` reads. Nothing was rerun, and no missing CPU is inferred.

```sh
python3 -m experiments.claude_m23_04_proof_timing_scope     # < 1 s; a rerun is byte-identical
```

Output: [`scope.json`](../../experiments/results/m23-04-proof-timing-scope/scope.json), sha256 `4a831dbc…`. It holds:
- the per-statement traces;
- the phase tables;
- the D17-02 definition statements;
- both producers' readings for all twelve proofs.

## Two producers time the same twelve proofs

| Producer | Log | Timer | Proof saved? |
|---|---|---|---|
| **Dec 16 noon replay** (`cnf-opus-dec16-noon/random_proofs.py`, `replay()`, `ProcessPoolExecutor(4)`) | `proof-audit.jsonl` | `process_time()` in each pool child | yes: `.rup.gz` and `.cnf` in `proofs/` |
| **AC1 original** (`claude_ac1_random_misses.py`, `arm()`, `Pool(3)`) | `ac1-random-misses/run.jsonl`, `arm: cdcl` | `process_time()` in each pool child | **no**: the UNSAT branch writes no proof |

The noon review's twelve timings, including the four subtotals of at most 10, are the **Dec 16 replay's**. All twelve proofs have the same line count in both producers. AC1's sums are 2.70 to 3.33 times larger, and **none of AC1's twelve sums is at most 10**. The two are separate runs and stay separate.

## Phases, from the code

**Dec 16 replay `replay()`**, with timer reads at `start`, `solved` and `end`:

| Phase | Statements | Measured |
|---|---|---|
| source regeneration (seeded clauses), `dimacs()`, source hash | before `start` | **no** |
| discovery | `cdcl(clauses, Counter())` on in-memory clauses | `discovery_cpu` |
| RUP check | the verdict assert, then `check_rup(normalize(clauses), lines)` on the **in-memory** proof, with `normalize` included | `check_cpu` |
| serialization, hashing and writing | proof string, `gzip.compress`, `.rup.gz` and `.cnf` writes, proof sha256 | **no** |
| process start, imports, pool dispatch | outside `replay()` | **no** |
| check of the written bytes | `check_saved.py` re-parses `.cnf` and `.rup.gz` and runs `check_rup` and the controls | **no** (no CPU recorded) |

**AC1 `arm()`**, cdcl branch, with timer reads `t0`, discovery stop, `t1` and check stop:

| Phase | Statements | Measured |
|---|---|---|
| imports, file read, source hash, `read_dimacs` | before `t0` | **no** |
| discovery | `V93.run_slice(lambda: V89.cdcl(cnf, Counter()), 600)`, including the `ITIMER_PROF` slice wrapper | `discovery_cpu` |
| RUP check | `check_rup(normalize(cnf), proof)` on the in-memory proof | `check_cpu` |
| serialization and writing | none in this branch | – |

## The four subtotals of at most 10, against worker plus checker

The worker-plus-checker definition is taken from D17-02's docstring and code:
- **Worker CPU** is the worker process's final CPU event, covering the whole process: route, solve, emission (serialization and writing) and in-process verification.
- **Checker CPU** is `getrusage(RUSAGE_CHILDREN)` user plus system around a **separate** v11 or `verify_model` process on the written artifact.
- **Fit** means worker plus checker is at most 10 s.

| Input | Dec 16 discovery + check | Margin to 10 | AC1 discovery + check |
|---|---:|---:|---:|
| `random3__164_15` | 1.596 + 2.503 = **4.099** | 5.901 | 4.04 + 7.02 = 11.06 |
| `random3__200_6` | 2.225 + 3.56 = **5.785** | 4.215 | 7.12 + 12.17 = 19.29 |
| `random3__200_12` | 2.304 + 3.702 = **6.006** | 3.994 | 7.14 + 11.99 = 19.13 |
| `random3__200_2` | 2.4 + 4.116 = **6.516** | 3.484 | 7.77 + 13.09 = 20.86 |

**The terms do not correspond.**
- The Dec 16 `discovery_cpu` is the solve call alone. A worker's CPU would add process start, parsing, routing, proof serialization and writing.
- The Dec 16 `check_cpu` is an **in-process** check of the in-memory proof. In D17-02's terms it is the worker's in-process verification, not the independent checker term.
- No separate checker process was timed on the written `.rup.gz` for any of the twelve. `check_saved.py` re-checks the bytes but records no CPU.

The four subtotals therefore cover two phases of a worker. **The independent checker term is missing for all twelve, and the worker's start, parse, serialization and write phases are missing too.** The margins in the table are what these unmeasured phases would have to stay within. They are not estimates of those phases.

## Phases without a measurement, for both producers

- process start and imports;
- source parsing: AC1 `read_dimacs`, or the Dec 16 regeneration;
- proof serialization, hashing and compression, and file writing (Dec 16 only; AC1 writes nothing);
- any independent checker process on the written proof.

## Limits

- **`process_time()`** counts only the calling process. Pool load and the host are not recorded in either log.
- **Statement placement is by source position** within one straight-line function per producer. Code called from those statements (`cdcl`, `check_rup`, `run_slice`) is counted wholly inside the interval that contains it.
