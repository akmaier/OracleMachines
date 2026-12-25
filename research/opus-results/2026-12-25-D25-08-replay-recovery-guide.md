# D25-08 — Replay and recovery guide for the 312 checked originals

This guide covers two separate questions. Keep them apart:

1. **Replay.** Does every recorded answer pass its unchanged checker again, from tracked files? Yes: all 312 pass from a 59-file export.
2. **Tolerance of a missing file.** If one file is lost, which answers can still be checked? In the 59-file export, losing one deposit can cost 200 answers. In the 45-deposit archive the worst single loss is 37.

Run everything from the repository root at a checkout that contains the files below. Every command was run for this guide; the checks are in `experiments/claude_d25_08_guide_check.py`. Base `6787f7070`.

## 1. What each answer rests on

The [portable manifest](../../experiments/results/c25-07-portable-manifest/manifest.json) (C25-07) names one checked set per original. Each set gives:

- the role digests;
- the deposit and member;
- the checker;
- the receipt that accepted it.

The [CSV](../../experiments/results/c25-07-portable-manifest/manifest.csv) has one line per original and role. Its companion is the [A25-01 table](../../experiments/results/a25-01-auditable-table/archive_table_links.csv).

| Count | Value |
|---|---|
| Originals | 312: 169 SAT, 143 UNSAT |
| Checkers | `verify_model.py` 169, `verify_certificate_v11.py` 102, `verify_certificate_v13.py` 29, Dec 16 `check_saved.py` 12 |
| Roles | 690, in 41 deposits |
| Timeout-only answers | 02498 and 02902: checkable, with no timing credit ([C25-06](2026-12-25-C25-06-timeout-trace.md)) |

## 2. Replay: all 312 answers

**The replay list.** [`replay_files.txt`](../../experiments/results/d25-02-recovery-export/replay_files.txt) has 59 files (46,085,283 bytes):

- the manifest;
- its 41 deposits;
- four receipts: Dec 23 noon `replay.json`, Dec 24 noon `extra.json`, Dec 16 noon `proof-audit.jsonl` and `proof-checks.json`;
- the companion CSV;
- the 12-file checker closure.

**Export it:**

```sh
dst=$(mktemp -d)
git archive --format=tar HEAD -- $(cat experiments/results/d25-02-recovery-export/replay_files.txt) | tar -x -C "$dst"
find "$dst" -type f | wc -l          # 59
```

**Full replay.** This is the noon review's [`replay_all.py`](../../experiments/results/cnf-opus-dec25-noon-review/replay_all.py). It builds the same export itself through the C25-08 runner, then checks every entry with its own checker. It took about 13 minutes here (Python 3.15.1), and its `checked.json` was identical.

```sh
out=$(mktemp -d)
python3 -B - "$out" < experiments/results/cnf-opus-dec25-noon-review/replay_all.py
cmp "$out/checked.json" experiments/results/cnf-opus-dec25-noon-review/checked.json
```

**Expected result**, in [`checked.json`](../../experiments/results/cnf-opus-dec25-noon-review/checked.json):

- 312 checks, all with return code 0;
- SAT 169, UNSAT 143;
- 690 role references, none failed.

The noon review obtained the same normalized file on Python 3.14.5 and 3.13.13. Only `isolated.json`'s Python version field differs between interpreters.

**Expected controls** (temporary copies):

| Control | Expected |
|---|---|
| UNSAT without its RUP proof; SAT without its model | `unavailable` |
| UNSAT certificate given as a SAT model | `not accepted` |
| SAT model with another SAT cnf (00051); timeout certificate with an UNSAT cnf | `not accepted` |
| Manifest copy with the cnf roles of 00003 and 00051 swapped | exactly those two fail: `not the source`, `hashes differ` |

**What "isolated" means here.** The replay shows that the 59 files *suffice*. It does not certify process isolation. The C25-08 access check is a string-prefix test. It allows the whole shared temporary directory and does not see checker child processes, interpreter startup, metadata calls or inherited descriptors. See [D25-05](2026-12-25-D25-05-access-boundaries.md). In reruns with a hook in each child, the four example checkers read only their checker files, their `verifier/` closure and the run files.

## 3. Recovery: what to keep

**The recovery list.** [`recovery_files.txt`](../../experiments/results/d25-02-recovery-export/recovery_files.txt) has 103 files (60,826,374 bytes):

