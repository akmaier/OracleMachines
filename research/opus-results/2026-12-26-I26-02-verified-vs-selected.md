# I26-02 — Verified positions and selected-file matches, kept apart

Task (todo.md I26-02): join E25-05 and the December 23 evening verified records to the C25-07 roles. Reconcile the 252 and 246 denominators by digest, verdict and clock. Report distinct inputs and repeated positions separately. Check a changed witness on the correct input and a different proof under the same certificate.

**Module and base.** [`experiments/claude_i26_02_verified_vs_selected.py`](../../experiments/claude_i26_02_verified_vs_selected.py) (`7889e5b0…`), base `2be4c0e5c`. It runs in about 1 s, and two runs gave byte-identical outputs. The verifiers print their own CPU time, so it is left out of `controls.json`. This result was derived independently, then compared with the morning review audit's 252 / 246 / 213; they agree.

**Inputs**, each pinned by full sha256:

| Input | sha256 | Used for |
|---|---|---|
| E25-05 `positions.csv` | `44a78233…` | the 282 under-budget positions on checked originals and their verified-record index |
| Dec 23 evening `audit.json` | `a39a3f24…` | the 252 verified records: run, call, label, verifier, role digests |
| C25-07 `manifest.json` | `7675497a…` | the selected set (roles and their digests) of each of the 312 |
| F25-08 `companion.csv` | `1f4c2073…` | the selected receipt (run, call) and position |
| I26-01 `positions.csv` | `fdb35a9c…` | the printed clock and checker of each position |
| U24-08 `archive_table.json` | `f3596690…` | id and verdict |
| H26-05 `originals.csv` | `77527229…` | comparison only |
| Dec 23 noon `replay.py` | `5649af17…` | imported unchanged, for `payload()` (reads a stored file) |
| `verify_model.py` | `cbd3f75d…` | controls |
| `verify_certificate_v11.py` | `ad4b7c15…` | controls |

## The join

For each of the 282 positions:

- E25-05's 282 positions are exactly I26-01's `fit` positions on checked originals (asserted).
- The printed clock and checker in I26-01 equal E25-05's `final_cpu` and `checker_cpu` (Decimal).
- A verified record, if present, is the one E25-05 names. The record's run and call must equal the position's, its `cnf` digest the original's, and its label the archive verdict. Each of the 252 records is used exactly once.
- The record's role digests (`cnf`, `model.json` or `cert.json`, and `rup` when the certificate names a proof) are compared with the C25-07 selected set, role by role, over the union of roles.

## The two denominators

| Relation | Positions (SAT / UNSAT) | Distinct inputs (SAT / UNSAT) | Repeated positions | E25-05 class |
|---|---:|---:|---:|---|
| **under budget on a checked original** | **282** (177 / 105) | **215** (123 / 92) | 67 | |
| ↳ no verified record | 30 (30 / 0) | 5 (5 / 0) | 25 | `unsupported` |
| ↳ **verified** | **252** (147 / 105) | **215** (123 / 92) | 37 | |
| ↳↳ different files from the selected set | 6 (2 / 4) | 3 (1 / 2) | 3 | `different_set` |
| ↳↳ **selected files** | **246** (145 / 101) | **215** (123 / 92) | 31 | |
| ↳↳↳ the selected receipt's own call | 213 (123 / 90) | 213 (123 / 90) | 0 | `exact` |
| ↳↳↳ another call, identical bytes | 33 (22 / 11) | 13 (8 / 5) | 20 | `same_run_tag` 18, `other_run_bytes` 15 |

**Both denominators give the same 215 originals.** Every timed original has at least one selected-file match. For each of them, the F25-08 selected position is a selected-file match, and its printed clock + checker equals the companion's value (asserted for all 215). The two denominators differ only in repeated positions: 37 for verified, 31 for selected files.

**The six positions with different files.** All three originals also have a selected-file match, so none of them leaves the 215.

