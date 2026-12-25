# B25-07 — Single-file omissions across all 312 checked originals

Task (todo.md B25-07): using B25-03 and the accepted replay records, compare the consequences of single-file omissions across the 312 checked originals. Tabulate separately the loss of a particular replay, the loss of all checked answers, and lost timed sets. Report unresolved roles. Leave all files intact.

Script: `experiments/claude_b25_07_wider_omissions.py`, base `8cf18dbae`. Output: `experiments/results/b25-07-wider-omissions/omissions.json` (sha256 `fec6cbe2…`, identical on rerun). The output has the effect of every omission and, for each affected original, the files whose loss affects it.

## Method

**Checked answer sets.** A set is a role → digest map whose check is recorded as accepted. There are 326 distinct sets:

| Kind | Distinct sets | Source |
|---|---:|---|
| replay | 316 | the 324 checks of the Dec 24 noon replay, re-derived by B25-03's `follow()`. This is an unchanged import, which again reproduces `replay.json` and `extra.json` byte for byte |
| timed | 220 | the Dec 23 evening audit's 252 verified records, i.e. A25-06's timed sets |
| alternate | 6 | the early review's checked alternates (B25-01) |

The kinds overlap: a timed set is usually also the replayed set.

**Locations.**

- Every one of I22-05's 45 files was read by content, using B25-03's `bodies_of()`.
- A set survives the loss of file F when every role's bytes are held by some other file.
- Before any omission, all 326 sets can be assembled.

**Omissions.** Each of the 45 files was omitted in turn, in memory only; no file was opened for writing, moved or deleted. For each original, four losses were counted separately:

- **a particular replay:** at least one of its replay checks can no longer be assembled;
- **every replay:** none of its replay checks can be assembled;
- **every checked answer:** no checked set of any kind can be assembled;
- **every timed set:** for the 215 timed originals, none of its timed sets can be assembled.

**Cross-checks (asserted):**

- The timed losses equal A25-07 for all 45 files.
- For the timed originals, the answer losses equal the early review's 14.

## Result

**Across all 45 separate omissions, 105 originals lose every checked answer at least once (52 SAT, 53 UNSAT, 14 timed and 91 untimed). The largest loss from any one omission is 37.** Of the 45 files, 33 affect a replay or a timed set and 32 remove the last checked answer for at least one original.

| At risk under some single omission | Originals | SAT | UNSAT | Timed | Untimed |
|---|---:|---:|---:|---:|---:|
| a particular replay | 108 | 53 | 55 | 17 | 91 |
| every replay | 108 | 53 | 55 | 17 | 91 |
| **every checked answer** | **105** | **52** | **53** | **14** | **91** |
| every timed set (A25-07) | 17 | 9 | 8 | 17 | — |

- **Every untimed original at risk loses its answer outright.** All 91 have one checked answer set, or several held in the same file.
- **The gap between "every replay" and "every checked answer" is the six alternates.** Five originals have a replay or timed set lost by one omission while an alternate survives:
  - 02156, `992c071e…` and `a2e7b373…` keep an answer under every omission;
  - 02582 keeps one when D21-01 is lost, but not when the Dec 14 container is lost;
  - 02807 keeps one when its timed model file is lost, but not when its input file is lost.

  The first three account for the 108 − 105 difference. 02582 and 02807 are in all three counts.
- **"A particular replay" equals "every replay" at the original level.** Only in the D21-01 row do they differ (13 vs 12): losing D21-01 removes 02582's Dec 23 replay, while its Dec 14 replays survive.
- For 94 originals only one omission removes all answers. For 11 originals either the input file or a separate witness file is critical. Nine have two loose files. For 02401 and 02798 the input is loose and D21-01 holds the witness.

## By file (files with an effect)

| Omitted file | A particular replay | Every replay | Every checked answer (SAT / UNSAT) | Every timed set |
|---|---:|---:|---|---:|
| Dec 16 noon `paired-evidence.tar.gz` | 37 | 37 | **37** (37 / 0) | 0 |
| G22-04 `k2013-objects.tar.gz` | 29 | 29 | **29** (0 / 29) | 0 |
| D21-01 `objects.tar.gz` | 13 | 12 | **12** (5 / 7) | 10 |
| Dec 14 `source-witnesses.tar.gz` | 6 | 6 | **6** (5 / 1) | 1 |
| Dec 16 `ripple-replays.tar.gz` | 4 | 4 | **4** (2 / 2) | 0 |
| E21-01 `k20-21.tar.gz` | 3 | 3 | **1** (1 / 0) | 3 |
| E21-01 `k20-22-y2018.tar.gz` | 2 | 2 | **1** (0 / 1) | 2 |
| G22-02 `leftovers.tar.gz` | 2 | 2 | **2** (0 / 2) | 0 |
| G22-02 `successes.tar.gz` | 1 | 1 | **1** (0 / 1) | 0 |
| W44 `bubble_3_64.cnf` | 1 | 1 | **1** (0 / 1) | 0 |
| 16 Dec 16 noon `proofs/` files (each a cnf or rup.gz of one original) | 1 each | 1 each | **1** each (UNSAT) | 0 |
| Dec 17 `13392f92….cnf.gz`, `…_v7k23.model.json.gz`, `99dd29fe….cnf.gz`, `1eff9688….cnf.gz` | 1 each | 1 each | **1** each (SAT) | 1 each |
| Dec 17 `1eff9688…_v7k25.model.json.gz` | 1 | 1 | **0** (02807's alternate survives) | 1 |
| Dec 17 `37c1e761….cnf.gz`, `…_v7k23.cert.json.gz` | 1 each | 1 each | **1** each (02870, UNSAT) | 0 |
| the other 12 files (D21-05, G22-01, G22-11, the rest of the Dec 16 noon proofs, …) | 0 | 0 | 0 | 0 |

**The answer losses are concentrated outside the timed panel:**

- Dec 16 noon `paired-evidence.tar.gz` holds the only checked answer for 37 SAT `random3` originals.
- G22-04's K20-13 bundle holds the only checked answer for 29 UNSAT originals, including the five short names of B25-04.
- Of the twelve bare RUP cases, three survive every single omission. Both input and proof have other copies for `random3__164_15`, `random3__200_22` and `random3__200_24`. Two more (`random3__200_2` and `random3__200_12`) have a second input copy but depend on one proof file each. The remaining seven lose their evidence if either file disappears.

## Unresolved roles

- **Roles whose bytes are in none of the 45 files: 0.**
- **Roles read at paths and digests that I22-05 does not list: 14 paths, 11 digests, 6 originals** (02185, 02387, 02389, 02403, 02405 and 02582; see B25-03). All are members of the Dec 14 container, so losing that file removes them. The omission table above includes them by content.

## Limits

- Only single omissions were tested. A set counts as surviving when its bytes remain somewhere among the 44 other files. That describes availability, not a new check: acceptance rests on the recorded replays.
- Checked sets are those with an accepted record (replay, timed or alternate). Other references in I22-05 without a recorded check were not counted.

Reproduce from the repository root: `python3 -m experiments.claude_b25_07_wider_omissions`.
