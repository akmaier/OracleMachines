# D25-01 — Which backups protect the portable export

Task (todo.md D25-01): reconcile the noon review's 41 versus 45 deposits, and its single-file losses of 200 versus 37. For each of the four excluded deposits, record the file size, its distinct digests, and which selected and alternative sets recover when it is included. Check the counts per original by verdict.

Script: `experiments/claude_d25_01_backup_coverage.py`, base `0deb74a3c`. Output: `experiments/results/d25-01-backup-coverage/coverage.json` (sha256 `19bdcc5e…`, identical on rerun; about 7 s per run).

How it works:

- **Content and set definitions.** Both come from the unchanged Dec 25 morning-review module. Its stdout must equal its tracked `audit.json`, which is pinned. "Any checked set" is that module's `answers`: replay, timed and alternate sets. "Selected" is the one set per original in C25-07.
- **Survival.** An original survives a file list if, after any one file is omitted, some accepted set still has all of its digests somewhere in the remaining files.
- **Re-reading the excluded deposits.** Each of the four is read again, and its digests must equal the module's.
- **What was not done.** No producer, solver or checker was run, and no deposit was written. The controls used temporary copies.

## Reproducing the noon counts

| Files | Selected set survives every single omission | Any checked set | Worst single loss |
|---|---|---|---|
| Export (41) | 2 (1 SAT, 1 UNSAT): 02894, 4779d39ea2f2b052 | 4 (1 SAT, 3 UNSAT): adds 992c071e4b8fe218, a2e7b37318bada8d | 200, K20-22 y2018 bundle |
| Archive (45) | 204 (116 SAT, 88 UNSAT) | 207 (117 SAT, 90 UNSAT): adds 02156, 992c071e4b8fe218, a2e7b37318bada8d | 37, Dec 16 paired-evidence |

All eight counts, and the noon review's per-file loss table for both lists, are asserted equal to `cnf-opus-dec25-noon-review/audit.json`.

## The four excluded deposits

| Deposit | Bytes | sha256 / git blob | Members | Distinct digests | Read by checked / selected sets | Digests not in the export | Survivors gained with the export (selected / any) |
|---|---:|---|---:|---:|---:|---:|---|
| D21-05 `d21-05-y2018-deposit/objects.tar.gz` | 6,633,467 | `6cb69c18…` / `35256f344` | 448 | 448 | 448 / 447 | 1 (02156's alternative model) | **198** (114 SAT, 84 UNSAT) / **199** (+02156) |
| G22-11 `g22-11-aj5-replication/bundles.tar.gz` | 1,047,849 | `76123bed…` / `10da5b98c` | 11 | 11 | 8 / 8 | 3 (none read by a checked set) | **4** (1 SAT, 3 UNSAT) / 4 |
| G22-01 `g22-01-aj5-witnesses/focus-sources.tar.gz` | 2,320,887 | `337a4a3b…` / `370c23f1c` | 4 | 4 | 2 / 2 | 2 (none read by a checked set) | 0 / 0 |
| Dec 17 `…1eff9688…_v7k23.model.json.gz` (02807) | 76,445 | `28c0b11e…` / `155a40551` | 1 (loose) | 1 | 1 / 0 | 1 (02807's alternative model) | 0 / 0 |
| **Total** | **10,078,648** | | | | | | **202 / 203** |

**D21-05.** It holds a second copy of almost everything the K20-22 y2018 bundle alone holds in the export.

- It restores 198 of the 200 originals that the y2018 bundle's omission removes.
- **02156:** the selected model exists only in y2018, but D21-05 holds a different, already checked model for the same cnf. The original survives only through that alternative set.
- **02780 (UNSAT):** D21-05 has no copy of its cnf or certificate. It remains lost if y2018 is lost, even in the full archive.

**G22-11.** It gains random3__164_15, random3__200_22 and random3__200_24, the three independent bare-proof pairs of C25-04. It also gains random3__200_0 (SAT), whose roles the export holds only in paired-evidence. That one original is the difference between the export's 38 and the archive's 37 for paired-evidence.

**G22-01.** It holds second copies of the cnfs of random3__200_12 and random3__200_2. Their proofs (`.rup.gz`) remain single files, so no original gains.

**The 02807 model.** It is the v7k23 model of an alternative set. 02807's cnf (`…1eff9688….cnf.gz`) is still single, so 02807 does not gain.

## Reconciliation

- **Per file:** 2 + 198 (D21-05) + 4 (G22-11) = **204** selected; 4 + 199 + 4 = **207** any checked.
- **Gains are additive.** No original needs two of the excluded files. All 16 combinations are counted in the output:

  | Files added to the export | Selected | Any | Worst single loss |
  |---|---|---|---|
  | none, G22-01, Dec 17 model | 2 | 4 | 200 |
  | G22-11 (± G22-01, Dec 17 model) | 6 | 8 | 200 |
  | D21-05 (± G22-01, Dec 17 model) | 200 (115 SAT, 85 UNSAT) | 203 | 38 |
  | D21-05 + G22-11 (± the other two) | 204 (116 / 88) | 207 (117 / 90) | 37 |

- **200 versus 37.** The export's worst loss is the y2018 bundle: 200 originals (115 SAT, 85 UNSAT), the same for selected and any checked sets. In the archive the same omission costs 2 selected sets (02156, 02780) or 1 original under any checked set (02780). The worst loss then moves to paired-evidence: 37 in the archive against 38 in the export, the difference being random3__200_0.
- **Other files whose loss shrinks with the archive.** Both loose files have backups for `random3__164_15`, `random3__200_22` and `random3__200_24`. For `random3__200_2`, only the input gains a backup. Losing its proof still removes the answer. Losing the 02807 v7k25 model removes the selected set in both collections, but another model survives in the full archive.

## Controls (temporary copies only)

For each excluded deposit that adds a survivor, the script rewrote a temporary copy with one needed member altered (one byte appended). It then recounted with the copy in place of the original:

| Copy | Altered digest | Originals lost | Others |
|---|---|---|---|
| D21-05 | `0103b69f…` | 02737 | unchanged |
| G22-11 | `42e9833b…` | random3__200_22 | unchanged |

Each lost original reads the altered digest. G22-01 and the Dec 17 model add no survivor, so they have no such control. Instead, their zero gain is explained by the single roles above.

## Limits

- Survival here means that bytes are available by content. No checker was run per omission. The checked sets were accepted by earlier replays: Dec 23 and 24 noon, and the Dec 25 noon full replay of the selected sets.
- The 45-file universe is the I22-05 index's. Bytes outside it are not counted as backups.
- Timing is unaffected. This counts answers only.

Reproduce from the repository root: `python3 -m experiments.claude_d25_01_backup_coverage`.
