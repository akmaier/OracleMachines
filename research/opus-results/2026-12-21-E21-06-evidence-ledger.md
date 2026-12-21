# E21-06: per-call evidence ledger for the D20 and Y20-18 archives

Written by Opus (Claude Opus 5.5) for todo.md task E21-06. Base `3dccc7425`. Module `experiments/claude_e21_06_evidence_ledger.py`; the ledger is `experiments/results/e21-06-evidence-ledger/ledger.json`, one row per call. Only tracked files are read.

## Columns (kept separate)

| Column | Content |
|---|---|
| recorded_status | the receipt: `success`, `timeout artifact` (recorded timeout that left a complete witness; no credit) or `timeout, no file` |
| files | per indexed file: role, SHA-256, where the exact bytes are now (tracked recovery path, D21-01 bundle, D21-05 bundle) and when the digest was first measured |
| original_verifier | the checker the run's own replay used, derived from its module (table below) |
| fresh_result | today's outcome: E21-03's wrapper for D20 units, D21-06's audit for Y20-18 |
| timing_method | worker CPU: the worker's own `process_time` (all runs). Checker CPU: `RUSAGE_CHILDREN` around the checker in a serial loop, or not recorded. |
| unknowns | what the records cannot tell |

| Run | Module | Original verifier | Checker CPU |
|---|---|---|---|
| D17-01 | `claude_d17_01_ag1_repeats` | v11 / verify_model | process-wide timer, **serial loop** |
| D17-02 | `claude_d17_02_budget` | v11 | process-wide timer, serial loop |
| S19-02 | `claude_t19_24_quiet_reruns` stage d1702 (D17-02's module) | v11 | process-wide timer, serial loop |
| R19-02 | `claude_r19_02_low_load` (D17-01's replay) | v11 / verify_model | process-wide timer, serial loop |
| R19-01 | `claude_r19_01_pebbling_low_load` | v11 (x207 replay) | not recorded |
| S19-07, T19-24-S19-07 | `claude_s19_07_wphp_sat` | v11 / verify_model (x207) | not recorded |
| T19-24-R19-08 | `claude_r19_08_skyscrapers9` (AQ4 evaluate) | v11 / verify_model (x207) | not recorded |
| Y20-18 | `claude_y20_18_c7_union` (AE6 harness, three calls at a time) | v11 / verify_model (x207) | not recorded |

## Counts

| | D20 | Y20-18 | Total |
|---|---:|---:|---:|
| Calls | 90 | 200 | **290** |
| Recorded success (credited) | 81 | 199 | 280 |
| Timeout artifact (no credit) | 9 | 0 | 9 |
| Timeout, no file | 0 | 1 (02780) | 1 |
| Fresh result: accepted | 90 | 199 | 289 |
| Fresh result: not run (no file) | 0 | 1 | 1 |
| Indexed files whose exact bytes are unavailable | 0 | 0 | 0 |
| Calls in runs with serial checker timing enabled | 62 | 0 | 62 |
| Calls with a recorded checker CPU | 53 | 0 | 53 |
| Worker plus checker within 10 CPU seconds | 41 | 0 | 41 |

**Review correction, December 21.** The original generator assigns method metadata by run. Nine timeouts have no per-call reading. The [receipt audit](2026-12-21-evening-review.md) supersedes the initial timing count and leaves the archived ledger intact.

**Unknowns that apply everywhere:**

- No run recorded a witness digest at execution. Every witness digest was first measured at a later inventory (D20-01 … D20-15).
- 237 calls have no recorded checker CPU, including the nine timeout artifacts.
- For the 9 timeout artifacts it is unknown when the file was written relative to the deadline.

These 290 records are distinct from the K20-22 / K20-21 timer evidence of E21-01, and that evidence is not part of the ledger.

## Tests (all pass)

| Test | Result |
|---|---|
| The nine timeout artifacts remain nine distinct rows, `timeout artifact`, uncredited, although each fresh check accepts | pass |
| Y20-18 02780 is one row, `timeout, no file`, with no files, uncredited, fresh `not run` | pass |
| K20-22's later certified 02780 certificate (`a5b4f0a7…`) appears nowhere in this ledger | pass |

## Reproduce

```sh
python3 -m experiments.claude_e21_06_evidence_ledger   # reads E21-03 and D21-06 results; asserts the tests
```
