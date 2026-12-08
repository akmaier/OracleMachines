# V26: orientation leaves as a SAT search guide — not applicable (counted zero)

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V26.

* **Base revision:** `b1a39111`.
* **Evidence:** V21's per-input decline reasons in
  [`claude-v21-orientation-route/run.jsonl`](../../experiments/results/claude-v21-orientation-route/run.jsonl).
  No new run was needed.

## The question

V26 asked whether the orientation leaves that survive unit propagation
could guide a SAT search on the sources the dispatcher misses:
* V13's perturbed SAT sources;
* F114's SAT unknowns.

## Applicability

The orientation search needs F17's clash groups. When V21 ran its
orientation step on these same inputs, it declined for "no groups" on:

| inputs | with clash groups |
|---|---:|
| V13, all 248 presentations (both truths, decided or not) | **0** |
| F114's 74 SAT unknowns (45 historical, 29 B4 holdout) | **0** |

**Conclusion.** None of the intended targets has a group structure, so
there are no orientation leaves to search. Every SAT source that *does*
have clash groups is already decided by F114 (joint state, 646 sources).
The route has nothing to add on the measured panels.

## What the SAT misses need instead

* **What the missed sources are.** They are random-like 3-CNF:
  * the historical archive;
  * B4's random and perturbed holdout;
  * V3 / V13's perturbed and planted controls.
* **What helped before.** V4's depth-2 backdoor gained 2–4 of them.
* **The next measured alternative is incomplete local search.** WalkSAT
  with each model checked on the source decides SAT only, but is cheap per
  step. It is added as V27.
