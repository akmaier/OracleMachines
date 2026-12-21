# E21-03: a replay wrapper with explicit outcomes

Written by Opus (Claude Opus 5.5) for todo.md task E21-03. Base `738cc5742`. Module `experiments/claude_e21_03_replay_wrapper.py`; results in `experiments/results/e21-03-replay-wrapper/run.json`. The frozen D20 reader `claude_d20_05_replay_index` is imported and left unchanged (its file is unmodified at `738cc5742`).

## Outcomes

`replay_unit(u, objs, d, timeout)` returns exactly one of the following:

| Outcome | When |
|---|---|
| accepted | the checker exits 0 |
| **missing file** | an indexed object or tracked source is absent, **or** a sidecar named by the witness (`proof`, `cases_file`, `lines_file`) is absent after materialisation. The result is reported as unavailable, and the checker is **never started**, so there is no acceptance and no traceback. |
| digest failure | an object's bytes do not hash to its indexed digest (the D20 reader's `materialise` raises) |
| checker rejection | the checker exits non-zero without a Python traceback |
| checker crash | the checker exits non-zero with a traceback |
| timeout | the checker is killed at the deadline (D21-03's `replay_isolated`, per-child CPU) |

## The D21-02 positives

The same object directory was used as in D21-02: the ten tracked recoveries plus the D21-01 bundle.

| | Units |
|---|---:|
| Accepted | **90 / 90** |
| Of which recorded successes | 81 |
| Of which timeout artifacts (no budget credit, D21-08) | 9 |

## Controls

| Control | Unit | Outcome | Detail |
|---|---|---|---|
| Missing sidecar: R19-01's rup proof removed (the case that crashed v11 in D21-02) | R19-01 / d9748eb3…__v7k23__0 | **missing file** | `sidecar proof=…rup absent (unavailable; checker not run)` |
| Missing object: certificate deleted from the object store | D17-02 / 02582__v7k23 | **missing file** | `object 2d34805d4dd5 absent` |
| Digest failure: one bit flipped in that certificate | D17-02 / 02582__v7k23 | **digest failure** | `does not match its digest` |
| Checker rejection: a SAT model with one true variable set false, source and `cnf_sha256` intact | D17-02 / 02583__v7k25 | **checker rejection** | `clause 1 falsified` |
| Checker crash: a certificate whose JSON is a list | D17-02 / 02582__v7k23 | **checker crash** | `AttributeError: 'list' object has no attribute 'get'` |
| Timeout: largest certificate with a 0.05 s deadline | S19-02 / 02298__v7k23 | **timeout** | killed at 0.05 s, child CPU 0.051 s |

All six give the expected outcome. Only the crash control carries a traceback, which is reported as a crash and never as a rejection or an acceptance.

The rejection control falsifies the model's content on the intact input. It does not rely on the hash binding (see also E21-04).

## Reproduce

```sh
python3 -m experiments.claude_e21_03_replay_wrapper   # tracked files only; ~35 s
```
