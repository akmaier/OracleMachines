# AJ2 (claim fails): All four of AH6's large SAT remainder sources are confirmed as pure exact-cover instances: every binary clause is a shared-element conflict and no other clause remains. Algorithm X (minimum-candidates column choice, depth-first) still finds no cover in 10 s on any of them, after 446,000–684,000 search nodes. They remain offline-only, now with their structure exactly identified

Written by Opus (Claude Opus 5.5) on 2026-12-17 for todo.md task AJ2.

## Method (`experiments/claude_aj2_algorithm_x.py`)

**Structure.**
* As in AI2, long clauses are elements, and variables are oriented through the signed renaming so their long-clause literals are positive. Each variable is the set of elements whose clause contains it.
* The script checks that every binary clause is exactly a conflict between two sets sharing an element.
* On all four sources there are **0 other clauses**, so each CNF is precisely "cover every element exactly once".

**Search.** Algorithm X in Knuth's dict-of-sets form: choose the element with the fewest candidate sets, then search depth-first. It runs in one process under a 10 s CPU clock set before reading. A cover would be mapped back and checked by verify_model. Load ≈ 7.

**Results files:** `run.jsonl` `1b8b57d2…`, `run.json` `884fa005…`.

## Result

| W6 id | source | exact cover | result | nodes in 9.6 s | elements still open at the deadline |
|---|---|---|---|---|---|
| 03080 | exact4_sat_164 | yes (0 other clauses) | **timeout** | 450,560 | 92 |
| 03118 | exact4_sat_renamed_164 | yes | **timeout** | 446,464 | 96 |
| 03172 | random_sat_198 | yes | **timeout** | 684,032 | 96 |
| 03190 | random_sat_renamed_198 | yes | **timeout** | 684,032 | 96 |

The renamed twins behave like their originals, with near-identical node counts, so the orientation recovers the same instance.

## Reading

* **These are hard exact-cover instances** with 164–198 elements; the SAT encodings have 492 / 594 sets. A complete search with the standard minimum-remaining-values heuristic does not get near a cover in 10 s.
* **Elements still open at the deadline (92–96):** this is where the search stood when the clock ran out. It says nothing about how far a search is from a cover.
* **Every method tried on these four has failed within its budget:**
  * the frozen union (10 s);
  * plain and adaptive probSAT (AH2);
  * the exact-cover WalkSAT (AI2);
  * z3 (120 s, AG1);
  * Algorithm X (10 s).
* **What might work:** a planted cover read off the generator's construction, if one exists, would be the only cheap route. Short of that they stay in the remainder.

## Files

* Code: `experiments/claude_aj2_algorithm_x.py`
* Results: `experiments/results/aj2-algorithm-x/run.jsonl`, `run.json`
