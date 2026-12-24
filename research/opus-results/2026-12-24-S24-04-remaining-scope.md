# S24-04 — The scope of the 219 remaining records

Task (todo.md S24-04): use the same named logs. Distinguish an original identified through a manifest or W6, a short label only, and a later reference. Report conflicts and missing evidence explicitly. Verify that a later inventory cannot be mistaken for an execution log.

Script: `experiments/claude_s24_04_remaining_scope.py`. Output: `experiments/results/s24-04-remaining-scope/scope.json` (sha256 `8fd5567e…`, identical on rerun).

Inputs, all read only:

- R24-08's `reconcile.json` and I22-05's index, pinned;
- R24-05's map from run to record, imported unchanged;
- the nine producing records and their producers at each record's first commit, with code snippets asserted;
- three tables, each first committed before the runs that use it:
  - W6 (`e2102674d`, Dec 16);
  - AG1's ledger (`7efa77aa1`, Dec 16);
  - V20-20's Langford manifest (`b0f88c5b4`, Dec 20 03:26);
- the H22-02 crosswalk, the D20-01 inventory and the I22-05 index, as the later references.

No producer, solver or checker was run.

**Method.** Each of the 459 invocations of the 219 originals was located in its own log by call identity:

| Run | Call identity |
|---|---|
| Y20-18, K20-22 | W6 id |
| D17-02, S19-02, S19-07, T19-24-S19-07 | (id, arm) |
| AJ11 | (id, arm) inside the source row |
| K20-13 | the control name |
| W20-11 | the call index |

Every invocation has exactly one row. **None of the 459 rows holds a 64-hex digest.**

**Verdict:**

| Best identification per original | Originals | SAT | UNSAT | Invocations |
|---|---:|---:|---:|---:|
| **Table + check:** the row's id or name resolves in a table committed before the run, and the producer asserted the file's sha256 against that table before the call | 14 | 4 | 10 | 54 |
| **Table only:** the row's W6 id resolves in the W6 table, but the producer opened `SCRATCH/w6/src/<id>.cnf` by name without hashing it | 200 | 115 | 85 | 400 |
| **Short label:** a name built at run time; no table, no digest kept | 5 | 0 | 5 | 5 |
| **Later reference only** | 0 | | | 0 |
| **Total** | **219** | 119 | 100 | 459 |

- **Conflicts: 0.** Every table digest equals I22-05's source. Every row name agrees with W6's, and every recorded truth agrees with the label.
- **Missing evidence: 11 timed-out calls,** listed below.
- **All 459 references reach the digest through the H22-02 crosswalk.** That crosswalk and the D20-01 inventory are later records, not execution logs. A test of field shape alone would accept all 76 D20-01 rows as call records.

## What each producer did before the call

| Run | Record (first commit) | Producer | Before the call | Table |
|---|---|---|---|---|
| D17-02 | `d17-02-budget/runs.jsonl` (Dec 19 12:06) | `claude_d17_02_budget.py` | `assert hashlib.sha256(src.read_bytes()).hexdigest() == r['sha256']`, with `r` from the AG1 ledger | AG1 ledger |
| S19-02 | `s19-02-quiet/runs.jsonl` (Dec 20 03:38) | `claude_t19_24_quiet_reruns.py` → `D.main(scratch, work / 'd1702')` | the same D17-02 assert | AG1 ledger |
| S19-07 | `s19-07-wphp-sat/run.json` (Dec 19 12:11) | `claude_s19_07_wphp_sat.py` | `assert hashlib.sha256(p.read_bytes()).hexdigest() == led[i]['sha256']` | AG1 ledger |
| T19-24-S19-07 | `t19-24-quiet/s19-07/run.json` (Dec 20 03:38) | T19-24 → `S7.main(scratch, work / 's1907')` | the same S19-07 assert | AG1 ledger |
| AJ11 | `aj11-quiet-remainder/run.json` (Dec 21 19:23) | `claude_aj11_quiet_remainder.py` | `assert hashlib.sha256(src.read_bytes()).hexdigest() == r['sha256'], r['id']` | AG1 ledger |
| W20-11 (in Z20-23) | `z20-23-quiet-batch/run.json` `$.w2011` (Dec 21 17:34) | `claude_z20_23_quiet_batch.py` | `assert hashlib.sha256(src.read_bytes()).hexdigest() == m['sha256']`, with `m` the n = 34 entry; the log keeps `source = m['name']` (16 hex) | V20-20 manifest |
| Y20-18 | `y20-18-c7-union/run.json` (Dec 20 06:47) | `claude_y20_18_c7_union.py` | none: `AE6.call(…, Path(scratch) / 'w6' / 'src' / f'{i}.cnf', work, i)`; the module has no `hashlib.sha256(` | W6 (id only) |
| K20-22 | `k20-22-replay-cpu/run.json` `$.y2018` (Dec 20 15:11) | `claude_k20_22_replay_cpu.py` | none in the y2018 stage: `call(…, S / 'w6' / 'src' / f'{i}.cnf', certs, i)`; the module's only input hash is in the r1901 stage | W6 (id only) |
| K20-13 controls | `k20-13-base-gate/run.json` `$.controls` (Dec 21 18:11) | `claude_k20_13_base_gate.py` | the CNF is generated in the run from `AK6.sources()`, named `f"{src['kind']}_{src['graph']}_{src['colours']}_{ci}"` | none |

