# AA3: a blind matcher recovers exactly one transposition of two variable IDs per row, in all 228 runs, in ≤ 0.04 s; twin swaps are recovered up to the automorphism

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task AA3.

## Construction (`experiments/claude_aa3_row_transposition.py`)

* **Template.** Y9's interfaces, with rows widened by two distinct-role variables. Row j has role variables a_j, b_j, c_j, d_j and the row clauses (a ∨ b), (¬a ∨ ¬b), (¬a ∨ c), (¬a ∨ d).
  * a, b form a locally symmetric pair (the xor gadget).
  * c and d are twins, both implied by a. Swapping them is an automorphism of the whole formula.
* **Interfaces:**
  * `asym`: (a₀), (¬a_j ∨ a_{j+1}); SAT, with model a = 1, b = 0, c = d = 1 in every row;
  * `asym_un`: `asym` plus (¬a_{r−1}); UNSAT, refuted by the unit chain a₁ … a_{r−1}, then the empty clause.
* **Conditions on the same bases** (seed `aa3:variant:pair:r:s`; r = 4–24, three seeds):
  * **untouched:** the template's own IDs;
  * **transposed:** exactly one transposition of two variable IDs per row, for three pair kinds:
    * `distinct`: a_j ↔ c_j, distinct roles;
    * `xor`: a_j ↔ b_j, a locally symmetric pair whose symmetry c, d break;
    * `twin`: c_j ↔ d_j, a genuine automorphism.

    The generator's map support was checked to be exactly those 2 IDs per row (2r IDs) before anything else, on every base.
  * **shuffled:** the same transposition, then a random relabelling of all variables, random signs and a clause shuffle.
* **Blind matcher (no map):**
  * **rows from the clauses:** a variable pair carrying two complementary binary clauses, plus its two private neighbours;
  * **local matches:** each row's signed maps of the template roles onto it that send its four row clauses onto clauses;
  * **order:** rows are fixed along the interface path from the end row carrying the template's unit.
  * **Recorded:** local matches per row, decisions, and the first locally plausible match that failed at a shared interface.
  * **Checked:** the template witness (model, or unit-chain RUP refutation) is transported through the accepted map and checked against every clause of the presentation (`verify_certificate.check_rup` for UNSAT).
  * Each run is stopped at 10 s CPU.
* **Run:**
  * **command:** `python3 -m experiments.claude_aa3_row_transposition`;
  * **base:** `761aec98`.
* **Results files:**
  * `run.jsonl` sha256 `81703c87…dfd9`;
  * `run.json` sha256 `28cf3473…4090`.

## Result: 228 / 228 witnesses verified; map support checked on every base; max 0.04 s CPU

| variant | pair | transposed: verified / exact recovery / recovery up to automorphism | shuffled: verified / max decisions / first interface failures seen |
|---|---|---|---|
| asym | distinct | 18 / **18** / 18 | 18 / 291 / 18 |
| asym | xor | 18 / **18** / 18 | 18 / 329 / 16 |
| asym | twin | 18 / **0** / **18** | 18 / 335 / 17 |
| asym_un | distinct | 18 / **18** / 18 | 18 / 355 / 17 |
| asym_un | xor | 18 / **18** / 18 | 18 / 299 / 18 |
| asym_un | twin | 18 / **0** / **18** | 18 / 271 / 18 |

Untouched: 6 / 6 per variant, at most 23 decisions.

* **Local ambiguity is exactly 2 matches per row, everywhere:** the c ↔ d automorphism. The xor pair's local symmetry does not survive: only a is adjacent to c and d, so a and b have distinct local roles.
* **Distinct-role and xor transpositions are recovered exactly.** The accepted map equals the hidden transposition in every row (36 / 36 each).
* **Twin transpositions are recovered up to the automorphism (36 / 36), never exactly.** The matcher picks the first of the two twin matches. Either is a valid correspondence, and the transported witness verifies in every case.
* **On shuffled presentations, the first locally plausible match failing at a shared interface is the wrong next row.** For example, `asym` distinct seed 0, r = 4: after row 0 the matcher tries row (4, 12, 1, 5) with match a = −12, b = 4, c = −1, d = −5. That match fits the row's own clauses, but (¬a₀ ∨ a) is not a clause of the presentation, so it is rejected before the correct row is fixed.
  * Such failures appear in 104 of 108 shuffled runs.
  * Decisions stay ≤ 355 at r = 24: at most a · r² local checks with a = 2.

## Consequence

* **One transposition of two IDs per row is not an obstacle under the old clock.** Even with a global signed shuffle on top, interface propagation recovers the correspondence: exactly where it is determined (distinct roles, xor pairs), and up to the automorphism where it is not (twins).
* **Contrast with X4.** X4's whole-register-family exchange relied on canonical ordering plus W116's tree recovery. Here row structure plus a single asymmetric interface suffice.
* **A harder case for the matcher** would need rows whose local matches are more numerous and whose interface does not single one out. That is Y9's `sym` variant, where ambiguity is harmless, or a long-range interface. It is not in this construction.

## Files

* Code: `experiments/claude_aa3_row_transposition.py`
* Results: `experiments/results/aa3-row-transposition/run.jsonl`, `run.json`
