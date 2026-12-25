# B25-03 — Deposits read by the full 312-original replay

Task (todo.md B25-03): follow the accepted December 24 noon replay for all 312 originals. Inventory every input, model, certificate and external-proof location it uses. Identify deposits missing from or additional to I22-05, and distinguish paths from identical bytes. Use tracked files only.

Script: `experiments/claude_b25_03_replay_inventory.py`, base `c1896f203`. Output: `experiments/results/b25-03-replay-inventory/inventory.json` (sha256 `76eed560…`, identical on rerun). The output has one row per original, listing every role read with its digest, file, member, classification and the other paths holding the same bytes.

## What was followed

The noon review's checker pass has three parts ([review](2026-12-24-noon-review.md), "What survives replay"):

| Part | Code | Checks | Originals |
|---|---|---:|---:|
| Dec 23 noon replay | `cnf-opus-dec23-noon-review/replay.py` `main()` | 258 | 258 |
| Dec 24 additional checks | `cnf-opus-dec24-noon-review/check_reviews.py` (9 Dec 14 trials, Dec 16 cold runs, 38 Dec 16 noon models) | 54 | 48 |
| Dec 16 noon proof checks | `cnf-opus-dec16-noon/check_saved.py` `check()` | 12 | 12 |
| all | | 324 | **312** (169 SAT, 143 UNSAT) |

Six originals are checked by both of the first two parts.

**Method:**

- The two replay scripts ran **unchanged** in this process, with two substitutions only:
  - Every read of a deposit was logged with its file, member and sha256. This covered the Dec 23 replay's `payload()` and `archive()`, which `check_reviews.py` shares through `runpy`.
  - Each checker call through `subprocess.run` returned the checker's success output instead of running the checker.
- All hash assertions inside `verify()` and `check_reviews.py` still ran on the bytes actually read.
- **Both printed outputs equal the committed `replay.json` and `extra.json` byte for byte.** So the same 312 records were followed, with the same bytes.
- For the proof part, the paths that `check()` opens were read, and their digests were asserted against `proof-audit.jsonl`. `proof-checks.json` records all 12 as positive, with the SAT control and the bare empty clause rejected.
- No checker, producer or solver was run. Acceptance rests on the pinned review outputs.

## Inventory

**714 role reads of 694 distinct digests, from 41 files.**

| File | Reads |
|---|---:|
| E21-01 `k20-22-y2018.tar.gz` | 450 |
| Dec 16 noon `paired-evidence.tar.gz` | 76 |
| G22-04 `k2013-objects.tar.gz` | 70 |
| Dec 14 `source-witnesses.tar.gz` | 29 |
| D21-01 `objects.tar.gz` | 24 |
| Dec 16 `ripple-replays.tar.gz` | 15 |
| E21-01 `k20-21.tar.gz` | 10 |
| G22-02 `leftovers.tar.gz` and `successes.tar.gz` | 4 + 4 |
| Dec 16 noon `proofs/` (12 cnf + 12 rup.gz) | 24 |
| seven loose Dec 17 evidence files | 7 |
| W44 `bubble_3_64.cnf` | 1 |

All 41 files are tracked, and every one is among I22-05's 45.

- The twelve proof checks use bare RUP proofs (cnf and rup roles, no certificate). This is why `random3__200_{1,2,5,6,7,11,15,20}` have no model or certificate role in B25-02.

## Comparison with I22-05

**Files.**

- **Additional files: none.** Every file the replay reads is one of the 45.
- **Missing files: none.** No read failed, and no required role is absent.
- **I22-05 files the replay never reads: 4.** Each was matched by content:

  | File | Digests | Read elsewhere by the replay (identical bytes) | Not read anywhere |
  |---|---:|---:|---:|
  | D21-05 `objects.tar.gz` | 448 | 447 | 1 (02156's alternate model, B25-01) |
  | G22-11 `bundles.tar.gz` | 11 | 8 | 3 |
  | G22-01 `focus-sources.tar.gz` | 4 | 2 | 2 |
  | Dec 17 `1eff9688…_v7k23.model.json.gz` | 1 | 0 | 1 (02807's alternate model, B25-01) |

  The replay reads D21-05's 447 shared digests from E21-01 `k20-22-y2018`. That is because the Dec 23 replay takes the **last** location I22-05 lists.

**Paths.**

- **689 reads are at a path I22-05 lists for that digest.** 306 originals use only such paths.
- **25 reads are at paths I22-05 does not list, for digests it does not reference.** They concern six originals and 11 distinct digests. All are members of the tracked Dec 14 container `source-witnesses.tar.gz`, which I22-05 lists for other members:

  | Original | Verdict | Roles read only from unlisted Dec 14 members | Parts |
  |---|---|---|---|
  | 02185 | SAT | `02185.cnf`, `02185__v7j.model.json`, `02185__v7k.model.json` (the two models have identical bytes, `7f9b150e…`) | dec23, extra |
  | 02387 | SAT | `02387.cnf`, `02387__v7k.model.json` | dec23, extra |
  | 02389 | SAT | `02389.cnf`, `02389__v7k.model.json` | dec23, extra |
  | 02403 | SAT | `02403.cnf`, `02403__v7k.model.json` | dec23, extra |
  | 02405 | SAT | `02405.cnf`, `02405__v7k.model.json` | dec23, extra |
  | 02582 | UNSAT | `02582__v7.cert.json`, `__v7j`, `__v7k` (one certificate, `1798322b…`, under three names) | extra |

  02582's input (`02582.cnf`) is read at a path I22-05 lists. These six originals can be checked from the repository, but I22-05 does not index the bytes their replay used. The other five have no listed path at all for their input.

**Paths and identical bytes.**

- **Five digests are read under several paths in the same file:**
  - 02582's certificate under three member names;
  - 02185's model under two;
  - three Dec 16 cold-run inputs, each stored once per arm (`…v7j.cnf` and `…v7k23.cnf`) in `ripple-replays.tar.gz`.
- **545 of the 694 read digests have identical bytes at another path in the 45**, mostly the D21-05 / E21-01 duplicates.
- A copy at another path is not a separate answer: it holds the same bytes as the copy that was read.

## Limits

- Only tracked files and the review's own code paths were used. The checkers' verdicts come from the pinned outputs, and none was rerun here.
- "Missing" is judged against what this replay needs. I22-05 references that the replay does not use (for example, timed sets read from another path) are covered only by the unread-file table.
- The proof part follows `check()`'s file paths, not its execution, because the RUP check itself is a checker run.

Reproduce from the repository root: `python3 -m experiments.claude_b25_03_replay_inventory`.
