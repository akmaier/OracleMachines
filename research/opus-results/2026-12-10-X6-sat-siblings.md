# X6: is the SAT side equally reusable? (tight siblings of W112 / W111)

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task X6.

## Setup

* **Siblings.** Weak PHP(kn, n) with k = 2: m = 2n pigeons exactly fill n holes of capacity 2, so every sibling is satisfiable.
  * Encodings: W112's adder (V72 / W89) and W111's modulo totalizer (p = 2).
  * Sizes: n = 8, 16, 32, 64, up to 164,992 clauses.
* **Presentations:**
  * the original;
  * one signed renaming (V88.rename);
  * one-literal perturbation: one literal of one defining clause of one hole flipped (seeded).
* **Matching-based model, recovered from the clauses only.** No generator data is used.
  1. **Recover.** The pigeons are W84's pigeon family (the longest clauses on disjoint variables). The holes are the connected components of the remaining clauses.
  2. **Capacity.** For each hole, find by binary search the largest t such that the component, with its first t occupying literals true and the rest false, is satisfiable. Each test is a V89 call on that component alone.
  3. **Matching.** b-match pigeons to holes by max flow (networkx).
  4. **Reconstruct.** Solve each hole's component by V89 with its occupying literals fixed. This gives the auxiliary bits.
  5. **Check.** `verify_model` on the original bytes.
* **Arms:**
  * the matching model in-process, with CPU per phase;
  * V89 CDCL alone, 10 CPU s (and a 120 s slice if the 10 s run fails);
  * the matching model **cold**: a fresh process under RLIMIT_CPU = 10 s, with the model check included.
* **Command:** `python3 -m experiments.claude_x6_sat_siblings` (with the scratchpad venv's Python)

## Result

| family | n | clauses | presentation | matching model (CPU; capacity part) | CDCL at 10 s | cold matching (total CPU; check) |
|---|---|---|---|---|---|---|
| adder | 8 | 2,120 | original / renamed / perturbed | correct, 0.03–0.04 s | SAT (≤ 0.09 s) | certified 0.46 s |
| adder | 16 | 9,408 | all three | correct, 0.13–0.16 s (0.08) | SAT (1.1–1.9 s) | certified 0.58–0.61 s |
| adder | 32 | 39,904 | original / renamed | correct, 0.66 s (0.42) | **budget** (SAT in 120 s) | certified 1.2 s (0.10) |
| adder | 32 | 39,904 | perturbed | **declined: matching 62 / 64** | budget (SAT in 120 s) | declined |
| adder | 64 | 164,992 | all three | correct, 3.3 s (**2.25**) | **budget** (and budget at 120 s) | certified **4.3 s** (0.35) |
| mto | 8–64 | 840–56,896 | original / perturbed | correct, ≤ 1.38 s | SAT (≤ 0.21 s) | certified ≤ 1.92 s |
| mto | 32 / 64 | 14,112 / 56,896 | renamed | correct, 0.29 / 1.35 s | **budget** (n = 64: budget at 120 s) | certified 0.76 / 1.98 s |

| presentation | matching model correct | CDCL at 10 s | cold certified |
|---|---|---|---|
| original (8) | **8** | 6 | **8** |
| renamed (8) | **8** | 4 | **8** |
| perturbed (8) | 7 | 6 | 7 |

* **The SAT side is reusable in the same structural sense as the UNSAT side.** Recovering the pigeons and holes, b-matching, and a local per-hole solve give checked models on 23 / 24 siblings, every one cold within 10 s. That includes all renamings.
  * Plain CDCL fails at 10 s on 8 of the 24. At adder n = 64 and on the renamed modulo totalizer at n = 64, it fails even at 120 s.
  * The renaming hurts CDCL (the modulo totalizer at n = 32 / 64 goes from SAT in 0.04 / 0.21 s to budget). It does not hurt the matching model, which is sign-agnostic.
* **What consumes the budget: the capacity probe.**
  * It is 60–68 % of the matching CPU on the adder (2.25 of 3.3 s at n = 64) and about 50 % on the modulo totalizer: a binary search with one component solve per step.
  * Recovery, matching and reconstruction each take about 10 %.
  * The model check costs at most 0.35 s.
  * The cold total at adder n = 64 is 4.3 s, which includes about 0.4 s of imports. The adder at n = 128 would likely exceed 10 s cold, by linear extrapolation of the probe.
* **Near-miss (perturbed adder, n = 32).** The perturbed CNF is satisfiable (CDCL finds a model in 120 s), but the matching declines at 62 / 64.
  * The capacity probe sets the first t occupying literals of a hole true. That assumes the hole is symmetric, so that any t-subset is as feasible as any other.
  * The flipped defining clause breaks the symmetry. The perturbed hole's probe returns a smaller capacity than some subsets allow, and the flow cannot place every pigeon.
  * The decline is safe (no model is claimed). But it shows that the recognizer's assumption is a symmetric hole, not just a capacity.
  * The other 7 perturbations were harmless to the probe: they fell on clauses that do not affect the first-t subsets.

## Consequences

* **The symmetry premise behind the matching model is a falsifiable assumption.** A test for it would be to check, per hole, two different t-subsets against each other (see X14 for local witnesses of recognition failure).
* **A cheaper capacity step:** reuse the UNSAT side's capacity certificate. For example, W112 / W111 tree-counter lemmas bound the hole to at most k. Only feasibility of k then needs one solve, instead of a binary search. That would remove most of the dominant phase.

## Files

* Code: `experiments/claude_x6_sat_siblings.py`
* Result: `experiments/results/x6-sat-siblings/run.json` (per-phase CPU, CDCL verdicts, cold results)
