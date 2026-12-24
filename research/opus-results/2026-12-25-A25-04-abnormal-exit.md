# A25-04 — Measured records after an abnormal exit

Task (todo.md A25-04): locate existing reports that conflate a final event with a normal exit. Check all tracked exit records named by the eight logs, distinguishing signals, unknown return codes and a verified answer. Record any affected table or conclusion. Use K20-20 lines 5 and 22 as controls.

Script: `experiments/claude_a25_04_abnormal_exit.py`. Output: `experiments/results/a25-04-abnormal-exit/exits.json` (sha256 `21054d8b…`, identical on rerun). The output has one entry for each of the 480 positions.

**Inputs, all read only and pinned:**

- N23-09's 282 qualifying positions and U24-02's 198 others, which together make the 480;
- U24-01's K20-20 rows;
- each log at its commit, with the code that wrote it asserted using `git show`.

No producer, solver or checker was run.

## How each log recorded the exit

| Log (commit) | Call | Return code kept | "certified" when | "timeout" when |
|---|---|---|---|---|
| D17-01 (`13f524a01`), R19-02 (`19d14586c`), T19-15/23 (`ad0395385`), K20-21 (`da8e5cc9f`), K20-22 (`e990a4ff9`) | `AE6.call` | **no** | a final event was printed, **whatever the exit** | no final event and return code −24, −9, 152 or 137. The code itself is not kept, and the CPU is set to a 10.0 placeholder |
| D17-02 (`e98aae10d`), S19-02 (`ce3bc2e98`) | D17-02's `worker()` | **no** | a final event was printed, whatever the exit | no final event. **The return code is never read** |
| K20-20 (`04466ac3d`) | K20-20's `worker()` | **yes** (`exit.returncode`, `exit.signal`) | a final event was printed, whatever the exit; class `final` | no final event: `deadline` for a kill code, `error` otherwise |

`AE6.call` has a single commit (`6b6bdf068`) and is identical at every log commit. Every driver decides "certified" from the final event alone. Only K20-20 keeps the code that shows what happened afterwards.

## The 480 positions

| Final event | Exit as recorded | Answer verified by a separate replay | Positions |
|---|---|---|---:|
| yes | return code 0 (K20-20) | yes | 7 |
| yes | **SIGXCPU after the final event** (K20-20) | yes | 2 |
| yes | not recorded (the other seven logs) | yes | 350 |
| no | SIGXCPU (K20-20 deadline) | no | 29 |
| no | a kill code implied, which one not kept (`AE6.call`) | no | 56 |
| no | not examined (D17-02 `worker()`) | no | 36 |
| | | **Total** | **480** |

| Log | Final, code 0 | Final, signal | Final, not recorded | No final, signal | No final, kill implied | No final, not examined |
|---|---:|---:|---:|---:|---:|---:|
| D17-01 | | | 8 | | 24 | |
| D17-02 | | | 7 | | | 31 |
| S19-02 | | | 33 | | | 5 |
| R19-02 | | | 5 | | 11 | |
| K20-20 | 7 | 2 | | 29 | | |
| K20-21 | | | 12 | | | |
| K20-22 | | | 200 | | 9 | |
| T19-15/23 | | | 85 | | 12 | |

- Every final event carries `certified`, and a separate checker accepted its witness (`model:ok` or `cert:ok`).
- No position without a final event has a verified answer in its row.

## Controls: K20-20 lines 5 and 22

| Line | Call | Final event CPU | Exit | Replay | Worker + checker |
|---|---|---:|---|---|---:|
| 5 | 02582 v7k23 | 9.757 | **SIGXCPU (−24)** | `cert:ok` | 12.933 |
| 22 | 02830 v7k23t | 9.929 | **SIGXCPU (−24)** | `cert:ok` | 11.708 |

- Both have a verified answer and both ended by a signal. Neither is a qualifying position.
- Across K20-20's nine final events, the seven with return code 0 have final-event CPU from 3.450 to 9.463 s, and the two killed ones 9.757 and 9.929 s.
- K20-20 therefore records **31 SIGXCPU kills**, not 29: 29 before a final event and 2 after one.

## Affected statements and tables

| Where | Statement | Status |
|---|---|---|
| `2026-12-20-K20-20-exit-records.md`, title line | "9 final events and **29 observed deadline signals** (all SIGXCPU…)" | The calls with a final event include 2 that ended by SIGXCPU; 31 signals in all. |
| same file, "Answer" | "every call is classified: 9 final, 29 SIGXCPU deadlines, 0 errors" | The class `final` takes precedence over the return code, so 2 of the 9 are also signals. |
| same file, results table | "0 on seven calls, −24 on two" | Already corrected at the midnight review. |
| the seven logs without a return code (350 final events, 277 qualifying) | "certified" with the final event's CPU | The exit is unknown. A SIGXCPU after the final event is not excluded by these records. |
| D17-02 and S19-02 "timeouts" (36) | "timeout" | A missing final event, with the exit never read. U24-02 already lists these as "cause not recorded". K20-20 reran D17-02's pairs in a different execution, so its 29 deadlines and 0 errors do not classify the original calls. |
| `AE6.call` "timeouts" (56) | "timeout", CPU 10.0 | A kill is implied by the code test, but the code is not kept and 10.0 is a placeholder. |

The other reports found with "rc 0" or "return code 0" refer to a **checker's** exit (for example `verify_model rc 0`, `v11 ACCEPT (rc 0)`). They do not describe a worker and are not affected. The midnight review already states the K20-20 split correctly: "seven exited normally after a final event and two received SIGXCPU after emitting it".

## What this means for the 282 qualifying positions

| Exit | Positions |
|---|---:|
| return code 0 (K20-20 lines 10, 20, 28, 31, 32) | 5 |
| not recorded | 277 |

- The calls run on a 10 s CPU clock. SIGXCPU is the signal for exceeding the soft CPU limit; `AE6` and `AF12` set it with `RLIMIT_CPU (10, 11)`. A SIGXCPU therefore means the worker alone reached the limit, so a position killed after its final event could not fit worker + checker ≤ 10 s.
- For the 277, the fit rests on the CPU read **in the final event**, before the process ended. The records cannot show whether any of them was killed later.
- **Bounded by the K20-20 readings, not proven:**
  - None of the 277 has final-event CPU at or above 9.757 s, the lowest reading K20-20 saw killed. The maximum is 9.617 s.
  - Three K20-21 positions lie above 9.463 s, the highest reading K20-20 saw exit normally: `$.rows[0]` 9.613, `$.rows[7]` 9.617 and `$.rows[10]` 9.535.
  - 13 of the 277 are at 9 s or above.
  - Among non-qualifying final events with an unrecorded exit, two are above 9.757 s: D17-02 line 21 (02830, 9.942) and S19-02 line 3 (02298, 9.852). Both are already over budget.
- **Answers are not affected.** All 359 final events were accepted by a separate replay, including the two killed ones.

**Counts:** 480 positions, 282 qualifying, 312 / 215 originals and every class partition are unchanged. The change is one recorded limit: 277 qualifying positions have no recorded exit.

Reproduce from the repository root: `python3 -m experiments.claude_a25_04_abnormal_exit`.
