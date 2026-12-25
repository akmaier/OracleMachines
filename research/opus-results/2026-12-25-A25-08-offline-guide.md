# A25-08 — Offline guide to the deposited evidence

Task (todo.md A25-08): deliver one offline guide for readers. Link the corrected table, the record definitions and the file-dependency results. Show how to trace one SAT example, one UNSAT example and one unsupported match with existing tools. Keep pooled costs, timeout-only checks, the 22 missing X251 inputs and AS9 separate. List exact evidence boundaries and blockers.

Everything below works from a clone of the repository with no network access. The three traces are reproduced by `python3 -m experiments.claude_a25_08_trace`, which writes `experiments/results/a25-08-guide/trace.json` (sha256 `8cac8e35…`, identical on rerun). The trace script runs the existing Dec 23 noon `verify()` and therefore the unchanged checkers `verifier/verify_model.py` and `verifier/verify_certificate_v11.py`, serially, in temporary directories. It runs no producer or solver.

## 1. What to open

| Need | File | Report |
|---|---|---|
| **One row per original (312)**, with the first qualifying link, the link that supports the qualifying class, and the strongest record | `experiments/results/a25-01-auditable-table/archive_table_links.csv` | [A25-01](2026-12-25-A25-01-auditable-table.md) |
| the original table (unchanged), with every link and the retained limits | `experiments/results/u24-08-archive-table/archive_table.json` / `.csv` | [U24-08](2026-12-24-U24-08-archive-table.md) |
| **how to read a link**, and the identity field and table behind each one | `experiments/results/a25-02-record-links/links.json` | [A25-02](2026-12-25-A25-02-record-links.md) |
| where the input digest sits for the 70 producing-row originals and the header case | `experiments/results/a25-03-source-location/locations.csv` | [A25-03](2026-12-25-A25-03-source-location.md) |
| how each call's exit was recorded (480 positions) | `experiments/results/a25-04-abnormal-exit/exits.json` | [A25-04](2026-12-25-A25-04-abnormal-exit.md) |
| every stored copy of the 487 matched digests across the 45 deposit files | `experiments/results/a25-05-storage-boundary/boundary.json` | [A25-05](2026-12-25-A25-05-storage-boundary.md) |
| which file completes each of the 220 file sets | `experiments/results/a25-06-single-file/single_file.json` | [A25-06](2026-12-25-A25-06-single-file.md) |
| what is lost if one deposit file is missing | `experiments/results/a25-07-missing-file/missing.json` | [A25-07](2026-12-25-A25-07-missing-file.md) |

## 2. Reading a link

- `file line N $<path>` means line N of a JSONL file, counted from 1, then a path in that record.
- `file $<path>` means a path in a JSON file. `.key` is an object key (arm names such as `.v7k25` are keys), and `[k]` is a list index counted from 0.
- `file $[k]` on a JSONL file means its k-th record, counted from 0.
- Anything after ` [` is a label, not part of the path. The call in the label must equal the identity read from the record.
- A location `container.tar.gz!member` names a tar member. In D21-01, D21-05 and the E21-01 containers, each member is named by its sha256.

## 3. Trace a SAT original: 02583

1. **Table.** `archive_table_links.csv`, row `02583`:
   - qualifying class: `digest in own row`;
   - `first_qualifying_record`: `d17-02-budget/runs.jsonl line 10 $`;
   - `first_link_supports_class`: `False`.
2. **Supporting link.** `k20-20-exit-records/runs.jsonl line 10 $.exit.last_event.sha256` resolves to `92c5ef9a…`, the full source digest. It is written in the worker's final event, kept by the K20-20 driver; this K20-20 call exited with return code 0 (A25-04).
3. **Files.** The matched call `D17-02 02583__v7k25` (`d17-02-budget/runs.jsonl line 10 $`) has an I22-05 reference with two roles. Both are members of `d21-01-deposit/objects.tar.gz`: cnf `92c5ef9a…` and model.json `8bfcc530…`.
4. **Check.** `verify()` hashes both bodies and checks that the model's `cnf_sha256` equals the source. It then runs `verify_model.py`, which **accepts**.
5. **Dependency.** Both of 02583's file sets are complete only in D21-01 (A25-06), so omitting D21-01 loses this original (A25-07).

**Control.** The same model checked against 02807's input is rejected by `verify()`, because the input's digest differs.

## 4. Trace an UNSAT original: `a2e7b37318bada8d` (K20-21)

1. **Table.** Row `a2e7b37318bada8d`:
   - qualifying class: `pre-call table and check`;
   - strongest class: `witness digest, not every witness file identified`.
