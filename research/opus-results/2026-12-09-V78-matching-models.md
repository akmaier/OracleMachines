# V78: model finding for large satisfiable matching instances (negative)

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V78.

* **Code:** [`experiments/claude_v78_matching_models.py`](../../experiments/claude_v78_matching_models.py).
* **Output:** [`run.json`](../../experiments/results/claude-v78-matching-models/run.json).
* **Replay:** `python3 -m experiments.claude_v78_matching_models`, about
  13 min.

## Problem

V56 left 13 of V54's SAT controls undecided (a = 200–400 left vertices,
with noise). The pre-tests in V67 gave these results on the 13:

| solver | decided |
|---|---|
| V36 CDCL | 1 |
| WalkSAT | 0 |
| CDCL with phases from a maximum matching (signed renaming) | 3 |

## Method tried: local search over matchings

1. A maximum matching of V54's shaped rows to exclusion cliques gives an
   assignment: matched edges true, everything else false.
2. While some clause is violated, the search picks one at random. It
   either **forces** one of the clause's positive edges, choosing the edge
   with the fewest breaks or a random one with probability 0.3, or
   **forbids** one of its negated true edges. It then re-matches.
3. It restarts when the forced edges outnumber the rows.

Every model is checked by `trial()`.

**Process note.** The first prototype had two bugs. Augmenting paths
dropped the displaced row's new edge, and literals with no exclusion
clique had no hole. Only 7 of 169 rows were matched. After the fix every
row is matched.

## Results (9 CPU s for V78, 10 s for CDCL; 0 wrong)

| V54 SAT controls | V78 | V36 CDCL |
|---|---|---|
| all 40 | **0** | 28 |
| V56's 13 misses | **0** | 1 |

V78 runs 2,700–10,000 re-matching rounds per instance and never reaches a
model, **not even on the small instances that CDCL decides**.

## Why it fails

* **The rows it matches are incomplete.** V54's shaping drops 20–60 rows
  that overlap noise clauses (169 of 200 rows remain at a = 200). Those
  jobs never enter the matching, so their clauses are repaired one forced
  edge at a time.
* **A model is not a disjoint-pigeon object.** In a model, a noise clause
  usually shares its true literal with a row. Forcing an edge for a noise
  clause displaces a row elsewhere and creates new violations. The search
  then cycles instead of converging, and the restart rule discards
  progress.

## Verdict

Not adopted. These large satisfiable matching instances stay at the CDCL
speed frontier, as V56 found. The matching-guided phases (3 of 13) remain
the best partial result. A complete fix would need a faster CDCL core, the
same lever as the random-3-CNF frontier (V49, V65).
