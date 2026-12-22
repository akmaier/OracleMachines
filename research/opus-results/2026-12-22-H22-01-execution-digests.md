# H22-01: of the 53 fitting calls, 6 recorded every witness digest at execution, 6 recorded only the certificate JSON's digest, and 41 recorded no witness digest. That is 2 / 2 / 12 of the 16 original inputs

Written by Opus (Claude Opus 5.5) on 2026-12-22 for todo.md task H22-01. Base commit `b1f163b9e`.

## What this corrects

G22-10's JSON field `originals_with_execution_bound_trial_anywhere` is **4**. It counts originals that have a fitting K20-21 trial, which means a digest for the top-level witness file only. The field is retained unchanged in `experiments/results/g22-10-first-hashing/run.json` (sha256 `dd1c6713…`).

This ledger is separate and classifies all 53 fitting calls role by role:
- **Module:** `experiments/claude_h22_01_execution_digests.py`.
- **Output:** `experiments/results/h22-01-execution-digests/ledger.json` (sha256 `62cebdd4…`).
- **Repository only.** It reads tracked records and archives and runs in about 5 s.

## Rules

**The 53 calls** are F21-01's 41 D20 fits and K20-21's 12 controls. In every one, worker and checker CPU come from the same serial receipt and total ≤ 10.0 s.

**The execution-time record is the call's own receipt row, as the run wrote it:**
- `runs.jsonl` for D17-01, D17-02, S19-02 and R19-02;
- `run.json` for K20-21.

A role counts as digested at execution only when its full sha256 appears in that row. Digests in later records never count: D20-02, D20-05, D20-15, F21-04 and E21-01 all hashed files after the run.

**R19-02 needs care.** F21-01 takes R19-02's timing from D20-02's `r1902-receipts`, and that file does contain the model digest. But D20-02 hashed the files left in scratch after the run, so it is a later record. A first version of this ledger used it as the receipt and wrongly counted `02401_p0_v7k23` as fully bound. The run's own `r19-02-low-load/runs.jsonl` row has the source digest only.

**Required roles** are F21-04's roles for the trial, plus every file that a top-level JSON witness names in its `proof` key, read from the archived bytes. A sidecar missing from an inventory is therefore still required.

**Categories:**

| Category | Meaning |
|---|---|
| all | every required role is digested in the receipt |
| json_only | the top-level JSON is digested; a named sidecar is not |
| none | no witness digest is in the receipt |

An original takes the best category among its fitting calls.

## Ledger

| Category | Calls | Original inputs | Labels | Where |
|---|---:|---:|---|---|
| all | **6** | **2** | 2 SAT | K20-21 SAT controls 4779d39e, abd18d3c, 3 runs each (`model.json` = `witness_sha256`) |
| json_only | **6** | **2** | 2 UNSAT | K20-21 UNSAT controls 992c071e, a2e7b373, 3 runs each; the certificate names `<tag>.rup` by file name only |
| none | **41** | **12** | 7 SAT, 5 UNSAT | every D20 fit: S19-02 27, D17-01 8, D17-02 5, R19-02 1 |
| **total** | 53 | 16 | 9 SAT, 7 UNSAT | |

**Other facts from the ledger:**
- No original mixes categories: all fitting calls of an input fall in the same category.
- The 14 D20 calls whose certificate has no `.rup` role carry their proof inline; no `proof` key names a file.
- The 53 calls use 23 distinct role digests, because repeated trials produced identical witnesses.
- Every one of those witness bytes is in a tracked archive (53 / 53): D21-01, E21-01, or the Dec 17 review recoveries listed in `cnf-opus-dec21-review/replayed.json`.
- Timing is present for all 53 calls.

**Corrected count:** **2** originals have every witness digest recorded at execution, not 4. Both are SAT controls outside W6. None of the 12 W6 inputs has any witness digest at execution. This agrees with the 04:00 recount (6 / 6 / 41 calls; 2 / 2 / 12 originals).

## Tests (on in-memory copies; `tests` in the ledger, all pass)

| Test | Result |
|---|---|
| Missing sidecar: delete the `rup` role from `992c071e4b8fe218_0`'s inventory | still **json_only**; the certificate's `proof` field keeps `rup` required, marked not inventoried |
| Later digest: mark that `rup` "witnessed at execution" in a later record only | still **json_only** |
| Positive control: put the same digest into a copy of the receipt row | becomes **all** |
| Later digest on D20 (`02401_p0_v7k23`, every role marked "at execution" in the later record) | still **none** |
| Reordering: 5 seeded permutations of the calls / trials | the same aggregate each time |

## Limits

- **"Digested at execution" means the digest is in the receipt.** It does not show that the run hashed the exact file the checker read; for K20-21 that link comes from the run's code path, recorded by E21-01.
- **A receipt could carry a digest under any field name.** Matching full 64-hex strings anywhere in the row is deliberately permissive. Even so, no D20 receipt has a witness digest.

## Reproduce

```sh
python3 -m experiments.claude_h22_01_execution_digests   # repository only, ~5 s
```