2. **Supporting link.** `k20-21-r1908-fresh/run.json $.rows[1].name` = `a2e7b37318bada8d`. That is the R19-08 manifest name, which the driver hashed against the manifest before the call (A25-02).
3. **Witness digest at execution.** `$.rows[1].witness_sha256` = `e2cf3277…`, equal to the deposited certificate. The external proof `a2e7b37318bada8d_0.rup` (`ef9ffc61…`) had **no digest written at execution**, which is why this original's class says "not every witness file identified".
4. **Files.** cnf, cert.json and rup are all members of `e21-01-timer-deposit/k20-21.tar.gz`.
5. **Check.** `verify()` hashes all three roles, places the proof under the name the certificate gives, and runs `verify_certificate_v11.py`, which prints **ACCEPT**.
6. **Dependency.** All three timed sets require E21-01 `k20-21.tar.gz`. D21-01 contains a [separately verified answer](2026-12-25-early-review.md) for this input. Its certificate cannot identify the witness used by these timed calls.

## 5. Trace an unsupported match: 02583's T19-23 call

- **Position.** `t19-15-23/run.json $.T19-23[0]`, call `02583_0`, arm v7k25. The record says `certified` and `model:ok`.
- **Where the trace stops.** In T24-02 this qualifying position has **no roles and no I22-05 reference**, so no deposited file from this run can be named.
- **Input identity.** It rests only on the intended path `w6/src/02583.cnf`, which the driver did not hash at launch (A25-02).
- **What can still be traced.** The original itself is traceable through another call (§3). This position's own witness cannot be.
- It is one of the **30 unsupported joins**: T19-23 25 and K20-20 5. The K20-20 call on line 10 carries the input digest, but it has no indexed witness either.

## 6. Kept separate

| Item | What it is | Where |
|---|---|---|
| **Pooled costs** | 199 K20-22 positions timed in a three-thread pool. Their checker readings cannot be attributed to individual calls, so no per-call cost or speedup is derived from them. The 46 serial readings on shared file sets total 28.980 s. | [U24-07](2026-12-24-U24-07-check-cost.md), [U24-05](2026-12-24-U24-05-two-summaries.md) |
| **Timeout-only checks** | 02498 and 02902 (UNSAT): files exist only from calls that timed out, so they get no timing credit | [U24-08](2026-12-24-U24-08-archive-table.md) |
| **22 missing X251 inputs** | 8 SAT and 14 UNSAT X251 misses with no checked file. They are outside the 312 | [U24-08](2026-12-24-U24-08-archive-table.md), P24-08 |
| **AS9** | 72 calls in `t19-15-23/run.json $.T19-15` (60 certified, 12 timeouts) on 10 generated inputs with no source digest. None is in the 312, and none gets replay credit. | [U24-02](2026-12-24-U24-02-log-scope.md) |

## 7. Evidence boundaries

| Boundary | Exact limit |
|---|---|
| Originals | 312 checked (169 SAT / 143 UNSAT); 215 with a qualifying timing (123 / 92); 282 qualifying positions |
| Strongest evidence (all 312) | witness digest 26 (24 with every file identified, 2 not); input digest in the producing row 70 (62 on a two-arm enclosing row, 4 on the call, 4 only in K20-20 final events); file header 1; table + check 10; table only 200; short label 5. The 5 short labels have no table and are unresolved (A25-02, A25-03). |
| Witness identity | Only 6 qualifying calls, on 2 SAT inputs, identify every witness file in their own records (K20-21 models). K20-21 certificates leave the proof undigested. |
| Exit | Only K20-20 keeps return codes. 277 of the 282 qualifying positions have no recorded exit, so their fit rests on the final event's CPU, read before the process ended (A25-04). |
| Files | Within the 45 indexed deposits, ten contain the 487 matched digests. Of 220 timed sets, 216 are complete in one file and four require two files. A single omission can remove all timed sets for 17 originals. Including [separate answers](2026-12-25-early-review.md) reduces the count at risk to 14. |
| Replay | All 252 matched positions (220 sets) were re-checked on Dec 23 evening; this guide re-ran two of them. No re-check recorded CPU. |

## 8. Blockers and open items

- **The five short-label originals** (K20-13) can only be resolved by a table that maps their generated names to digests. No such table is tracked.
- **The 30 unsupported joins** need the witness files of T19-23 and of the five K20-20 calls. They were not deposited.
- **Exit codes for 277 qualifying positions** cannot be recovered from the records. Only a rerun with K20-20's exit recording could show them, and reruns are outside this table's rules.
- **The 22 X251 inputs** have no checked file in the repository.
- **Paused tasks.** N23-10, the M23-12 verify and the L20-15 v27 run remain paused. The alphaXiv upload remains on hold.

Reproduce the traces from the repository root: `python3 -m experiments.claude_a25_08_trace`.