| Original | Verdict | Position | Call | Role that differs | Clock + checker |
|---|---|---|---|---|---:|
| 02583 | SAT | S19-02 line 8 | `02583__v7k23` | `model.json` | 3.013 |
| 02583 | SAT | S19-02 line 9 | `02583__v7k23t` | `model.json` | 3.012 |
| 992c071e4b8fe218 | UNSAT | K20-21 `rows[6]` | `992c071e4b8fe218_1` | `cert.json` | 9.527 |
| 992c071e4b8fe218 | UNSAT | K20-21 `rows[9]` | `992c071e4b8fe218_2` | `cert.json` | 9.518 |
| a2e7b37318bada8d | UNSAT | K20-21 `rows[4]` | `a2e7b37318bada8d_1` | `cert.json` | 9.608 |
| a2e7b37318bada8d | UNSAT | K20-21 `rows[11]` | `a2e7b37318bada8d_2` | `cert.json` | 9.566 |

Each of these records was verified on the right input, with a different model or certificate from the selected one. In every case the input digest is the same; only the witness role differs.

**The 30 positions without a verified record** fall on five SAT originals with six each: 02583, 02807, 02871, 02895 and 02903. These are the five K20-20 rows and 25 T19-23 rows the Dec 23 audit lists as `no_reference`. All five originals have verified positions elsewhere.

## The labels in H26

- **H26-04's "matched 252"** counts verified positions.
- **H26-05's `matched` column sums to 246**: per original, it equals this module's selected-file count (asserted for all 215).
- **Serial originals with repeated positions:** 15 count as repeated under verified positions and 13 under selected files. The two that differ are 992c071e4b8fe218 and a2e7b37318bada8d: each has three verified positions but only one selected-file match. No pooled original has a repeated position under either count.

Per-original counts are in [`originals.csv`](../../experiments/results/i26-02-verified-vs-selected/originals.csv):

- verified, selected files, selected call, another call, different files, no record;
- repeated positions under both definitions;
- the selected position and its clock + checker;
- serial or pooled, and H26-05's `matched`.

## Controls on temporary copies

The stored files are read from their C25-07 deposits and rehashed against the role digests. The existing verifier is run on a temporary directory, as in Dec 23 noon `replay.py`. No repository file is changed.

| Case | Original | Verifier | Accepted | Equal to the selected set | Verifier output |
|---|---|---|:---:|:---:|---|
| SAT selected files | 02401 | `verify_model.py` | yes | yes | `verified=True` |
| **changed witness on the correct input**: variable 2 removed from `true` (it is the only true literal of a clause) | 02401 | `verify_model.py` | **no** | **no** (`model.json` differs) | `verified=False reason=clause 1 falsified` |
| UNSAT selected files (certificate + proof) | 00054 | `verify_certificate_v11.py` | yes | yes | `ACCEPT` |
| **different proof under the same certificate**: `rup` of 00134, `cert.json` unchanged | 00054 | `verify_certificate_v11.py` | **no** | **no** (`rup` differs) | `REJECT: lemma not RUP: [-1026, 69, 63]` |

- **The join does not test validity; it tests file identity.** A changed witness or proof on the right input is caught twice: the verifier rejects it, and its role digest no longer equals the selected set's. Nothing that fails either test is counted among the 246.
- **A still-valid changed witness.** The module also looked for a single flip that changes the 02401 model while keeping it valid. No such flip exists: every true variable is the only true literal of some clause. The six real "different files" positions above are the existing cases of a valid record with other files.

## Outputs

In `experiments/results/i26-02-verified-vs-selected/`:

| File | sha256 | Holds |
|---|---|---|
| [`positions.csv`](../../experiments/results/i26-02-verified-vs-selected/positions.csv) | `b64bb467…` | the 282 positions: digest, verdict, run and call, printed clock, checker and sum, E25-05 class, verified record, label, verifier, roles that differ, relation |
| [`originals.csv`](../../experiments/results/i26-02-verified-vs-selected/originals.csv) | `c4911030…` | the 215 originals with both counts and the repeated positions |
| [`controls.json`](../../experiments/results/i26-02-verified-vs-selected/controls.json) | `45d16a3c…` | the four verifier controls |
| [`reconcile.json`](../../experiments/results/i26-02-verified-vs-selected/reconcile.json) | `4175b013…` | totals, the six different-file positions, the crosswalk to E25-05 classes, file digests |

## Limits

- **Existing records only.** The 252 verified records are the Dec 23 evening replays. Only the controls ran a verifier, and nothing was solved, timed or generated.
- **Selected set.** "Selected files" means the C25-07 selected set. For the four originals where C25-07 lists another accepted set, the other set is not used as a reference here.

Reproduce from the repository root: `python3 -B -m experiments.claude_i26_02_verified_vs_selected`.