| Part | Files |
|---|---:|
| The replay list | 59 |
| The four I22-05 deposits outside it: D21-05 `objects.tar.gz`, G22-11 `bundles.tar.gz`, G22-01 `focus-sources.tar.gz`, and the Dec 17 02807 v7k23 model | 4 |
| Files the archive comparison reads | 9 |
| Files only the noon timing reconciliation reads | 26 |
| Export scripts | 5 |

Each file is pinned by size, sha256 and git blob in [`recovery_export.json`](../../experiments/results/d25-02-recovery-export/recovery_export.json) ([D25-02](2026-12-25-D25-02-recovery-export.md)).

```sh
dst=$(mktemp -d)
git archive --format=tar HEAD -- $(cat experiments/results/d25-02-recovery-export/recovery_files.txt) | tar -x -C "$dst"
find "$dst" -type f | wc -l          # 103
```

**Keep the Git history too.** The noon audit's timing part runs `git show` on nine historical revisions of the eight timing logs and of `claude_t19_15_23.py`. All nine are ancestors of HEAD, with bytes equal to HEAD. A copy holding the files alone reproduces the archive comparison. It needs the object store to rerun the timing reconciliation: D25-02 checked this with `GIT_DIR` set to the repository's object store.

**Reproduce the recovery evidence:**

```sh
python3 -m experiments.claude_d25_01_backup_coverage   # writes coverage.json, 19bdcc5e…
python3 -m experiments.claude_d25_02_recovery_export   # lists, reproduction and restore test
python3 -m experiments.claude_d25_03_surviving_sets    # the four originals that tolerate any single export omission
python3 -m experiments.claude_d25_04_y2018_loss        # the 200 answers behind the y2018 bundle
```

## 4. Tolerance of a missing file

Here an answer *survives* if, after any one file is omitted, a checked set still has all its bytes in the remaining files ([D25-01](2026-12-25-D25-01-backup-coverage.md)). This is a count by content. The replay of section 2 is a separate result.

| Files kept | Selected set survives every single omission | Any checked set | Worst single loss |
|---|---|---|---|
| Replay export (41 deposits) | 2 | 4 | 200 (K20-22 y2018 bundle) |
| Replay with D21-05 and G22-11 (43 deposits) | 204 | 207 | 37 |
| Archive (45 deposits) | 204 (116 SAT, 88 UNSAT) | 207 (117 SAT, 90 UNSAT) | 37 (Dec 16 paired-evidence) |

- **Where the gain comes from.** D21-05 adds 198 selected sets, plus 02156 through an alternative set. G22-11 adds 4. G22-01 and the 02807 model add none.
- **Keep the full archive for recovery.** The 43-deposit comparison assumes access to all checked receipts. The last two deposits protect two additional combinations of input and missing file. The 43-deposit comparison has 118 such losses and the full archive has 116. The count of distinct vulnerable inputs stays at 105.
- **Complete D21-05 check.** The afternoon review replayed 199 answers from D21-05 alone, including the alternative model for 02156. Only 02780 lacked an answer after the simulated omission. The original bundle is still present.
- **Single points of loss in the archive.** 02780's cnf and certificate exist only in the y2018 bundle. The paired-evidence file alone holds 37 SAT answers, and the G22-04 file alone holds 29 UNSAT answers.
- **Restore test.** With the y2018 bundle deleted from a temporary recovery copy, D25-02 restored 00003 (SAT) and 00054 (UNSAT) from D21-05, and D25-04 restored 00051, 00134 and 02156 (by its alternative set). The unchanged checkers accepted all five.
- **Missing-role controls.** 02780 is unavailable. A D21-05 copy with an altered cnf is refused by the digest check, and the checker rejects it.
- **Answers that survive in the export alone.** 02894 and 4779d39ea2f2b052 survive by copies of the selected set. 992c071e… and a2e7b373… survive only through a different certificate. All were replayed from the surviving copy ([D25-03](2026-12-25-D25-03-surviving-sets.md)).

## 5. Timing limits per original

The timing records are historical and unchanged. A replayed or restored answer establishes the answer only.

