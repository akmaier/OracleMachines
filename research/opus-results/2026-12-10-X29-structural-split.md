# X29: structural sub-certificates in split certificates

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task X29 (measured alternative, after X17).

## Setup

* **Queries.** As in X15 / X17: compositions F = A ⋈ B through s = 2 shared variables.
  * A is Tseitin mod 3 (d = 3), SAT or UNSAT.
  * B is W111's modulo totalizer: the UNSAT sibling PHP(2n + 1, n) or the tight SAT sibling.
* **Streams:** 40 queries each, reusable and fresh, seed 15015, at (v_A, n_B) = (12, 4), (16, 4) and (12, 5).
* **Sub-certificates** inside the split certificate (`verifier/verify_certificate_v3.py`):
  * **A ∧ σ:** `linear_modq`, from V110 at q = 3 on A plus σ's units, converted by V107. If V110 finds none, the RUP trace of CDCL.
  * **The UNSAT B:** **one** `capacity_hall` certificate, from W111's tree-counter proof, the same for every σ.
    * It is mapped into F's numbering: hole variables go through X7's renaming f_B, and counter ids above a hole's top variable are shifted by that hole's offset (W98's lesson).
    * It is built once per stream, outside the timing: 0.002 s and 35 / 45 proof lines for n_B = 4 / 5.
  * **SAT queries:** glued component models, as in X7.
* **Strategies,** interleaved per query in one process:
  * **struct** (this);
  * **rup** (X17's split certificate with RUP subs);
  * **direct** (CDCL on F).
* **Checking.** Every answer (split certificate or model) is checked on F's bytes, and the verdicts agreed in all six streams.
* **Command:** `python3 -m experiments.claude_x29_structural_split`

## Result (total CPU over 40 queries; every answer checked, all strategies agree)

| (v_A, n_B), stream | **struct** | rup (X17) | direct CDCL | struct cache (misses / hits) | sub-certificates used (struct) |
|---|---|---|---|---|---|
| (12, 4), reusable | **0.53 s** | 4.34 s | 3.65 s | 16 / 238 | linear_modq 4, capacity_hall 4, SAT 8 |
| (12, 4), fresh | **0.91 s** | 14.8 s | 5.17 s | 232 / 0 | linear_modq 70, capacity_hall 64, rup 1, SAT 97 |
| (16, 4), reusable | **0.59 s** | 13.2 s | 20.8 s | 16 / 262 | linear_modq 4, capacity_hall 4, SAT 8 |
| (16, 4), fresh | **1.29 s** | 41.9 s | 21.6 s | 248 / 0 | linear_modq 85, capacity_hall 72, rup 2, SAT 89 |
| (12, 5), reusable | **0.64 s** | 601 s | 973 s | 16 / 268 | linear_modq 4, capacity_hall 4, SAT 8 |
| (12, 5), fresh | **3.09 s** | 1,459 s | 603 s | 268 / 0 | linear_modq 82, capacity_hall 88, rup 3, SAT 95 |

## Findings

* **Structural split certificates beat direct CDCL on every stream, by 6.9× to over 1,500×.**
  * At (12, 5), the same 40 queries take 0.64 s / 3.1 s instead of 973 s / 603 s.
  * The modulo-totalizer PHP is hard for CDCL, but its capacity certificate is tiny and checks quickly.
* **The gain does not need reuse.** On the fresh streams (no cache hits), struct is still 5.7× to 195× cheaper than direct CDCL.
  * The cost is per-component structural recognition (V110 on A ∧ σ) plus checking small certificates. Neither depends on CDCL's behaviour on the composition.
* **RUP sub-certificates (X17) are the wrong currency at these sizes.** They inherit CDCL's cost on the components, up to 1,459 s.
* **What it rests on.**
  * The split rule's soundness (X17).
  * V110 finding a linear_modq certificate for the conditioned Tseitin component. It did so in all but 6 of the UNSAT conditionings across the fresh streams; those 6 fell back to RUP.
  * The capacity certificate being known for B. Here it is supplied, because the family is known. Recognizing it from the clauses alone is X32's task.
* **This answers X15's open question.** Compiled per-component certificates, composed by a split rule the verifier checks, do pay off against solving the composed formula. The condition is that the components have small structural certificates.

## Files

* Code: `experiments/claude_x29_structural_split.py`
* Result: `experiments/results/x29-structural-split/run.json`
