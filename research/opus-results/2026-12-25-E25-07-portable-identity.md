# E25-07 — Reproducible export identity, apart from host diagnostics

Task (todo.md E25-07): from the existing D25-02 and D25-05 records, produce a portable check of content pins, verifier outcomes, input labels and controls. Keep Python paths, cache state and error messages as diagnostics. Test a missing historical reference and a changed file digest on copies.

Script: [`experiments/claude_e25_07_portable_identity.py`](../../experiments/claude_e25_07_portable_identity.py), base `1bc6612e2`. It takes about 4 minutes, almost all of it in rerunning the checkers. Two serial runs gave byte-identical outputs.

**Outputs**, in `experiments/results/e25-07-portable-identity/`:

| File | Holds |
|---|---|
| [`identity.json`](../../experiments/results/e25-07-portable-identity/identity.json) | the portable identity (sha256 `f9c5cea4…`) |
| [`partition.json`](../../experiments/results/e25-07-portable-identity/partition.json) (`fbd6fc81…`) | every leaf of the D25-02 and D25-05 records, classed as identity or diagnostic, with the reason |
| [`check.json`](../../experiments/results/e25-07-portable-identity/check.json) (`572b5a63…`) | the identity check in four places, with the differences found |

**Inputs**, each pinned by full sha256:

- D25-02's `recovery_export.json`, `recovery_files.txt` and `replay_files.txt`;
- D25-05's `boundaries.json` (`513baa74…`);
- the C25-07 manifest.

## Partition of the two records

A leaf is a **diagnostic** when it is one of the following; every other leaf is identity:

- an interpreter or installation path;
- bytecode-cache state;
- an error or output message;
- a count or list of files opened, which depends on the cache.

| Record | Leaves | Identity | Diagnostics |
|---|---:|---:|---|
| D25-02 `recovery_export.json` | 633 | 621 | 5 error or output messages (restore outputs, the altered-cnf checker message, the noon audit's stderr tail); 7 file-access trace counts and lists |
| D25-05 `boundaries.json` | 291 | 255 | 8 interpreter or installation paths (the Cellar `_distutils_hack` source and module path in each of the four children); 24 bytecode-cache entries (`__pycache__/*.pyc` reads and notes); 4 counts of Python-installation files opened |

Every diagnostic path is listed in `partition.json`.

## The portable identity

`identity.json` holds only digests, sizes, repository-relative paths, ids, labels and outcome categories:

| Part | Entries | Source |
|---|---:|---|
| `content_pins` | 103 | D25-02 pins: path, bytes, sha256 |
| `recovery_list` | 1 | sha256 of the sorted 103 paths, one per line; equals `recovery_files.txt` (`334c9462…`, asserted) |
| `history_references` | 9 | `rev:path` → git blob |
| `input_labels` | 312 | id → source digest and verdict, from the manifest |
| `verifier_outcomes` | 6 | D25-05's four C25-08 cases (SAT 00003, UNSAT 00054, timeout 02498, proof random3__200_1) and D25-02's two restores from D21-05 (00003, 00054): id, checker, `accepted` |
| `controls` | 2 | 02780 has neither role in D21-05; 00054's cnf without its last clause: digest differs, checker `not accepted` |

## The check

`check(root, git_dir, expected)` reads only the paths and references that `identity.json` names. It takes no values from it. It re-derives:

- **pins** from the files under `root`;
- **history** by `git --git-dir=<git_dir> rev-parse <rev>:<path>`, or `missing` if no object store is given;
- **labels** from the checkout's manifest;
- **verifier outcomes**, by running the checkers in the checkout:
  - the four C25-08 cases from their manifest deposits;
  - the two restores from the checkout's D21-05;
- **controls**, by rerunning them.

Its diagnostics are never compared: the Python version, which `__pycache__` directories exist, and the checker messages.

| Where | Differences from `identity.json` |
|---|---|
| Repository | none |
| `git archive HEAD` copy of the 103 recovery files, **no history** | exactly 9: every history reference `missing`; all pins, labels, outcomes and controls equal |
| The same copy with the repository's object store (`GIT_DIR`) | none |
| That copy with one byte of `g22-01-aj5-witnesses/focus-sources.tar.gz` changed | exactly 1: that file's `sha256` |

**The diagnostics differed between places while the identity did not:**

- The repository had `experiments/__pycache__` and `verifier/__pycache__`.
- The fresh copy started with none.
- `verifier/__pycache__` appeared there after its first checker runs.

The checker messages matched in all four places:

- `ACCEPT`;
- `{"total": 1, "failed": 0}`;
- the proof's `positive` / `sat_control_rejected` / `bare_empty_rejected`;
- `REJECT: cnf hash mismatch` for the control.

They are recorded as diagnostics only.

## Limits

- **The altered-cnf control is a digest rejection.** v11 rejects it at its hash check, as D25-02 recorded. E25-03 has a semantic proof rejection.
- **The history check confirms blob identity, not file content.** The nine blobs are resolved through the object store, and their bytes are not compared here. D25-02 showed that the noon audit reads exactly these.
- **The diagnostics depend on this host** (Python 3.15 from Homebrew, a setuptools `.pth` hook). They are kept as found and not normalized.

Reproduce from the repository root: `python3 -m experiments.claude_e25_07_portable_identity`.
