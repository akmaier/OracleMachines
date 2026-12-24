# P24-07 · Checking O23-08's dependency and scope statements

Opus (Claude Opus 5.5), 2026-12-24. Base `b65efdad9`.

**Inputs, all read only:**
- I22-05's index and K22-04's trials;
- O23-01's `roles()`, imported unchanged and run on a **counting proxy** of N23-01's store;
- O23-01's and O23-08's code (snippets asserted);
- O23-08's manifest, read but **never rewritten**;
- O23-08's `run_row()`, imported unchanged, for two rows.

```sh
python3 -m experiments.claude_p24_07_manifest_scope     # about 2 min, serial; a rerun is byte-identical
```

Output: [`scope.json`](../../experiments/results/p24-07-manifest-scope/scope.json), sha256 `00055ffd…`.

## Counts

| Role set | Refs | With rup |
|---|---:|---|
| certificate + rup | 141 | yes |
| bare rup | 12 | yes |
| model | 362 | no |
| certificate without a proof file | 145 | no |
| cnf only | 1 | no |
| **total** | **661** | **153 with, 508 without** |

- **The 153 rup refs** form **100 bundles**: 88 certificate + rup and 12 bare.
- They carry **80 distinct proof digests** on **79 inputs**.
- **O23-08's figure of 561 is 661 − 100**, refs minus bundles. That mixes the two units. **The complement of the rup refs is 661 − 153 = 508**, which reproduces the midnight review's correction.

## Which roles O23-01's classification opens

Every store fetch made by `roles()` on all 661 refs and the Dec 14 trials was counted:

| Role | Fetched | Treatment |
|---|---:|---|
| `cert.json` | **166** (the distinct certificates behind 286 certificate refs) | opened, to read whether `proof` is a file name, inline lines or absent |
| `model.json` | **0** | classed by role name only |
| `rup` | **0** | classed by role name only |
| `cnf` | **0** | the digest is the identity |

- The output's role classes equal O23-01's recorded ones.
- The 166 certificates come from **10 archives, all in O23-08's data list for O23-01**. The list is a superset, because it holds every archive of any certificate or rup ref.
- **Correction to O23-08's untested statement** ("their certificates and models read, not checked"): **models are not read.** Only certificates are opened by the classification.
- **O23-01's bundle check** separately reads every role of the 100 rup bundles (cnf, cert.json, rup) plus one donor rup per bundle. This is asserted from the code, not rerun here.

## Replaying when queue statuses change

**O23-08's default entry point selects rows by their status in `todo.md` at HEAD** (`if not s.startswith('Ready for review')`). After the midnight review, O23-01 to O23-07 are all `Reviewed 2026-12-24`, so **`python3 -m experiments.claude_o23_08_portable_manifest` would now run no row.**

Two rows replayed with `run_row()` regardless of status:

| Row | History | Pin | Inputs (same as the old manifest) | Command | Output identical | Output sha256 |
|---|---|---|---|---|---|---|
| **O23-03** (history-free) | none | `597c7c9c7` | 51, **yes** | ok | **yes** | `9463b3fc…` = old manifest |
| **O23-06** (history-dependent) | `ce3bc2e98` present | `56ea24902` | 10, **yes** | ok | **yes** | `3f78b185…` = old manifest |

**How to replay a row whatever its status:**

```python
from experiments import claude_o23_08_portable_manifest as m
r = m.run_row('O23-06', m.ROWS['O23-06'])   # exports from Git objects into a temporary directory and runs there
assert r['output_identical'] and r['output_sha256'] == '3f78b1855427c9df3b2f070f5ee009271ea792030c8d5409d1bd1d39d615b260'
```

**The old manifest is preserved.** Its sha256 is `498a8788…` before and after the run. The new results are written only to `p24-07-manifest-scope/scope.json`.

## Impact on original counts

None. This row checks statements about scope and reproduction.

## Limits

- **The fetch count covers `roles()` only.** O23-01's bundle reads are asserted from the code.
- **Two of the seven rows were replayed here.** The midnight review replayed all seven before the status change.
