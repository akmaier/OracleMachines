# R24-02 — Missing files versus checker failures

Task (todo.md R24-02): reproduce the seven archived Q24-02 controls without accessing the AS9 scratch directory. Report unrun host checks as unavailable. Test that a completely absent input set cannot be counted as a verifier rejection, and keep the 70 historical file observations separate.

Script: `experiments/claude_r24_02_missing_files.py`. Output: `experiments/results/r24-02-missing-files/missing.json` (sha256 `1e9fa6c2…`, identical on rerun).

How it was run:

- Q24-02's `first_missing` and `check` were imported unchanged.
- The two intact bundles were located exactly as Q24-02 located them and read through N23-01's Store.
- The unchanged `verify_model.py` (`9f423f20c`) and `verify_certificate_v11.py` (`0fed5eab2`) ran serially in temporary directories.
- No scratch path is opened. Q24-02's `files.json` (`9116876a…`) is read, pinned, and left untouched.

**Verdict:**

- All seven controls reproduce, and every field equals the historical record.
- The checker's exit status is 1 both for a missing file and for a genuine rejection, so it cannot separate them.
- A rule that consults file presence first counts **0 of the 12 absent AS9 inputs as rejections**. A rule based on exit status alone would have counted all 12.

## The seven archived controls

| Bundle | Case | Classified | Exit | Checker output | Equal to Q24-02 |
|---|---|---|---:|---|---|
| Model | complete | — | 0 | `verified: true` | yes |
| Model | cnf removed | cnf | 1 | `verified: false`, reason `error: FileNotFoundError` | yes |
| Model | witness removed | witness | 1 | `verified: false`, reason `error: FileNotFoundError` | yes |
| v11 certificate | complete | — | 0 | `ACCEPT` | yes |
| v11 certificate | cnf removed | cnf | 1 | stderr `FileNotFoundError … '<stem>.cnf'` | yes |
| v11 certificate | witness removed | witness | 1 | stderr `FileNotFoundError … '<stem>.cert.json'` | yes |
| v11 certificate | proof removed | proof | 1 | stderr `FileNotFoundError … '01812.rup'` | yes |

Equality covers the classification and the whole normalized checker record: exit, last and first stdout line, stderr, traceback flag and error type.

## Genuine rejections with every file present

| Change on a copy of an intact bundle | Exit | Checker output |
|---|---:|---|
| Model with the other bundle's cnf | 1 | `verified: false`, `cnf hash mismatch` |
| Model with an emptied assignment | 1 | `verified: false`, `clause 1 falsified` |
| Certificate with the other bundle's cnf | 1 | `REJECT: cnf hash mismatch` |
| Certificate with an emptied proof | 1 | `REJECT: no empty clause` |

Missing files give exit {1}, and rejections give exit {1}. The model checker even reports a missing input as `verified: false`, the same field it uses for a rejection. Only the reason string differs.

## The decision rule

1. Classify by presence first, in the order a checker needs the files: cnf, witness, proof named by the certificate.
2. If any role is missing, the outcome is `unavailable: <role> missing`. The checker still runs, and its output is recorded, but its verdict is not used.
3. Only a complete set can be `accepted` (exit 0) or `rejected` (any other exit).

All four rejections above come out `rejected`. All five missing-file controls come out `unavailable` (two for the model and three for the certificate, corrected in the [noon review](2026-12-24-noon-review.md)).

## The twelve absent AS9 inputs

Each of the twelve inputs (6 SAT run with `verify_model`, 6 UNSAT with v11; ten with successful timings, two timeout-only) is run through the rule in its own fresh, empty temporary directory. The checker for the input's truth is run on the absent witness path under the input's name.

| Outcome | Inputs | Checker exit ≠ 0 |
|---|---:|---:|
| `unavailable: cnf missing` | 12 | 12 |
| `rejected` | **0** | — |

## The 70 historical observations

Q24-02's 70 file observations (60 T19-15 witnesses, 10 AS9 eval witnesses) are copied into `historical` with their recorded digests, classification (`cnf` missing, 70) and exit (1, 70). Each is marked `check_now: not run: host file not opened by this pass`. They are a record of what Q24-02 saw on its host, not a result of this run.

Independently checked AS9 answers: 0. No count changes.

Reproduce from the repository root: `python3 -m experiments.claude_r24_02_missing_files`.
