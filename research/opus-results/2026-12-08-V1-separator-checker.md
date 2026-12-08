# V1: repair the separator refutation checker

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V1.

* **Base revision:** `451d10d9`.
* **Replay command (~12 CPU min):** `python3 -m experiments.claude_v1_separator_checker`
* **Code:** [`experiments/claude_v1_separator_checker.py`](../../experiments/claude_v1_separator_checker.py).
  R1's route and its old `replay_refutation` in
  [`claude_r1_separator_clauses.py`](../../experiments/claude_r1_separator_clauses.py)
  are unchanged and are run side by side for comparison.
* **Output:** [`run.json`](../../experiments/results/claude-v1-separator-checker/run.json).

## The defect

R1's `replay_refutation` takes the cut from the **first row's** boundary keys
and counts coverage by projecting each row onto those keys. It never checks
that a later row has the same domain. The review's
[five-clause SAT source](../../experiments/results/cnf-opus-dec08-review/separator-counterexample.json)
`[[1], [2], [1, 3], [1, 4], [1, 2]]` gets two rows:

* `{1: F}`, which falsifies clause `(1)`;
* `{1: T, 2: F}`, which falsifies clause `(2)`. Variable 2 lies outside the
  declared cut.

Projected onto `{1}`, the two rows cover both values, so the old checker
accepts. The second row only refutes `x1 = T ∧ x2 = F`, so the assignment
`x1 = x2 = T` is never refuted.

The mutation panel found a **second unsound path** in the same checker. A
boundary value that is not a bool (for example the string `"false"`) never
equals `l > 0`. Every literal then looks falsified, and the value counts as
one more covered assignment. The old checker accepted this mutation on 9 of
12 authentic proofs.

## The new checker (`check`)

A certificate is accepted only if all of the following hold.

* **One declared domain.** `separator` is a non-empty list of distinct
  positive ints, all variables of the normalized source. Every row's
  boundary has **exactly** these keys.
* **Well-typed rows.**
  * Each row has exactly the keys of its kind.
  * Boundary keys are canonical decimal strings or ints.
  * Boundary values are real bools.
  * Clauses are lists of distinct non-zero ints.
* **Exact coverage.** There are 2^|S| rows with pairwise distinct
  assignments. Duplicates are rejected and row order is free.
* **A checked reason per row.**
  * A `separator_clause` row must name a source clause that lies on S and
    is falsified by the row.
  * A `component` row must name a non-empty variable set that is disjoint
    from S and closed over S. Its clauses plus the row's S-units must be
    refuted by z3.
* **The empty-clause certificate** must be exactly one row, and the source
  must contain the empty clause.

**Soundness.** Every total assignment agrees with exactly one row on S, and
that row names source clauses that this assignment falsifies.

## Results

### The forgery

| presentation | old checker | new checker |
|---|---|---|
| canonical | accepts | rejects: boundary domain differs from the declared separator |
| signed shuffle 612383 (certificate renamed) | accepts | rejects (same reason) |
| signed shuffle 1201 (certificate renamed) | accepts | rejects (same reason) |

### Mutations of authentic proofs

The mutations were applied to four authentic proofs, each canonically and
under both signed shuffles, giving 12 cases:

* `codex_unit_unsat`;
* `binary_cut_unsat`, a **real two-variable cut** with 4 rows;
* `two_k4_one_vertex_unsat`;
* the first R1 panel refutation.

**Every mutation is rejected by the new checker in all 12 cases.**
**Reordered rows are accepted in all 12.**

| mutation | old checker accepts | new checker's reason |
|---|---:|---|
| extra row (copy of row 0) | 12 / 12 | row count ≠ 2^\|S\| |
| missing row | 0 | row count ≠ 2^\|S\| |
| duplicate row (replaces the last) | 0 | duplicate boundary assignment |
| extra boundary variable, row 0 | 0 | boundary domain differs |
| **extra boundary variable, last row** (the forgery's pattern) | **12 / 12** | boundary domain differs |
| missing boundary variable | 0 | boundary domain differs |
| declared separator shrunk | 12 / 12 | boundary domain differs / row count |
| declared separator absent | 12 / 12 | no declared separator |
| **boundary value `"false"`** | **9 / 12** | ill-typed boundary entry |
| boundary value `0` / `1` | 12 / 12 | ill-typed boundary entry |
| unknown row kind | 7 / 12 | ill-typed row |
| extra key in a row | 12 / 12 | ill-typed row |
| separator-clause row with the empty clause | 0 | clause not in source |
| empty-clause certificate on a source without one | 0 | no empty clause in source |
| empty component | 0 | ill-typed component |
| component containing a separator variable | 0 | component overlaps the separator |
| one boundary value flipped | 0 | duplicate assignment / clause or component satisfied |

The two bold rows are unsound acceptances. The other old acceptances
(duplicate rows, ignored `separator` field, ints for bools, extra keys) are
malformed but not unsound in themselves.

### Authentic proofs

**60 / 60 refutations are accepted by both checkers.**

| source | refutations | kinds |
|---|---:|---|
| R1 witnesses × {canonical, 612383, 1201} | 12 | 5 separator-clause, 4 component, 3 empty-clause |
| R1's 184-input panel (B2 development, B4 holdout) | 21 | component |
| every F114 input decided UNSAT by `r1_separator` | 27 | 23 component, 4 separator-clause |

* An authentic empty-clause certificate for `[(1, 2), ()]` is accepted.

## Consequences for the unions

* **Verdicts.** Every union verdict was checked against the truth by
  `trial()`, so no reported verdict was wrong.
* **Certification.** No union certification used R1's `replay_refutation`.
  F77's saved RUP proofs, checked with F45's checker, cover R1's 27 UNSAT
  verdicts in F82, F87, F94, F108 and F115.
* **What the defect invalidates.** Only R1's own claim that its saved
  tables are standalone certificates. The 60 tables R1 produces on these
  panels all pass the repaired checker.
* **Comparisons.** The frozen R1 file is unchanged, so its hash in the
  freezes still holds.
