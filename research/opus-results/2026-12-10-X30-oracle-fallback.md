# X30: a complete fallback for the oracle matching (negative result)

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task X30.

## Method

* **When it applies.** X24's augmenting search fails to place a pigeon.
* **Reduced problem.** Each hole visited by a failed augmenting search ("touched") keeps its component. Every other hole is fixed to its oracle-feasible occupying set, and the pigeons placed there are dropped. CDCL then runs on the remaining pigeon clauses, the touched components and the fixing units.
* **Widening.** If the reduced problem is UNSAT, CDCL runs on the whole CNF with the rest of the slice.
* **Check.** The model is checked on the original clauses.
* **Inputs.** X24's panel (same generation, seeds 20020 / 24024), restricted to the 16 non-UNSAT instances where X24's oracle produced no model.
* **Budget.** 10 CPU s slice, in-process.
* **Command:** `python3 -m experiments.claude_x30_oracle_fallback`

## Result (0 invalid models)

| family, n | instances | unplaced pigeons | touched holes | fallback certified | CDCL alone at 10 s |
|---|---|---|---|---|---|
| adder 16 | 5 | 2 | **16 / 16** | 5 (0.6–1.9 s) | 5 |
| adder 32 | 3 | 2 | **32 / 32** | 1 (perturbed5, 4.8 s) | 1 |
| mto 16 | 3 | 1 | **16 / 16** | 3 | 3 |
| mto 32 | 2 | 1 | **32 / 32** | 2 | 2 |
| adder 64 (truth unknown) | 3 | 1–2 | **64 / 64** | 0 (timeout) | 0 |
| **total** | 16 | | | **11** | 11 |

## Findings

* **The reduction never reduces.** On every instance, the failed augmenting searches visit every hole. Kuhn's search explores alternating paths through all holes before giving up.
  * So the "reduced" problem is the whole CNF with no fixing units, and the fallback amounts to plain CDCL.
  * It certifies exactly the 11 instances that CDCL alone certifies at 10 s, and adds **none**.
* **Still open:**
  * X20's near-misses adder 32 perturbed7 and perturbed28 (SAT, CDCL needs 60 s);
  * the 3 adder n = 64 perturbations, whose truth is unknown. With 1–2 pigeons unplaced after a search over all holes, they may be UNSAT. No arm has decided them.
* **What would actually reduce the problem.**
  * A touched set restricted to the holes on the **shortest** failing alternating paths.
  * Or a CDCL that keeps the oracle's placement as **assumptions** and backtracks only the conflicting holes.
  * Neither is tested here. The approach as specified is a measured negative.

## Files

* Code: `experiments/claude_x30_oracle_fallback.py`
* Result: `experiments/results/x30-oracle-fallback/run.json`
