# C25-02 — The 80 digests with several paths inside a single deposit

Task (todo.md C25-02): independently identify the 80 digests that have several paths in a single deposit. Tabulate them by deposit and role, including the three aliases of the 02582 certificate. Test a genuine second deposit as a control.

Script: `experiments/claude_c25_02_within_deposit_duplicates.py`, base `edcab3eb2`. Output: `experiments/results/c25-02-within-deposit-duplicates/duplicates.json` (sha256 `68ab490e…`, identical on rerun). No producer, solver or checker is run, and no deposit is opened for writing.

## Method

- **Bytes.** Every member of I22-05's 45 deposit files is read with the script's own `tarfile` reader. Gzip members are decompressed, as the checkers read them, and then hashed. This shares no code with the morning review's audit or with B25-03.
- **Replay digests.** These are the 694 digests of the 714 reads of the Dec 24 noon replay, taken from B25-03, which also gives each read's role, original and member.
- **Classification.** A replay digest is a *within-deposit duplicate* when every copy is in one file and that file holds it at two or more member paths.

The independent result equals the morning review's list exactly (asserted):

| Replay digests | Count |
|---|---:|
| all | 694 |
| at several paths | 545 |
| in several deposits | 465 |
| **at several paths in one deposit only** | **80** |

## By deposit and role

The 80 digests have 161 member paths across 43 originals.

| Deposit | Role | Verdict | Digests | Paths each | Member names | Paths the replay reads |
|---|---|---|---:|---:|---|---|
| Dec 16 noon `paired-evidence.tar.gz` | cnf | SAT | 37 | 2 | `sN__v7k22.cnf`, `sN__v7k23.cnf` | `__v7k22` only |
| Dec 16 noon `paired-evidence.tar.gz` | model.json | SAT | 37 | 2 | `sN__v7k22.model.json`, `sN__v7k23.model.json` | `__v7k22` only |
| Dec 16 `ripple-replays.tar.gz` | cnf | SAT | 2 | 2 | `<digest>v7j.cnf`, `<digest>v7k23.cnf` | both |
| Dec 16 `ripple-replays.tar.gz` | cnf | UNSAT | 1 | 2 | as above | both |
| Dec 16 `ripple-replays.tar.gz` | cnf | UNSAT | 1 | 2 | as above | `v7k23` only |
| Dec 14 `source-witnesses.tar.gz` | model.json | SAT | 1 (02185) | 2 | `02185__v7j`, `02185__v7k` | both |
| **Dec 14 `source-witnesses.tar.gz`** | **cert.json** | **UNSAT** | **1 (02582)** | **3** | **`02582__v7.cert.json`, `02582__v7j.cert.json`, `02582__v7k.cert.json`** | **all three** |

**Totals by deposit:** paired-evidence 74 (37 cnf + 37 model, the 37 SAT `random3` originals); ripple-replays 4 (the four `adder_chain__ripple_10` cnfs: SAT plain and renamed, UNSAT plain and renamed); Dec 14 container 2.

**Totals by role:** cnf 41, model.json 38, cert.json 1.

**The 02582 certificate.** It is one digest, `1798322b9684c3f8…` (4,824,115 bytes), at three arm names. Each name is read by one of the three `verify_certificate_v4.py` checks in the extra replay. These are three reads of the same bytes, not three distinct certificates. The certificate checked by `verify_certificate_v11.py` in the Dec 23 part is a different digest, `2d34805d…`, held in D21-01.

**Unread aliases.** 75 of the 161 paths are never read by the replay: the 74 `__v7k23` members in paired-evidence and the `v7j` copy of `adder_chain__ripple_10_unsat_renamed`.

**What the duplicates mean.** The paths carry different arm names (`v7k22`/`v7k23`, `v7`/`v7j`/`v7k`, `v7j`/`v7k23`) but hold identical bytes. A second path in the same file does not protect against losing that file. That is why B25-07 and the morning review count availability by deposit: losing paired-evidence still removes all 37 SAT answers.

## Controls

| Control | Expected | Result |
|---|---|---|
| **Genuine second deposit.** 02737's cnf (`0103b69f…`) is held by D21-05 `objects.tar.gz` and by E21-01 `k20-22-y2018.tar.gz` | classed as several deposits, not among the 80, and present after omitting either file | as expected |
| **Alias removed.** A temporary copy of `ripple-replays.tar.gz` without `37cfc1f4…v7j.cnf` | that digest leaves the list (79), with one path left; nothing added | as expected |
| **Alias bytes changed.** A temporary copy with that member's bytes changed | same as above, so the classification is by content, not by name | as expected |

The tracked `ripple-replays.tar.gz` was byte-identical after the controls, and the temporary directory was deleted.

## Limits

- The scope is the 694 replay digests. Other members of the 45 files with duplicate paths, which no replay reads, are not counted.
- Identical bytes at two arm names do not show that two arms produced them independently. The records that wrote the archives were not traced here.

Reproduce from the repository root: `python3 -m experiments.claude_c25_02_within_deposit_duplicates`.
