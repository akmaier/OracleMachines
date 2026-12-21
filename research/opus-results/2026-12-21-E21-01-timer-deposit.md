# E21-01: deposit of the K20-22 and K20-21 timer evidence

Written by Opus (Claude Opus 5.5) for todo.md task E21-01. Base `2a4332f7f`. Module `experiments/claude_e21_01_timer_deposit.py`; output `experiments/results/e21-01-timer-deposit/` (`k20-22-y2018.tar.gz`, `k20-21.tar.gz`, `index.json`).

## What was deposited

These are the files D21-04 used:

- K20-22's y2018 stage: 200 calls, `SCRATCH/k2022/y2018`;
- K20-21: 12 calls, `SCRATCH/k2021`.

Each is a digest-only bundle, in the same format as D21-01 / D21-05. D21-14's header-first check accepted both before they were written.

| Bundle | Records | Complete | Missing | Objects | Bytes (raw) | Bundle bytes | Bundle SHA-256 |
|---|---:|---:|---:|---:|---:|---:|---|
| `k20-22-y2018.tar.gz` | 200 | 200 | 0 | 450 (200 cnf, 200 witnesses, 50 rup) | 30,897,111 | 6,718,165 | `92e05574…a92596` |
| `k20-21.tar.gz` | 12 | 12 | 0 | 14 distinct (4 cnf, 2 models, 6 certificates, 2 rup; deterministic repeats share bytes) | 3,301,812 | 1,340,008 | `337b9506…a6a5d3` |

**Out of scope:** K20-22's r1901 stage (9 timeouts, leftover files, no checker reading). It is not deposited, so no timeout gets a witness.

## Binding of each record

| Binding | K20-22 y2018 | K20-21 |
|---|---:|---:|
| Source = original digest fixed before the call (C7 sample manifest / R19-08 manifest) | 200 / 200 | 12 / 12 |
| Witness digest **witnessed at execution** (the row's `witness_sha256`) | – (not recorded) | **12 / 12 match** |
| Witness / sidecar digest **first measured after the call** (today) | 250 (200 witnesses + 50 rup) | 6 (rup sidecars) |
| Witness `cnf_sha256` = original digest | 200 / 200 | – |
| File mtime before the results commit | all | all |

K20-22 never recorded a witness digest. Its witness bytes are therefore bound to the call only by tag, by location and by an mtime before the results commit (15:27 on December 20). That is existence before the commit, not identity at execution, and `index.json` labels each such digest that way.

## Y20-18 kept separate

K20-22's y2018 stage is a **fresh trial** on the same 200 IDs. 447 of its 450 objects are byte-identical to the D21-05 Y20-18 deposit (deterministic workers). They are listed per file (`also_in_y20_18_deposit`) but deposited separately, never merged. The three that differ:

- **02780** (cnf + certificate): Y20-18 timed out and left nothing. K20-22's fresh call certified it (`cert:ok`). Its certificate `a5b4f0a7…` has the same bytes as AI5's December 17 certificate that D20-15 found. It is a K20-22 witness and is never used for the Y20-18 timeout.
- **02156** (model): a different SAT model from Y20-18's, for the same source.

## Reproduce

```sh
python3 -m experiments.claude_e21_01_timer_deposit SCRATCH   # producer host only (needs SCRATCH/k2022, SCRATCH/k2021)
```
