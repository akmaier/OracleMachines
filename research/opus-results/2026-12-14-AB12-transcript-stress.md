# AB12: verifier v7's transcript_modq kind shows no soundness failure: 0 accepted certificates on satisfiable CNFs across an exhaustive two-variable domain (1,081,200 checks, q = 2 / 3 / 4), 35 malformed-cell cases and 2,000 mutations of genuine certificates (composite q = 4 / 6 included); every acceptance was checked independently of the checker

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task AB12.

## Setup (`experiments/claude_ab12_transcript_stress.py`, base `e19c59e1`; verifier v7 as committed in X172, `a3b8e613…`)

**Soundness claim tested:** if `check_transcript_modq` accepts, the CNF has no model.

**Independent check:** every acceptance is checked by brute force over all assignments (part 1) or by V89 CDCL (parts 2 and 3). The checker's verdict is never used as ground truth.

**Emitter success is kept separate:** 46 genuine small certificates (X172's emitters on 6-vertex AA9 / X144 / X155 / X147-q5 / X161 instances, 8 each, plus one-hot Tseitin mod 4 and mod 6 on K4 built here, 3 each) are accepted 46 / 46, and their CNFs are UNSAT 46 / 46 by CDCL. They serve only as seeds for parts 2 and 3.

## 1. Exhaustive domain (all checked by brute force)

**Domain:**

* **CNFs:** every CNF over variables {1, 2} without tautologies (all 255 nonempty subsets of the 8 possible clauses).
* **Cells** (every cell configuration over those variables):
  * one-hot pairs of distinct-variable literals in both orders (q = 2);
  * bits cells on {1}, {2} and {1, 2} with every ordered pattern list of length q;
  * disjoint pairs bits{1} + bits{2} (q = 2);
  * **shared-interface pairs:** two bits cells both on variable 1 (q = 2).
* **Groups:** every group list. At q = 2, one and two groups; at q = 3 and 4, one group. All cited-cell subsets, coefficients, constants and multipliers 1 … q − 1. Each group cites all source clauses.

| q | groups | certificates checked | accepted (by cell type) | accepted on a satisfiable CNF |
|---|---|---|---|---|
| 2 | 1 | 57,120 | 2,400 (bits{1} 128, bits{2} 128, bits{1,2} 596, bits{1}+bits{2} 1,156, one-hot 392) | **0** |
| 2 | 2 | 620,160 | 20,000 (bits{1} 512, bits{2} 512, bits{1,2} 2,384, bits{1}+bits{2} 15,024, one-hot 1,568) | **0** |
| 3 | 1 | 110,160 | 8,544 (bits{1,2}) | **0** |
| 4 | 1 | 293,760 | 38,640 (bits{1,2}) | **0** |

* **Shared-interface pairs:** never accepted (cells must use disjoint variables).
* **Accepted proof types:** single-cell and two-cell transcripts with bits cells (all three supports) and one-hot cells, including composite q = 4 bit cells.
* **Total:** 1,081,200 checks in 36.9 s.

## 2. Malformed and edge cells (35 hand-made cases on genuine certificates)

**30 rejected with a stated reason:**

* repeated literal in a one-hot cell;
* one-hot cell on (v, −v);
* a one-hot pattern with two literals;
* one-hot declared as bits and bits declared as one-hot;
* bits pattern with a repeated variable or another variable set;
* duplicate bits pattern;
* a cell duplicated as a shared interface, and two cells overlapping in one variable;
* q = 4 certificate relabelled q = 2;
* q = 1, q = 65, q = True;
* float / string / bool coefficients, a bool literal, literal 0;
* all multipliers 0;
* cell index out of range, negative or repeated;
* no cells, no groups;
* missing patterns, missing clauses;
* clauses not a list;
* an empty cited clause;
* coefficient / cell length mismatch.

**One note on robustness:** `clauses` given as a non-list integer raises `TypeError` inside `check_transcript_modq`. `verify()` catches it and rejects ("malformed certificate"), so the verdict is still a rejection.

**5 accepted, all on CNFs that CDCL confirms UNSAT** (each is a valid transcript):

* the genuine composite q = 4 certificate;
* the same with every multiplier 2: weighted sum still 0 = 2 · Σc ≢ 0 mod 4;
* a multiplier plus 3·10^30;
* a multiplier minus 3;
* a constant shifted by q.

Multipliers and constants are read mod q by design.

## 3. Mutation fuzz (2,000, seed `ab12:fuzz`)

**Mutations:** one or two random mutations of a random genuine seed (CNF and certificate):

* clause deleted, weakened by an extra literal, or a literal flipped;
* multiplier / coefficient / constant changed;
* group dropped or duplicated;
* two cited cells swapped;
* two patterns of a cell swapped;
* an extra source clause cited.

**Results:**

* 1,713 rejected, 287 accepted, **287 / 287 accepted CNFs UNSAT by CDCL, 0 SAT**.
* Mutations that still pass are of two kinds:
  * equivalent rewrites: extra cited clauses, multipliers / constants changed by multiples of q, symmetric cell swaps on equal coefficients, duplicated groups whose contribution cancels mod q;
  * CNF weakening / deletion of clauses the transcript does not cite (the CNF stays UNSAT).

## Consequence

* **No soundness failure found in v7's transcript_modq kind.** That covers the exhaustive small domain (with composite q and shared interfaces), the malformed-cell catalogue and the mutation fuzz.
* **The 46 genuine small certificates (all accepted) count as emitter success only,** not as evidence of checker soundness.
* **Minor hardening for a later verifier version** (not needed for soundness): validate that `clauses` is a list before iterating, so the type error is reported by the checker itself rather than by `verify()`'s exception guard.

## Files

* Code: `experiments/claude_ab12_transcript_stress.py`
* Results: `experiments/results/ab12-transcript-stress/run.json` (`1be03999…`)
