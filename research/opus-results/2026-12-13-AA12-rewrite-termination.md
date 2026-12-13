# AA12: the matching-cover rewrite and signed-twin elimination terminate under a guard (μ strictly decreasing, ≤ μ₀ steps); without the guard the rewrite re-fires on its own centres forever

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task AA12.

## Routes and their common domain (`experiments/claude_aa12_rewrite_termination.py`)

* **M, the matching-cover rewrite** (`research/claude-matching-cover.md`).
  * It takes a group of binary-only twin variables whose conflict graph is a biclique minus a matching.
  * It replaces them by t = bc centres c_j, with clauses (¬a ∨ c_j) for a ∈ A_j and (¬b ∨ ¬c_j) for b ∈ B_j (the explicit half-size cover).
  * **The centres are again binary-only variables with the same conflict graph.**
* **T, signed-twin elimination** (`research/claude-signed-twins.md`). A binary-only variable dominated by a signed twin is deleted together with its clauses, so F′ ⊆ F.
* **Common domain: binary-only selector twins.**
  * `matching_copy` (holes 1–4): only M fires, since the copies are not twins.
  * `protected_selectors` (twins 5, 7): **both M and T fire**.
  * Each with the SAT seed and the UNSAT cube.

## The measure and the proof

**μ = number of binary-only variables.**
* T deletes one binary-only variable and only deletes clauses, so it creates none: **μ falls by exactly 1**.
* M removes the group's |G| binary-only variables and adds t binary-only centres; clauses outside the group are untouched. So **μ changes by t − |G|**.

**Guarded system (M only when t < |G|).** Every step lowers μ by at least 1, and μ ≥ 0. So **every alternation of M and T stops after at most μ₀ steps,** whatever the order.

**Total work in steps of the guarded system:**
* each M step costs recognition (grouping, conflict graph, shape) plus O(t · |partners|) new clauses;
* each T step costs one domination check plus a deletion;
* at most μ₀ steps of either kind;
* the clause count never grows past the input plus the centres' clauses, since each rewrite of the measured groups shrinks the formula (e.g. 4,464 → 1,344).

**Reconstructed answers:**
* **Models** lift backwards: T by y := σx (the twin's value), M by y := [S ∩ P(y) ≠ ∅] (claude-matching-cover). Measured here by fixing the reduced model on the shared variables and completing the original.
* **For UNSAT,** a refutation of a T-reduced formula is directly a refutation of F, since F′ ⊆ F. M's centres are new variables, so a refutation over them needs translation. Here the original was refuted and RUP-checked instead.

**Unguarded system (M whenever the shape is recognised).**
* After one rewrite, the t centres form a group with the same conflict graph and |G| = t, and M applies again. Each application deletes the t centres and adds t fresh ones: **a cycle up to renaming**, with μ, clause count and conflict graph unchanged.
* Measured on the smallest input (`matching_copy`, SAT seed, 1 hole) for 5 rounds:

  | round | group size | centres | μ after | clauses | conflict edges |
  |---|---|---|---|---|---|
  | 0 | 10 | 2 | 72 | 4,290 | 142 |
  | 1–4 | 2 | 2 | 72 | 4,290 | 142 |

  It never stops by itself.

## Measured guarded runs (5 seeded random schedules per input)

| domain | truth | size | steps (range over schedules) | step kinds | μ: start → end | clauses: start → end |
|---|---|---|---|---|---|---|
| matching_copy | SAT | holes 1–4 | 8 | M only | 80 → 16–32 | 4,464–5,448 → 1,344–2,624 |
| matching_copy | UNSAT | holes 1–4 | 11 | M only | 110 → 22–44 | 6,920–8,426 → 2,078–4,048 |
| protected_selectors | SAT | twins 5 / 7 | 12–19 / 14–24 | M and T interleaved | 40 / 56 → 8 | 760 / 1,000 → 280 |
| protected_selectors | UNSAT | twins 5 / 7 | 17–22 / 16–24 | M and T interleaved | 55 / 77 → 11 | 1,254 / 1,650 → 462 |

On all 60 schedules:
* μ strictly decreases on every step;
* steps ≤ μ₀;
* the final verdict equals the original's;
* the SAT completion, or the RUP-checked UNSAT refutation, of the original checks.

**Different orders, same final size.** On `protected_selectors`, schedules take 12–24 steps, but every order ends at the same size: μ = 8 or 11, and 280 or 462 clauses. This is consistent with the two rules commuting up to renaming on this domain. That was not proved.

## Consequence

* **With the guard "rewrite only if it lowers the number of binary-only variables",** the two sound routes cannot alternate forever or duplicate a subproblem. μ bounds the number of steps, and models lift back.
* **Without the guard, the matching-cover rewrite alone loops** on its own output, as seen on the smallest checked input.
* **What remains for UNSAT certificates through M:** a refutation that mentions centres must be translated (e.g. by resolving the centres out) to count as an original-clause certificate.

## Files

* Code: `experiments/claude_aa12_rewrite_termination.py`
* Results: `experiments/results/aa12-rewrite-termination/run.json` (sha256 `07d41bf0…6d0b`)
