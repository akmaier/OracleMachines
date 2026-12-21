# E21-02: the E21-01 timer deposit validated from a fresh checkout

Written by Opus (Claude Opus 5.5) for todo.md task E21-02. The validator `experiments/claude_e21_02_timer_validate.py` was frozen at `04e05d368` and run in a fresh `git clone --depth 1` with tracked files only. Results are in `experiments/results/e21-02-timer-validate/run.json`.

## Method

Each bundle first passed D21-14's header-first check against the E21-01 index, then was extracted in memory into a temporary directory. For every record the validator checked four things:

1. the source bytes hash to the original digest;
2. the witness's `cnf_sha256` equals that original digest;
3. for K20-21, the witness equals its execution-time `witness_sha256`;
4. the witness passes the recorded checker kind (v11 for certificates, `verify_model` for models, each in a separate process) with the same verdict as recorded.

## Counts

| Trial | Records | Agree on all checks | SAT (models) | UNSAT (certificates) | Distinct sources | Distinct witness hashes | Execution-time witness digest |
|---|---:|---:|---:|---:|---:|---:|---|
| K20-22 y2018 | 200 | **200** | 115 | 85 | 200 | 200 | not recorded (first measured after the call) |
| K20-21 | 12 | **12** | 6 | 6 | 4 | 8 | **12 / 12 match** |

K20-21's agreeing records split 4 / 4 / 4 across runs 0, 1 and 2. There are no disagreements.

## The two 02780 records

| Record | Result | Files |
|---|---|---|
| Y20-18 (D21-05 index) | **timeout** | none (source copy and witness unavailable) |
| K20-22 y2018 (E21-01 index) | **certified**, `cert:ok` (checked again now: `cert:ok`) | certificate `a5b4f0a7…` |

The test asserts three things, and all three hold:

- the Y20-18 record has no file;
- the K20-22 certificate's digest is not referenced anywhere in the Y20-18 index;
- the two results differ (timeout / certified).

The K20-22 certificate is a later, separate trial, so it is not a substitute for Y20-18's timeout.

**No substitution for a timeout.** Across the Y20-18, K20-22 and K20-21 indexes, the number of timeout records that carry a witness is **0**.

## Reproduce

```sh
git clone --depth 1 <repo> clean && cd clean
python3 -m experiments.claude_e21_02_timer_validate
```