- **Timed originals:** 215 (123 SAT, 92 UNSAT). 199 rest on pooled K20-22 readings, and 16 on serial readings ([U24-08](../../experiments/results/u24-08-archive-table/archive_table.json)).
- **Qualifying positions:** 282 in all. 252 are supported by a verified set of the same run, producer tag and input. The other 30 (25 T19-23 and 5 K20-20 clean exits) have no supported set. No supported position records a clean exit ([C25-05](2026-12-25-C25-05-timing-inputs.md)).
- **Selected sets and timing ([D25-06](2026-12-25-D25-06-timing-overlap.md)).** Every timed original has a supported position whose set equals its selected set. Six positions have a different own set: four K20-21 repeats and two S19-02 calls on 02583. Their timing stays with their own call.
- **Pooled checker cost** is not attributed to individual calls.
- **Receipt identity.** The selected receipt names a qualifying call for 213 of the 215 timed inputs. For 02582 and 02830, only separate runs with identical evidence qualify. Use the timing records for the qualifying runs.
- **Outside the 312:**
  - **The 22 unchecked X251 misses** have no manifest entry and no deposited bytes ([D25-07](2026-12-25-D25-07-unverified-cases.md)).
  - **AS9** lists twelve inputs. Ten account for 60 certified calls. The other two account for twelve timeouts. Neither the full nor the canonical digests locate an input in the 45 deposits. None of the twelve gets replay credit.

## 6. File digests

| File | sha256 |
|---|---|
| `experiments/results/c25-07-portable-manifest/manifest.json` | `7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a` |
| `experiments/results/c25-07-portable-manifest/manifest.csv` | `0c571747767509f95491854e6c3ada3c4561b39abf62dffcf26fc087a8527177` |
| `experiments/results/a25-01-auditable-table/archive_table_links.csv` | `ffab545cd776c8b4092647b18e73c60c876c79c0b040909d0dd7ecf592eb0396` |
| `experiments/results/c25-08-isolated-manifest/isolated.json` | `2d268e3676971ab9d40a39af2f5c051bec9fd3c8153b25d81c57e8f037e16ed2` |
| `experiments/results/cnf-opus-dec25-noon-review/replay_all.py` | `cef9a80637b95da5242a91fb4c737c7ec065406fb5c7fd5af25bea0c900cd38d` |
| `experiments/results/cnf-opus-dec25-noon-review/checked.json` | `45e4cb9e620dde4fdbc9f3b60f092073be8e1861d8b7e00010adfa9161d8161d` |
| `experiments/results/cnf-opus-dec25-noon-review/audit.json` | `3c69b56987d6d06e09f78f964cf07d5df451bce4a6eb7ca17a836db920ac2e88` |
| `experiments/results/d25-02-recovery-export/replay_files.txt` | `d8afe0f705260adda3147aa60aa35198b822721f713b7ebea309f3b9b9907c81` |
| `experiments/results/d25-02-recovery-export/recovery_files.txt` | `334c94622b0d33a129aba92c97b2e6d2bf3480b43284833e25737174b5d5913d` |
| `experiments/results/d25-02-recovery-export/recovery_export.json` | `2dd9117769c0ff8985ebcb04762ea13eaf67dbdd35b30098c6db64cbf27ffb44` |
| `experiments/results/d25-01-backup-coverage/coverage.json` | `19bdcc5e663388e788b9ca38433b0242e1aed45385308df92a6c7eab07aa8de1` |
| `experiments/results/d25-03-surviving-sets/surviving.json` | `c200cbfe6c108947935db34014b17b99aeacd1e2c9552d98cd30e7da27ffd2e1` |
| `experiments/results/d25-04-y2018-loss/y2018_loss.json` | `8bade0b299e9d3ffa7e420fa85d1e0c7cf4bc6fb30bb947452c1e64172d33d67` |
| `experiments/results/d25-05-access-boundaries/boundaries.json` | `513baa744e42d20e6bf7457d4a88171ac0f36fa96054ffdd7901056b63b0208f` |
| `experiments/results/d25-06-timing-overlap/overlap.json` | `df084e4555c289ac6801a66978bf80f7006fc049076b98d3251a4942ebe9d313` |
| `experiments/results/d25-07-unverified-cases/unverified_cases.json` | `2f47a44bc23f22c8bd48a085380c36588fcde44c8bfc33e4174fa06700579e06` |
| `experiments/results/u24-08-archive-table/archive_table.json` | `f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4` |

## 7. Checks of this guide

`python3 -m experiments.claude_d25_08_guide_check` writes `experiments/results/d25-08-guide-check/guide_check.json`. It checks:

- **Links:** every relative link in this file resolves to a tracked file.
- **Digests:** every digest in section 6 equals the file's sha256.
- **List sizes:** the two lists hold 59 and 103 tracked files, with the stated byte totals.
- **Export commands:** the two `git archive … | tar -x` commands above, run as written, produce 59 and 103 files with those byte totals.
- **Controls:** the expected controls of section 2 equal those recorded in `checked.json`.
- **Counts:** the counts quoted in sections 2, 4 and 5 equal those in the linked outputs.

The full replay and the recovery scripts are not rerun by the guide check. Each has its own reproduction command, and each output above is pinned by digest.
