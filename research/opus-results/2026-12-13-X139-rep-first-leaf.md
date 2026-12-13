# X139: stopping each class representative at its first leaf keeps the class partition identical on 27 / 27 instances and cuts ordering CPU by 39 % (refinements −71 %); members already stopped at their first leaf

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X139.

## Where the ordering time went (X103, first-largest, early exit on known forms; renamed k = 3, n = 48)

| family | class representatives | refinements per representative | CPU per representative | members | refinements per member | CPU per member | members' share of CPU |
|---|---|---|---|---|---|---|---|
| G1 | 2 | 1,235 | 1.21 s | 46 | 33 (1 leaf) | 0.08 s | 0.60 |
| G2 | 3 | 3,172 | 1.13 s | 45 | 61 (1 leaf) | 0.05 s | 0.42 |
| G3 | 3 | 2,302 | 0.85 s | 45 | 40 (1 leaf) | 0.06 s | 0.52 |

* **X139 asked to map members onto a representative by a descent that stops at the first leaf matching its form.** X103's known-forms early exit already does that: every member here stops at its first leaf.
* **The other half of the time is the representatives' full canonical search.**

## Change (`experiments/claude_x139_rep_first_leaf.py`; X103 unchanged, used through its module globals)

* **Within one instance, classes need a consistent form, not a canonical one:** equal leaf forms imply isomorphic holes.
* **Per hole in source order, keyed by its signature** (pigeons, local clauses):
  * **new signature:** run X103's search with a leaf budget of 1, and store that first-leaf form;
  * **known signature:** run X103's search with the stored forms as the known set, stopping at the first leaf equal to one of them. If none is reached, the search completes and its canonical best form is stored as a new class.
* **Inputs:**
  * X130's renamed holes (G1–G3, k = 3, n = 24–48, seed 130130);
  * the 15 residual inputs of X133 (renamed K1–K3, k = 3, n = 32 / 40 UNSAT).
* **Run:**
  * **command:** `python3 -m experiments.claude_x139_rep_first_leaf X133PANEL`;
  * **base:** `0338031a`;
  * arm order alternating per input.
* **Results file:** `run.json` sha256 `7339c65d…`.

## Result

| | X103 | X139 |
|---|---|---|
| class partition (hole indices grouped by form) | — | **identical on 27 / 27** |
| ordering CPU, all inputs | 100.1 s | **61.5 s (−39 %)** |
| refinements, all inputs | 148,319 | **43,184 (−71 %)** |
| renamed n = 48: G1 / G2 / G3 | 6.16 / 6.80 / 5.75 s | 5.20 / 2.46 / 2.72 s |
| X133 residual (15 inputs) | 2.6–5.8 s each | **1.3–3.2 s each** |

* **No member fell back to a full search:** the known form was always reached.
* **G1 gains least (1.2×):** two classes, and its adder class has 3,262 local clauses (above v7j's 2,200 cap, X136), so its first-leaf descent is itself the cost.
* **The forms are no longer canonical across instances.** They are consistent within one instance, which is all the class grouping needs.

## Consequence

* **On X133's residual, ordering drops from 2.6–5.8 s to 1.3–3.2 s.** That is about the margin by which the renamed k = 3, n ≥ 32 inputs missed the 8 s shape slice (X135 / X133).
* **Whether they now certify needs the change inside v7j's shape route,** with a paired run. That is not done here, because the route is frozen; it is queued as a new row.
* **What must be checked before adopting it:** the certificates need per-class consistency only. Nothing in the verifier compares forms across instances, but the paired run should confirm it.

## Files

* Code: `experiments/claude_x139_rep_first_leaf.py`
* Results: `experiments/results/x139-rep-first-leaf/run.jsonl`, `run.json`
