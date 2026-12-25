# C25-07 — Portable manifest of checked evidence for the 312 originals

Task (todo.md C25-07): combine the companion lookup with the replay receipts in a separate manifest for the 312 originals. For each, identify an existing accepted complete set, including role digests, deposited paths, verifier and source record. Copy no witness payloads and change no historical table.

Script: `experiments/claude_c25_07_portable_manifest.py`, base `5e3d94315`. Outputs, each identical on rerun:

- `experiments/results/c25-07-portable-manifest/manifest.json` (sha256 `7675497a…`): one entry per original;
- `experiments/results/c25-07-portable-manifest/manifest.csv` (sha256 `0c571747…`): one row per original and role.

All inputs are pinned by full sha256. The manifest holds only digests, paths and record pointers: no payload is copied, and nothing is run. The historical tables (U24-08, A25-01, I22-05 and the receipts) are only read.

## What each entry holds

| Field | Content |
|---|---|
| `id`, `source`, `verdict`, `timed`, `timeout_only` | from U24-08. The source is the full input digest |
| `companion` | A25-01 `archive_table_links.csv` and the line of this original's row. The row's id, verdict and timing must agree (asserted) |
| `set.receipt` | the record that accepted the set: file and JSON path or line, run, call, the recorded timeout flag where kept, and the checker invocation |
| `set.verifier` | the tracked checker file |
| `set.roles` | for each role the checker reads: `sha256`, `deposit` (repository path), `member`, `stored_gzip`, `stored_sha256`, whether I22-05 lists the member, and `other_locations` with identical bytes among the 45 files. A certificate naming an external proof also gives the proof's `file_name_for_checker` |
| `other_accepted_sets` | the number of further distinct role sets accepted by the same replay |

**How the set is chosen.** For each original, the first that applies:

1. the Dec 23 noon replay record (`replay.json $.records[<source>]`), for 258 originals;
2. the Dec 16 noon bare proof (`proof-audit.jsonl` line, with its `proof-checks.json` record), for 12;
3. the first accepted `extra.json` record of the Dec 24 noon replay, for 42.

Each role's location is the one the replay actually read, re-derived with B25-03's `follow()`, which reproduces both receipts byte for byte.

**Checks (asserted):**

- The receipt's hashes equal the set.
- Each role's stored bytes, re-read from the deposit and gunzipped where stored gzip, hash to the role digest.
- The set has exactly the roles its checker reads.
- For each certificate, an external proof is present if and only if the certificate names one.
- Every verifier file exists.

## Result

| | Count |
|---|---:|
| Originals | **312** (169 SAT, 143 UNSAT; 215 timed; timeout-only 02498, 02902) |
| Sets from the Dec 23 noon replay / Dec 16 bare proofs / Dec 24 extra | 258 / 12 / 42 |
| Checkers | `verify_model.py` 169, `verify_certificate_v11.py` 102, `verify_certificate_v13.py` 29, Dec 16 `check_saved.py` 12 |
| Roles | 690: cnf 312, model.json 169, cert.json 131, rup 78 (12 bare proofs and 66 external proofs) |
| Deposit files used | 41 of I22-05's 45 |
| Roles at members I22-05 does not list | 10 (the five Dec 14 SAT originals of C25-01: cnf and model each) |
| Roles with identical bytes at another location | 544 |
| Originals with a further distinct accepted set in the replay | 4 (02582 and three `adder_chain__ripple_10` originals) |

**Examples:**

- **00003 (SAT, pooled timing):** receipt `replay.json $.records['0ee8d340…']`, run K20-22. cnf and model are in E21-01 `k20-22-y2018.tar.gz`, with identical copies in D21-05.
- **02582 (UNSAT):** receipt `replay.json`, call `02582__v7k23t`. cert.json `2d34805d…` is in D21-01 `objects.tar.gz`, and the cnf is at `source-witnesses.tar.gz!02582.cnf`. The Dec 14 certificate `1798322b…` (C25-01) is the one further accepted set.
- **02498 (UNSAT, timeout-only):** receipt `replay.json`, call `02498__v7k23`, `recorded_timeout: true`. Both roles are in G22-02 `leftovers.tar.gz`.
- **random3__200_1 (UNSAT, bare proof):** receipt `proof-audit.jsonl` line 7. Checker `check_saved.py`. The roles are the loose `.cnf` and the gzip-stored `.rup.gz`.

## Limits

- One set per original is named. Further sets are counted, not listed. The timed and alternate sets are in A25-06 and B25-01.
- A role's `deposit` is where the accepted replay read it. `other_locations` lists identical bytes elsewhere, but nothing was checked at those locations.
- The manifest describes checks that exist. C25-08 tests it from an isolated checkout.

Reproduce from the repository root: `python3 -m experiments.claude_c25_07_portable_manifest` (about 20 s).
