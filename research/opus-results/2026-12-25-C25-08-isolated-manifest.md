# C25-08 — The manifest tested from an isolated export of tracked evidence

Task (todo.md C25-08): after C25-07, check every manifest reference using only the named deposits. Replay one SAT, one UNSAT and one timeout case with the existing checkers. Test an absent role, a wrong role and a swapped source in temporary copies. Report any checkout or dependency limits.

Script: `experiments/claude_c25_08_isolated_manifest.py`, base `6d8addfce`. Output: `experiments/results/c25-08-isolated-manifest/isolated.json` (sha256 `2d268e36…`, identical on rerun; about 3.5 min per run). The CPU reading that `verify_model.py` prints with each result is masked in the output, because it varies between runs. No producer or solver was run, and no deposit was written.

## The isolated export

`git archive HEAD` of exactly the tracked files the manifest names, unpacked into a fresh temporary directory, with nothing else from the repository. The script asserts that the unpacked file list equals the named list and that every file is tracked.

| Part | Files |
|---|---:|
| C25-07 `manifest.json` (sha256 `7675497a…`, pinned) | 1 |
| Deposits named by the manifest's roles | 41 |
| Receipts: Dec 23 noon `replay.json`, Dec 24 noon `extra.json`, Dec 16 noon `proof-audit.jsonl`, plus `proof-checks.json` | 4 |
| Companion: A25-01 `archive_table_links.csv` | 1 |
| Checkers and their import closure, found by parsing imports | 12 |
| **Total** | **59 files, 46,085,283 bytes** |

**Checker closure:**

- Dec 16 noon `check_saved.py`;
- in `verifier/`: `verify_model.py`, `verify_certificate.py`, and `verify_certificate_v4`, `v6`, `v7`, `v8`, `v9`, `v10`, `v11`, `v12` and `v13.py`.

**What the file-access check records**

- The runner uses `python3 -I -c` with the export as its working directory. Its hook observes Python `open` events with pathname arguments in the parent after installation.
- The filter permits path prefixes for the export, the system temporary directory, the Python installation and `/dev/`. It uses string prefixes. It does not enforce directory boundaries or observe checker subprocesses.
- **No observed parent path fell outside those prefixes.** This is a diagnostic on the parent. It cannot certify filesystem isolation for the process tree.
- The JSON field `limits.export.receipts` lists the three primary record files. The fourth file, `proof-checks.json`, is named separately by `check_record` in the manifest and included in the 59 files.

## References (all 312 entries)

For every role, the runner:

- opens the deposit and member;
- checks the stored sha256;
- gunzips where stored gzip and checks the role digest;
- checks that the cnf is the original's source.

For every entry, it also checks that:

- the receipt path resolves and its hashes equal the set;
- the companion line names the same source;
- the checker file exists.

**Result: 312 entries and 690 roles, 0 failures.**

## Replays with the existing checkers (as the receipts invoked them)

| Case | Original | Checker | Output | Result |
|---|---|---|---|---|
| SAT | 00003 | `verifier/verify_model.py` | `{"total": 1, "failed": 0}` | accepted |
| UNSAT, with an external RUP proof | 00054 | `verifier/verify_certificate_v11.py` | `ACCEPT` | accepted |
| Timeout-only (AJ11) | 02498 | `verifier/verify_certificate_v11.py` | `ACCEPT` | accepted |
| Bare proof | random3__200_1 | Dec 16 noon `check_saved.check` | `positive`, `sat_control_rejected`, `bare_empty_rejected` all true | accepted |

Each replay ran in its own temporary directory, with the role bytes read from the exported deposits.

- **Model and certificate checks.** `w.cnf` and `w.<witness>`, plus the proof under the name the certificate gives (`00054.rup`).
- **Bare proof.** `proofs/<id>.cnf` and `proofs/<id>.rup.gz` beside an unchanged copy of `check_saved.py`.

**02498's acceptance is an answer only.** Its receipt keeps `timeout: true`, and it earns no timing credit (C25-06).

## Controls (temporary copies only)

| Control | Expected | Output | Result |
|---|---|---|---|
| **Absent role:** 00054 without its RUP proof file | unavailable | `FileNotFoundError … '00054.rup'` | unavailable |
| **Absent role:** 00003 without its model | unavailable | `verified: false, error: FileNotFoundError`; `failed: 1` | unavailable |
| **Wrong role:** 00054's certificate given to `verify_model.py` as 00003's model | not accepted | `failed: 1` | not accepted |
| **Swapped source:** 00003's model with the cnf of 00051 | not accepted | `failed: 1` | not accepted |
| **Swapped source:** 02498's certificate with 00054's cnf | not accepted | `REJECT: cnf hash mismatch` | not accepted |
| **Manifest copy** with the cnf roles of 00003 and 00051 swapped | exactly those two fail | 00003 and 00051: "not the source", "receipt hashes differ" | as expected |

## Checkout and dependency limits

- **Python standard library only.** The checkers need nothing else, apart from their `verifier/` import closure. The run used Python 3.15.1.
- **Checker paths.** Under `-I` the script directory is not on `sys.path`, so v4, v11 and v13 each insert their own directory themselves. That is how the receipts invoked them. Running a checker by any other route must keep the 12-file closure together in `verifier/`.
- **`check_saved.py` needs the export root on `sys.path`.** It imports `verifier.verify_model` and `verifier.verify_certificate`. Its Dec 16 run had the repository root there, and the runner inserts the export root the same way.
- **Tracked bytes only.** `git archive` exports the bytes at HEAD. Untracked and ignored directories (`certs/`, `tmp/`, scratch) are absent by construction, and none is needed.
- **Size.** The export is 46 MB. Roles are read from `.tar.gz` members in memory, and the largest are certificates of several MB. This task replayed four examples. The December 24 command uses the wider checkout and a different set of receipts.
- **File loss.** B25-07 used 45 deposits and allowed every checked answer. This export includes 41 deposits and selects one set per original. The [noon review](2026-12-25-noon-review.md) found that losing one exported deposit can remove as many as 200 answers. The earlier maximum of 37 applies to the wider archive.

Reproduce from the repository root: `python3 -m experiments.claude_c25_08_isolated_manifest`.
