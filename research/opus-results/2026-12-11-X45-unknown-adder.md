# X45: X24's three unknown adder perturbations are satisfiable

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X45 (SAT witnesses / near-misses, after X24 / X30).

## Inputs

* **Instances.** X24's panel (seed 24024): adder PHP(128, 64) tight siblings (m = 128 pigeons, 64 holes of capacity 2) with one literal of one defining clause flipped. These are perturbed8, perturbed13 and perturbed19.
* **Status before.** No arm decided them in 10 s. X24's oracle matching and X30's fallback left one pigeon unplaced after searching every hole.

## Per instance

* **hole:** the hole whose component contains the perturbed clause. Its symmetry was tested on 40 seeded 2-subsets of its 128 occupying literals, with V89 on the component.
* **oracle:** X24's oracle matching, with no slice.
* **cdcl:** V89 CDCL with a 30-minute CPU slice. A SAT model is checked by `verify_model` on the bytes.
* **Command:** `python3 -m experiments.claude_x45_unknown_adder`

## Result

| instance | perturbed clause (original → perturbed) | 2-subsets of the hole feasible (of 40) | oracle | **CDCL verdict** | CDCL CPU | model checked |
|---|---|---|---|---|---|---|
| perturbed8 | (2974, 3038, −22665) → (…, **+22665**) | 2 | 1 pigeon unplaced (386 calls, 2.6 s) | **SAT** | 919 s | yes |
| perturbed13 | (31527, −31530) → (…, **+31530**) | 0 | 1 unplaced (395 calls) | **SAT** | 715 s | yes |
| perturbed19 | (8748, 8750, −8752, 8753) → (…, **+8752**, …) | 0 | 1 unplaced (441 calls) | **SAT** | 1,033 s | yes |

## Findings

* **All three are SAT, each with a checked model.** They are SAT witnesses that took 12–17 minutes of CDCL, against a 10 s budget.
* **The cause is a nearly closed hole.**
  * The flipped literal sits in one hole's adder gates. After the flip, only 0–2 of 40 random pairs of pigeons fit that hole together.
  * The instance is tight (capacity exactly 128). If the hole admitted only single pigeons, total capacity would be 127 and the instance UNSAT.
  * So the hole must still admit **some specific pairs**, which random sampling (0 / 40 in two instances) and the least-loaded augmentation never reach.
  * This is the extreme form of X20's asymmetry: the feasible family of the hole is tiny rather than merely irregular.
* **What would find them quickly.** The oracle should search the perturbed hole's feasible pairs directly, by one CDCL call on the hole with "exactly two occupying literals true", rather than probing random or least-loaded candidates.
  * That is a single component solve, followed by placing the remaining 126 pigeons in the symmetric holes (X38's m-call regime).
  * It is not implemented here and is a candidate follow-up.

## Files

* Code: `experiments/claude_x45_unknown_adder.py`
* Results: `experiments/results/x45-unknown-adder/run.json`; models in `files/` (not committed)
