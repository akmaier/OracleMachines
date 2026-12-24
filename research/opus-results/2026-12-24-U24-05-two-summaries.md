# U24-05 — The exact difference between the two timing summaries

Task (todo.md U24-05): reconcile the 6, 10 and 199 input groups from qualifying calls with the 7, 4, 199 and five witness-identified inputs when all records are eligible. List every input whose class differs. Keep pooled readings separate from serial readings.

Script: `experiments/claude_u24_05_two_summaries.py`. Output: `experiments/results/u24-05-two-summaries/summaries.json` (sha256 `fac3e90b…`, identical on rerun).

**Inputs, all read only and pinned:**

- T24-08's 282 positions;
- R24-08;
- the noon review's witness `matches`, which carry `complete` and `timed` for each call;
- S24-03, S24-04 and U24-01;
- W6 for the ids;
- S24-08, used only for comparison.

No producer, solver or checker was run.

**The two summaries for the 215 timed originals:**

| Qualifying calls only (input evidence) | n (SAT / UNSAT) | All records (witness first) | n (SAT / UNSAT) |
|---|---:|---|---:|
| digest in own row | 6 (6 / 0) | witness digest, every file identified | 3 (2 / 1) |
| pre-call table and check | 10 (3 / 7) | witness digest, not every file identified | 2 (0 / 2) |
| worker digest in its witness, measured later | 199 (114 / 85) | input digest: producing row | 7 (6 / 1) |
| | | table + check | 4 (1 / 3) |
| | | table only | 199 (114 / 85) |

The all-records column equals S24-08's timed partition after U24-01's moves. Producing row goes from 3 to 7 and table + check from 8 to 4. The witness and table-only rows are unchanged.

**Verdict: 205 inputs differ, for exactly four reasons. 10 have the same class.**

| Reason | Inputs | Timing |
|---|---:|---|
| The witness is identified by the **same qualifying calls**: K20-21 wrote the witness digest at execution | 4 | serial |
| The witness is identified only by **calls that do not qualify** (the Dec 14 review) | 1 (02582) | serial |
| The input digest appears only in **calls over 10 s** (K20-20 final events) | 1 (02830) | serial |
| **Same calls, different scheme**: the qualifying count credits the worker's digest inside the witness, which was measured later; the all-records count reads only the driver row (W6 id, not hashed) | 199 | pooled |

## Serial readings (83 positions, 16 originals)

| Qualifying | All records | SAT | UNSAT |
|---|---|---:|---:|
| digest in own row | producing row | 6 | 0 |
| pre-call table and check | producing row | 0 | 1 |
| pre-call table and check | table + check | 1 | 3 |
| pre-call table and check | witness digest, every file | 2 | 1 |
| pre-call table and check | witness digest, not every file | 0 | 2 |

**The six serial inputs whose class differs:**

| Input | Verdict | Qualifying | All records | Supplied by |
|---|---|---|---|---|
| `abd18d3ca409479a` | SAT | pre-call check (R19-08 manifest) | witness, every file | K20-21 `_0`, `_1`, `_2`: qualifying, complete |
| `4779d39ea2f2b052` | SAT | pre-call check | witness, every file | K20-21 `_0`, `_1`, `_2`: qualifying, complete |
| `992c071e4b8fe218` | UNSAT | pre-call check | witness, not every file | K20-21 `_0`, `_1`, `_2`: qualifying; certificate digested, proof not |
| `a2e7b37318bada8d` | UNSAT | pre-call check | witness, not every file | K20-21 `_0`, `_1`, `_2`: qualifying; certificate digested, proof not |
| 02582 | UNSAT | pre-call check (AG1, S19-02 lines 5 and 6) | witness, every file | Dec 14 review `02582__v7`, `__v7j`, `__v7k`: **not qualifying**; their certificate differs from the timed one (U24-04) |
| 02830 | UNSAT | pre-call check (AG1, S19-02 lines 21–23) | producing row | K20-20 lines 21 and 22: **not qualifying** (11.275 and 11.708 s) (U24-01) |

The four K20-21 inputs differ only because the summaries count different things. The input count records their pre-call manifest check, while the all-records count puts witness identity first. The witness evidence belongs to the same qualifying calls, and two of these inputs (`abd18d3c…`, `4779d39e…`) carry the six fully identified qualifying calls. For 02582 and 02830 the stronger evidence comes from other calls.

**The ten with the same class:**

- digest in own row = producing row: 02401, 02583, 02807, 02871, 02895 and 02903, all SAT;
- pre-call check = table + check: 02774, 02776 and 02910 (UNSAT) and 03446 (SAT).

## Pooled readings (199 positions, 199 originals)

| Qualifying | All records | SAT | UNSAT |
|---|---|---:|---:|
| worker digest in its witness, measured later | table only | 114 | 85 |

- All 199 are K20-22 calls in the three-thread pool. The same calls feed both summaries.
- The difference is only what is counted. The driver chose each file by W6 id and did not hash it. The worker hashed the bytes it solved and wrote that digest into the witness, which was first measured on Dec 21 (T24-04).
- No pooled input appears in the serial table, and no serial input has the pooled class. The 199 ids are listed in `summaries.json`.

**Counts:** 215 timed originals (123 / 92). Both summaries add up to 215, and every input is accounted for once in each.

Reproduce from the repository root: `python3 -m experiments.claude_u24_05_two_summaries`.