All nine producers launch a worker (`AE6.call`, a `.main(scratch, …)` stage, or X257's worker).

The K20-13 gate prints `sha256=h` in its final event, but the log keeps `info=ev[0]`, the first event. The digest was computed in the run and then discarded.

## Missing evidence

| Run | Call | Result | I22-05 status |
|---|---|---|---|
| AJ11 | 02498 v7k23, v7k23t, v7k25 | timeout | timeout leftover (no credit) |
| AJ11 | 02894 v7k23t, v7k25 | timeout | timeout leftover (no credit) |
| AJ11 | 02902 v7k23 | timeout | timeout leftover (no credit) |
| D17-02 | 02830 v7k23t | timeout | timeout artifact |
| S19-02 | 02298 v7k23, v7k23t; 02798 v7k25 | timeout | timeout artifact |
| Y20-18 | 02780 | timeout | timeout, no file |

These calls are located and identified like the others. What is missing is a completed call. 02498 and 02902 have nothing else and stay the two timeout-only originals. 02894, 02830, 02298, 02798 and 02780 each have a completed invocation elsewhere among the 459.

No row is missing. No original depends only on a later reference.

## A later inventory is not an execution log

| Record | First commit | Launches a worker | After every run it covers | What it holds |
|---|---|---|---|---|
| H22-02 crosswalk | `b079998ed`, Dec 22 04:17 | no | yes (all nine) | per original, the supporting calls with run, call, status, verifier, verdict and role digests |
| D20-01 inventory | `97c43c1b5`, Dec 20 13:56 | no | yes (D17-02, S19-02) | per attempt: run, id, arm, recorded result, route, worker CPU, load, and the sha256 of files found on the host |
| I22-05 index | `655097d9c`, Dec 22 08:45 | no (only `git ls-files`) | yes (all nine) | the references, copied from H22-02 and others |

The D20-01 rows look like call records. All 76 have `id`, `arm`, `worker_cpu`, `load` and a result, so a field-shape test accepts every one. But each row's `worker_cpu`, `load`, `route` and `recorded_result` equal the D17-02 or S19-02 log row they were copied from, in 76 of 76.

The inventory adds only the file digests. Those were measured on the host after the run, by a module that runs no worker. So the test used here requires three things of an execution log:

- its producer launches the worker;
- it was first committed with that producer;
- it is not later than the run.

Every inventory fails that test, and the nine logs pass it.

## Reading

- **214 of the 219 originals** have their input fixed before the run by a committed table: the W6 table, the AG1 ledger or the V20-20 manifest.
  - For 14 of them the producer also checked the file's bytes against the table at call time.
  - For the other 200 (Y20-18 and K20-22), only the id was used. The file under that name was not hashed, so the table establishes the intended input, not the bytes read.
- **5 UNSAT originals** (the K20-13 controls) are tied to a digest only by the later G22-04 bundle, through the crosswalk.
- None of the 219 has a digest in its own row. Their link to a witness is the later inventories (S24-02 shows how that can attach different bytes).

No count changes.

Reproduce from the repository root: `python3 -m experiments.claude_s24_04_remaining_scope`.
