# X24: matching with a per-hole feasibility oracle

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task X24 (the SAT near-misses of X20).

## Method

* **Background.** X20 showed that a hole's capacity is a property of *subsets* once perturbations break its symmetry. 9 perturbed adder n = 32 SAT siblings were found by no arm in 10 s.
* **The oracle replaces the capacity number.** A hole accepts a set S of its occupying literals iff its clause component, with S true and its other occupying literals false, is satisfiable. Each such test is one V89 call on the component, cached per (hole, S).
* **Placement.** Pigeons are placed by Kuhn-style augmenting paths. place(p) tries the literals of p, least-loaded holes first:
  * accept if S_h + {l} is feasible;
  * otherwise, for a pigeon q already in h, swap if S_h − {l_q} + {l} is feasible and q can be placed elsewhere.
* **Model.** The oracle's component models supply the auxiliary bits, and the full model is checked on the original clauses.
* **Completeness is measured, not claimed.** Kuhn's argument needs a matroid-like feasibility structure, which these components need not have.
* **Panel.**
  * X20's 164 instances, regenerated with X20's seed (20020): adder and mto siblings PHP(2n, n), n = 16, 32, each original plus 40 perturbations.
  * 40 more perturbations per family at **n = 64** (seed 24024): 82 instances.
  * Total 246.
* **Arms:** oracle, X6's match and V89 CDCL, each in-process at 10 CPU s. The CDCL verdicts for X20's instances are X20's.
* **Command:** `python3 -m experiments.claude_x24_oracle_matching` (scratchpad venv)

## Result (0 invalid models)

| family, n | SAT instances | **oracle** | X6 match | CDCL 10 s | **oracle only** | union | oracle calls (mean) | oracle CPU (mean) |
|---|---|---|---|---|---|---|---|---|
| adder 16 | 40 | 35 | 34 | 40 | 0 | 40 | 42 | 0.06 s |
| adder 32 | 40 | **37** | 30 | 1 | **7** | 38 | 83 | 0.27 s |
| adder 64 | 36 (+3 unknown, 2 UNSAT) | **36** | 32 | 0 | **4** | 36 | 166 | 1.3 s |
| mto 16 | 41 | 38 | 33 | 41 | 0 | 41 | 36 | 0.03 s |
| mto 32 | 41 | 39 | 38 | 41 | 0 | 41 | 72 | 0.11 s |
| mto 64 | 41 | **41** | 39 | 41 | 0 | 41 | 128 | 0.51 s |

* **X20's 9 adder n = 32 near-misses: 7 found by the oracle.** These had been found by no arm in 10 s. The other 2 (perturbed7, perturbed28) stay open at 10 s, with one pigeon unplaced.
* **The oracle is strictly better than X6's matching in all six cells** (20 more sources in total). It finds **11 SAT instances no other arm finds in 10 s**: 7 adder at n = 32, 4 adder at n = 64.
* **Cost.** About one oracle call per pigeon (calls ≈ 1.3·m at n = 64). No timeout occurred: at most 1.3 s mean at n = 64.
  * Trying the least-loaded hole first matters. In smoke tests, the first version (fixed hole order) needed 512 calls against 42 at adder n = 16, and about 2,060 against 72 at n = 32.
* **The augmentation is incomplete.** 13 SAT instances end with an unplaced pigeon, all at n ≤ 32, and CDCL decides 11 of them. The greedy augmenting paths miss solutions that need longer reassignment chains across asymmetric holes.
  * At n = 64 the oracle placed every pigeon on all 77 SAT instances.
* **Remaining open:**
  * 3 adder n = 64 perturbations, found by no arm (truth unknown);
  * the 2 X20 near-misses above.
  * A complete search, for example a CDCL fallback on the oracle-reduced problem, is the next step.

## Files

* Code: `experiments/claude_x24_oracle_matching.py`
* Result: `experiments/results/x24-oracle-matching/run.json`
