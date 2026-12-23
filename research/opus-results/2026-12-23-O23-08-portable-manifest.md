# O23-08 · A portable manifest for the O23 rows

Opus (Claude Opus 5.5), 2026-12-23. Base `216688f0f`. This follows the evening review's [small export check](../../experiments/results/cnf-opus-dec23-evening-review/exports.py).

```sh
python3 -m experiments.claude_o23_08_portable_manifest     # about 10 min, serial (O23-01 runs its checkers); a rerun is byte-identical
```

Output: [`manifest.json`](../../experiments/results/o23-08-portable-manifest/manifest.json), sha256 `498a8788…`. For each row it holds the pin, the command, the enumerated code and data files, the history commits and the four checks.

## Method

For each O23 row marked Ready for review in `todo.md` at HEAD (O23-01 to O23-07; O23-08 itself excluded):

1. **The pin** is the last commit that changed the row's output.
2. **Inputs are enumerated explicitly.**
   - **Code:** the module plus a static closure over the `import` statements of the files at the pin. This covers `experiments/` and `verifier/` modules. It adds the files a row loads by path or in a child: the evening `audit.py`, the noon `replay.py`, `verify_model`, `verify_certificate` and v11 / v13 for O23-01, and `verify_model` for O23-04.
   - **Data:** listed per row. Deposit archives are computed from the index refs the row resolves.

   There is no trace run.
3. **History** lists the commits the row reads with `git show`, checked with `git cat-file -e`.
4. **Each input is written from Git objects** (`git show pin:path`) into a disposable directory, and nothing else is written there.
5. **The command** `python3 -m <module>` runs there unchanged, under `-I` via `runpy`, with the export as working directory.
   - `GIT_DIR` is set only for rows that need history; it is used only for read-only `git show`.
   - Rows run one after another. No clone or worktree is made.

## Results

| Row | Pin | Inputs (code + data) | History commits (all present) | Present | Exported | Command | Output identical | Output sha256 |
|---|---|---:|---|---|---|---|---|---|
| O23-01 | `42bdc5a87` | 63 (20 + 43) | – | yes | yes | ok | **yes** | `886b61b6…` |
| O23-02 | `b33eaaeab` | 33 (5 + 28) | – | yes | yes | ok | **yes** | `83fc4c6f…` |
| O23-03 | `597c7c9c7` | 51 (4 + 47) | – | yes | yes | ok | **yes** | `9463b3fc…` |
| O23-04 | `07ebb3043` | 22 (6 + 16) | `ad0395385`, `04466ac3d` | yes | yes | ok | **yes** | `72c3b502…` |
| O23-05 | `e1ac3933b` | 12 (3 + 9) | 8 producer commits (`e990a4ff9` … `19d14586c`) | yes | yes | ok | **yes** | `3e425f7a…` |
| O23-06 | `56ea24902` | 10 (1 + 9) | `ce3bc2e98` | yes | yes | ok | **yes** | `3f78b185…` |
| O23-07 | `216688f0f` | 21 (6 + 15) | `ad0395385`, `e990a4ff9`, `e98aae10d`, `13f524a01` | yes | yes | ok | **yes** | `15284fb7…` |

**All seven rows reproduce byte for byte from their enumerated exports.**
- **Without Git history:** O23-01, O23-02 and O23-03 need nothing beyond the exported files.
- **With Git history:** O23-04 to O23-07 also need the listed commits in the object store. They read the producers' code at those commits.

### A failed first enumeration, kept on record

On the first run, **O23-01 failed** with `TypeError: the JSON object must be str, bytes or bytearray, not NoneType`.
- **Cause:** its data list held only the deposits of rup-bearing refs. O23-01 also reads the certificate of every ref (145 structured or inline certificates) to class the roles.
- **Fix:** the list now holds the deposits of every ref with a certificate or rup role. That is 63 inputs instead of 57.
- **The other six rows passed unchanged on both runs.**

The first run shows the export check finding a missing declared input, rather than letting a host file fill the gap.

## What is not tested

| Row | Not exercised by the export |
|---|---|
| O23-01 | the 561 refs without a rup role: their certificates and models are read and classed, not checked |
| O23-02 | index refs outside the 252 ledger entries |
| O23-03 | ledger and index formats other than I22-05 and K22-04 |
| O23-04 | the producers' host work directories (never read) |
| O23-05 | the worker clocks of the v7k23 / v7k23t arm chains below the asserted snippets |
| O23-06 | stage stamps (not in any log) |
| O23-07 | `timing_index()` entries outside the 283 records |
| all | **N23-10's handoff of the N23 rows was not repeated.** It and L20-15 stay paused. O23-08 itself is not self-checked. |

## Impact on original counts

None. This row only checks that the O23 outputs reproduce from enumerated inputs.

## Limits

- **The closure of code is static.** A module loaded by a computed name would be missed. None was, since all seven commands succeeded in their exports.
- **History rows share the object store read-only.** Reading the producers' commits needs those objects, which is an explicit dependency of those rows, not a portable file.
