# X151: local search restricted to perfect matchings finds no model on any shaped-Hall SAT input (0 / 37 in 120 s), including 10 that probSAT solves; staying feasible is the handicap

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X151 (SAT witness; negative result).

## Construction (`experiments/claude_x151_matching_search.py`)

* **Recognition** (no numbering assumed):
  * the all-negative binary clauses form complete cliques, which are the right groups; right vertices of degree 1 have none and become singletons;
  * the left groups are an exact cover of the matching variables by positive clauses. All-positive noise clauses overlap them, so a variable left with one candidate fixes that clause and overlapping candidates are dropped, iterated;
  * #left = #right, and every remaining clause is noise over matching variables. Otherwise decline.
  * With |left| = |right|, the models are exactly the perfect matchings that satisfy the noise.
* **Search:**
  * the state is a perfect matching (Hopcroft–Karp start) and the score is the number of violated noise clauses;
  * WalkSAT-style: pick a violated clause, and for each literal take the move that makes it true. "Add (u, w)" unmatches u's and w's partners and re-augments the freed left vertex by a randomized BFS alternating path; "remove (u, w)" unmatches it and re-augments u avoiding (u, w);
  * take the move with the smallest change in violations, or with probability 0.2 a random feasible move.
* **Inputs:**
  * X148's 27: the 7 AA17 residual plus 20 fresh, a = 200 / 400, rate 1 / 2;
  * 10 fresh at a = 600;
  * 2 non-matching controls: random 3-CNF, and an AA17 noisy-Hall UNSAT.
* **Run:** one cold process per input, 120 s CPU (X148's budget), 3 jobs.
  * **command:** `python3 -m experiments.claude_x151_matching_search AA17DIR X148WORK WORK`;
  * **base:** `ebe280ac`.
* **Results files:** `run.jsonl` (`7095f5cb…`), `run.json` (`0d0bd889…`).

## Result

| set | n | matching search: models | moves in 120 s | X148 probSAT models (120 s) | X148 CDCL models |
|---|---|---|---|---|---|
| AA17 residual (a = 200 / 400) | 7 | **0** | 0.27–0.86 M | 2 | 1 |
| fresh a = 200 / 400 | 20 | **0** | 0.31–1.00 M | 8 | 1 |
| fresh a = 600 | 10 | **0** | 0.22–0.31 M | — | — |
| controls (non-matching) | 2 | declined 2 / 2 | — | — | — |

* **Recognition accepted all 37 matching inputs and declined both controls.** No bad models.
* **The search plateaus.** Traces on `fresh_200_1_0`, which probSAT solves in 1.2 s, and `fresh_400_1_0` stay at 8 and 11–12 violated noise clauses for 25 s.
* **Higher walk noise does not help:** p = 0.35 and 0.5 found no model within 25 s on `fresh_200_1_0`, `fresh_200_1_1` or `fresh_400_1_0`.

## Why

* **Every move must stay a perfect matching,** so it rewires a whole alternating path and changes the value of every edge on it. One "fix" flips many noise literals at once, and the moves are far from the single-variable flips a clause asks for.
* **probSAT passes through infeasible assignments** (a left vertex unmatched, a right vertex double-matched) and repairs them one variable at a time. On these instances that freedom is what lets it descend.
* **So restricting the space to the structure the generator planted does not make the instances easier for local search;** it makes the landscape coarser.

## Consequence

* **The a = 400 / 600 shaped-Hall SAT residual stays open** for probSAT, CDCL (X148) and matching-space search (here).
* **Remaining structural options** (not built):
  * exhaustive matching enumeration with noise propagation (CDCL over the matching structure, i.e. a Hall-aware SAT route);
  * probSAT with the matching block as hard constraints repaired lazily (a penalty weight rather than strict feasibility).

## Files

* Code: `experiments/claude_x151_matching_search.py`
* Results: `experiments/results/x151-matching-search/run.jsonl`, `run.json`
