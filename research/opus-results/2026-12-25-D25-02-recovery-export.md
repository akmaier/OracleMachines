# D25-02 — A reproducible recovery export

Task (todo.md D25-02): provide an explicit tracked file list for an archival copy, alongside the existing replay list. Include all four receipts and every referenced location needed to reproduce the archive comparison. Pin the files and record the actual size. Test restoring a required member in temporary storage. Commit metadata only.

The script `experiments/claude_d25_02_recovery_export.py` used base `d0c41bf77`. Both file lists reproduced byte for byte. The JSON digests below refer to the committed run. On Python 3.14.5 the missing-history exception used different quotation marks. Without cached bytecode the trace also counted the D25-01 module as an archive read, moving one file (16,583 bytes) between categories. Repeating with cached bytecode restored the original categories. All 103 paths, file sizes, content digests and Git blobs agreed in both runs.

| File | sha256 | Contents |
|---|---|---|
| `experiments/results/d25-02-recovery-export/recovery_export.json` | `2dd91177…` | Every file's size, sha256, git blob and reason; trace, reproduction and restore results |
| `experiments/results/d25-02-recovery-export/replay_files.txt` | `d8afe0f7…` | The 59-file replay list, one path per line |
| `experiments/results/d25-02-recovery-export/recovery_files.txt` | `334c9462…` | The 103-file recovery list |

Either list can be exported with `git archive --format=tar HEAD -- $(cat <list>)`.

## The two lists

| List | Files | Bytes |
|---|---:|---:|
| **Replay**: the C25-08 export, rebuilt exactly as C25-08 builds it and checked against its recorded 59 files and 46,085,283 bytes | 59 | 46,085,283 |
| **Recovery**: replay plus the rows below | **103** | **60,826,374** |
| · the four I22-05 deposits outside the replay export (D25-01) | 4 | 10,078,648 |
| · other files read by the archive comparison (morning audit, D25-01) | 9 | 1,773,201 |
| · other files read only by the noon audit's timing part | 26 | 2,829,223 |
| · scripts that rebuild the exports (B25-03, C25-07, C25-08 and D25-01 modules; noon `replay_all.py`) | 5 | 60,019 |

**Receipts.** All four receipts named by the noon audit are in the replay list (asserted):

- Dec 23 noon `replay.json`;
- Dec 24 noon `extra.json`;
- Dec 16 noon `proof-audit.jsonl`;
- Dec 16 noon `proof-checks.json`.

**Pins.** Every path is tracked, and its working-tree bytes equal its HEAD blob (asserted).

**Archive-comparison files.** The nine are:

- the U24-08 archive table and the I22-05 index;
- B25-03's inventory and B25-07's omissions;
- the Dec 23 evening, Dec 25 early and Dec 25 morning `audit.json`;
- the morning `audit.py`;
- the noon `audit.json`, which D25-01 pins.

**Noon-only files.** The 26 are:

- the eight timing logs (D17-01, D17-02, K20-20, K20-21, K20-22, R19-02, S19-02, T19-23);
- P24-03, P24-08, R24-08, S24-03, S24-04 and S24-08;
- C25-01, C25-05, C25-06 and C25-08 outputs;
- the Dec 24 noon and afternoon reviews;
- the Dec 23 noon `replay.py`;
- the noon `audit.py` itself;
- R19-08's manifest, X251's `w6/run.jsonl`, and `experiments/claude_t19_15_23.py`.

## How the list was found

A subprocess ran the comparison from the repository root, with an audit hook on file opens and subprocess launches. It ran in three phases:

1. the morning review `audit.py`;
2. D25-01, with output redirected to a temporary directory;
3. the noon review `audit.py`.

Each phase's output had to equal its tracked file. The phases read 55, 58 and 85 tracked files, and no untracked file.

Two kinds of subprocess launch were found:

- **One checker.** `verifier/verify_model.py`, run by the noon chain; its import closure is in the list.
- **Nine `git show <rev>:<path>` calls.** These come from the Dec 24 afternoon review's `pinned()`, which asserts that each timing log at its result commit equals the file. They are listed as history references. Each was checked to be:
  - an ancestor of HEAD;
  - a blob equal to the HEAD file.

  | Rev | Path |
  |---|---|
  | `13f524a01` | `d17-01-ag1-repeats/runs.jsonl` |
  | `e98aae10d` | `d17-02-budget/runs.jsonl` |
  | `04466ac3d` | `k20-20-exit-records/runs.jsonl` |
  | `da8e5cc9f` | `k20-21-r1908-fresh/run.json` |
  | `e990a4ff9` | `k20-22-replay-cpu/run.json` |
  | `19d14586c` | `r19-02-low-load/runs.jsonl` |
  | `ce3bc2e98` | `s19-02-quiet/runs.jsonl` |
  | `ad0395385` | `t19-15-23/run.json` and `experiments/claude_t19_15_23.py` |

## Reproduction from the recovery copy

The 103 files were exported with `git archive HEAD` into a temporary directory and committed there as a fresh local repository, because D25-01 asks git for blob ids.

| Run in the copy | Result |
|---|---|
| Morning review `audit.py` | stdout equals its tracked `audit.json`, byte for byte |
| D25-01 | writes its tracked `coverage.json` (`19bdcc5e…`), byte for byte |
| Noon review `audit.py`, files only | stops at its first history reference, `git show 13f524a01:…/d17-01-ag1-repeats/runs.jsonl` |
| Noon review `audit.py`, with the repository's object store as `GIT_DIR` (used only by its `git show` calls) | stdout equals its tracked `audit.json`, byte for byte |

**What this means.**

- The 41-versus-45 archive comparison reproduces from the 103 files alone.
- The full noon audit also needs the repository history containing the nine commits above. A file-only archive does not hold them. A recovery copy that must rerun the timing part should therefore keep the Git history (or a bundle of it). The files alone are not enough.

## Restoring a required member (temporary copy only)

In the copy, the K20-22 y2018 bundle (the export's single worst loss) was deleted. For two originals whose selected sets live in that bundle, each role was restored by digest from the remaining recovery files, written to a temporary directory, and checked with the unchanged checker as its receipt invoked it.

| Original | Checker | Restored from | Output |
|---|---|---|---|
| 00003 (SAT) | `verifier/verify_model.py` | D21-05 `objects.tar.gz`: cnf and model | `{"total": 1, "failed": 0}`: accepted |
| 00054 (UNSAT, external proof) | `verifier/verify_certificate_v11.py` | D21-05 `objects.tar.gz`: cnf, cert.json, rup (written as `00054.rup`) | `ACCEPT` |

**Controls:**

| Control | Result |
|---|---|
| 02780: its roles are held only by the deleted bundle | not restorable; the first missing role is cert.json (`a5b4f0a7…`) |
| A copy of D21-05 with 00054's cnf member altered (last clause removed) | the restore refuses it, because the digest differs from the manifest. Given to the checker anyway, it gives `REJECT: cnf hash mismatch` |

## Limits

- **History is needed for the noon timing check.** Without the nine history references, the noon audit's timing reconciliation cannot rerun. Its availability results, the omission counts, do reproduce from files alone, through the morning audit and D25-01.
- **The trace covers what runs.** The trace records opens and launches made by the Python process. The one checker subprocess was added through its import closure, not observed. Module imports from the standard library are not listed.
- **Scripts in the list.** The export scripts are included so the lists can be rebuilt. This task's own script is not in the list, because the pins are taken at the commit it is added in.
- **No checks per original.** The restore test checks two originals. D25-01 counts which others are restorable by content.

Reproduce from the repository root: `python3 -m experiments.claude_d25_02_recovery_export`.
