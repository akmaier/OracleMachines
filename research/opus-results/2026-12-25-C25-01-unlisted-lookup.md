# C25-01 — Lookup table for the replay reads that I22-05 does not list

Task (todo.md C25-01): for the 14 unlisted paths and 11 digests in B25-03, supply a separate lookup table keyed by original digest, role and member path. Keep every alias. Verify every byte against the deposited container and reject a wrong member. Keep I22-05 unchanged.

Script: `experiments/claude_c25_01_unlisted_lookup.py`, base `9a92a6948`. Outputs, each identical on rerun:

- `experiments/results/c25-01-unlisted-lookup/lookup.json` (sha256 `e796462d…`): the table, the verification and the controls;
- `experiments/results/c25-01-unlisted-lookup/lookup.csv` (sha256 `e54eafe8…`): the same table as CSV.

I22-05 is not touched. The script asserts that its directory has no change since the base and pins `index.json` (`62615a63…`). No producer, solver or checker is run.

## The container

All 25 unlisted reads are members of one tracked file:

| File | sha256 | git blob at HEAD | Members |
|---|---|---|---:|
| `experiments/results/cnf-opus-dec14-review/source-witnesses.tar.gz` | `3557cdfe7bb5c4e2…` | `359c5555917b…` | 15 |

I22-05 lists only one of the 15 members: `02582.cnf`. The other 14 are the keys below. Members are plain, not gzipped.

## Lookup table (14 keys, 11 digests, 6 originals)

The key is (original digest, role, member path). "Reads" counts the Dec 24 noon replay reads of that key (`dec23` = the Dec 23 replay part, `extra` = the extra checks), taken from B25-03.

| Original | Original digest | Verdict | Role | Member | sha256 | Bytes | In-container aliases | Reads (part, checker) |
|---|---|---|---|---|---|---:|---|---|
| 02185 | `acfe09e167cb…` | SAT | cnf | `02185.cnf` | `acfe09e1…` | 11,845 | — | dec23 ×1, extra ×2 (`verify_model.py`) |
| 02185 | `acfe09e167cb…` | SAT | model.json | `02185__v7j.model.json` | `7f9b150e…` | 629 | `02185__v7k.model.json` | dec23, extra |
| 02185 | `acfe09e167cb…` | SAT | model.json | `02185__v7k.model.json` | `7f9b150e…` | 629 | `02185__v7j.model.json` | extra |
| 02387 | `a389b0c073cb…` | SAT | cnf | `02387.cnf` | `a389b0c0…` | 26,485 | — | dec23, extra |
| 02387 | `a389b0c073cb…` | SAT | model.json | `02387__v7k.model.json` | `b0c0a900…` | 2,149 | — | dec23, extra |
| 02389 | `02bea6096a9c…` | SAT | cnf | `02389.cnf` | `02bea609…` | 26,426 | — | dec23, extra |
| 02389 | `02bea6096a9c…` | SAT | model.json | `02389__v7k.model.json` | `9f9df52a…` | 2,150 | — | dec23, extra |
| 02403 | `5b8fd609ce6e…` | SAT | cnf | `02403.cnf` | `5b8fd609…` | 51,230 | — | dec23, extra |
| 02403 | `5b8fd609ce6e…` | SAT | model.json | `02403__v7k.model.json` | `700dfe17…` | 2,151 | — | dec23, extra |
| 02405 | `2aa35d7ee74c…` | SAT | cnf | `02405.cnf` | `2aa35d7e…` | 49,933 | — | dec23, extra |
| 02405 | `2aa35d7ee74c…` | SAT | model.json | `02405__v7k.model.json` | `7c0e0db6…` | 2,151 | — | dec23, extra |
| 02582 | `63d05239a2f3…` | UNSAT | cert.json | `02582__v7.cert.json` | `1798322b…` | 4,824,115 | `__v7j`, `__v7k` | extra (`verify_certificate_v4.py`) |
| 02582 | `63d05239a2f3…` | UNSAT | cert.json | `02582__v7j.cert.json` | `1798322b…` | 4,824,115 | `__v7`, `__v7k` | extra (v4) |
| 02582 | `63d05239a2f3…` | UNSAT | cert.json | `02582__v7k.cert.json` | `1798322b…` | 4,824,115 | `__v7`, `__v7j` | extra (v4) |

Full digests, the container digest and git blob, and every alias are in `lookup.json`. The 25 reads are 6 + 4 × 4 + 3. For 02582, the v4 checks pair these certificates with `02582.cnf`, which I22-05 does list.

**Aliases.**

- Five keys have aliases in the container: the two identical 02185 models and the three identical 02582 certificates. All are kept as separate keys.
- No key has a copy anywhere else among I22-05's 45 files, checked by content. None of the 11 digests appears in any I22-05 role. That is why losing the Dec 14 container removes these six originals' answers (B25-07).

## Verification

- **Every byte against the deposited container.** Each of the 14 members was read straight from the tracked container with `tarfile`, not through B25-03's reader. All 14 hash to their stated digest. The container matches its pinned sha256 and its git blob at HEAD.
- The table agrees with B25-03's 14 (original, role, member, digest) entries and 25 reads.

## Controls (in memory or in a temporary copy)

| Control | Expected | Result |
|---|---|---|
| **Wrong member.** Each key looked up at the next original's member of the same role, or for the 02582 certificates at `02582.cnf` | rejected by digest | 14 of 14 rejected |
| **Tampered copy.** A temporary copy of the container with `02387__v7k.model.json` changed (same length) | only that key rejected | 1 rejected (that member), 13 accepted |
| **Absent member.** Every key looked up in `d21-01-deposit/objects.tar.gz` | unavailable, not accepted | 14 of 14 unavailable |

The tracked container was byte-identical after the controls. The temporary copy was deleted.

## Limits

- The table locates and authenticates bytes. Acceptance rests on the recorded Dec 24 noon replay, which the morning review reran with the real checkers. No checker was run here.
- The single container remains a single point of loss for these six originals. This table adds a lookup, not a copy.

Reproduce from the repository root: `python3 -m experiments.claude_c25_01_unlisted_lookup`.
