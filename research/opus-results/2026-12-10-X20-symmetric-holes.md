# X20: a symmetric-hole check for the SAT matching model

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task X20 (SAT near-miss from X6).

## Setup

* **Premise under test.** X6's capacity probe sets a hole's *first* t occupying literals true and assumes every t-subset is equally feasible (a symmetric hole). One perturbation in X6 broke this: SAT, but matching 62 / 64.
* **Checked variant `match2`:**
  * probe every hole twice, with the first t and with the last t literals, and flag the hole asymmetric if the two disagree;
  * b-match with the larger capacity, reconstruct per hole, and check the model;
  * on failure, fall back to V89 CDCL in the rest of a 10 s slice.
* **Panel** (seed 20020): X6's tight siblings PHP(2n, n), adder and modulo totalizer (p = 2), n = 16 and 32.
  * For each family and size: the original, plus **40 one-literal perturbations** of a defining clause. That is 164 instances.
* **Reference truth:** SAT if any arm produced a checked model (CDCL with 60 s when needed), UNSAT if CDCL proved it.
* **Arms:** X6's `match`, `match2` (+ fallback) and CDCL, each in-process at 10 CPU s.
* **Command:** `python3 -m experiments.claude_x20_symmetric_holes` (with the scratchpad venv's Python)

## Result (0 invalid models; every claimed model satisfied every original clause)

| family, n | instances (SAT / UNSAT) | X6 match | match2 | match2 + CDCL fallback | CDCL at 10 s | asymmetric holes detected | match2 failures |
|---|---|---|---|---|---|---|---|
| adder 16 | 41 (40 / 1) | 34 | 32 | **40** | 40 | 3 | matching 30–31 / 32: 6; reconstruction: 3 |
| adder 32 | 41 (40 / 1) | 30 | 30 | 31 | **1** | 2 | matching 62 / 64: 9; reconstruction: 2 |
| mto 16 | 41 (41 / 0) | 33 | 31 | **41** | 41 | 7 | reconstruction: 7; matching 31 / 32: 3 |
| mto 32 | 41 (41 / 0) | 38 | 38 | **41** | 41 | 3 | matching 63 / 64: 2; reconstruction: 1 |

* All four originals are matched by both variants, with no asymmetric hole.
* **Union over all arms: 153 / 162 SAT instances.** The 9 left are all perturbed adders at n = 32.

## Findings

* **The symmetric-hole premise fails often under perturbation.** X6's matching fails on 3–10 of the 40 perturbations per family and size, all of them SAT.
* **The two-probe check is not enough, in two ways.**
  * **It under-detects.** Most failures (for example, matching 62 / 64 at adder n = 32) have the first-t and last-t probes **agreeing**. The infeasible subsets lie elsewhere. Only 15 holes in 164 instances were flagged.
  * **The larger capacity over-claims.** On 4 instances X6's match succeeded but match2 failed at reconstruction. The larger capacity is feasible for one subset but not for the one the flow picks.
  * A capacity is a property of a subset, not of a hole, once symmetry is broken.
* **The CDCL fallback hides the problem at small n, not at large n.**
  * At n = 16 and at mto 32, CDCL decides the perturbed siblings within the slice, and every SAT instance is recovered.
  * At **adder n = 32**, CDCL at 10 s decides 1 / 41. **9 SAT instances are found by no arm within 10 s.** These are the near-misses: CDCL finds each of them in 60 s.
* **Safety holds.** Every proposed model was checked, and no false claim was made.
* **What would fix it:** a matching that asks the hole itself. For example, an augmenting-path matching in which adding a pigeon to a hole is accepted only if the hole's component stays satisfiable with its current set (an incremental feasibility oracle per hole, i.e. a matroid-style test). This replaces the symmetric capacity number by a per-subset check, at the cost of one component solve per augmentation. Proposed as a follow-up.

## Files

* Code: `experiments/claude_x20_symmetric_holes.py`
* Result: `experiments/results/x20-symmetric-holes/run.json` (per instance: each arm, asymmetric holes, failure kind, CPU)
