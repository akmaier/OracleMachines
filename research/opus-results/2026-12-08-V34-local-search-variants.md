# V34: local-search variants — the misses were budget starvation, not hard search

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V34.

* **Base revision:** `5431f2f5`.
* **Replay command (~20 min, mostly loading inputs):**
  `python3 -m experiments.claude_v34_local_search_variants`
* **Code:** [`experiments/claude_v34_local_search_variants.py`](../../experiments/claude_v34_local_search_variants.py).
* **Output:** [`run.json`](../../experiments/results/claude-v34-local-search-variants/run.json),
  [`run.jsonl`](../../experiments/results/claude-v34-local-search-variants/run.jsonl).

## Setup

* **Inputs.** The 50 SAT sources V27 did not decide on every seed: F114's
  15 remaining SAT unknowns and V13's missed SAT presentations.
* **Budget.** Each variant runs **alone** under the 10 s `trial()` budget,
  with **no F114 route in front**. Seeds 0, 1 and 2. Every model is checked
  on the original clauses.
* **Variants:**
  * WalkSAT with noise 0.2, 0.35, 0.5 and 0.6;
  * probSAT (break-only, polynomial, cb = 2.06).

## Results

| variant | solved on all 3 seeds | median CPU |
|---|---:|---:|
| WalkSAT 0.2 | **50 / 50** | 0.009 s |
| WalkSAT 0.35 | **50 / 50** | 0.005 s |
| WalkSAT 0.5 | **50 / 50** | 0.004 s |
| WalkSAT 0.6 | **50 / 50** | 0.004 s |
| probSAT | **50 / 50** | 0.004 s |

## Reading

* **Every variant solves every source in milliseconds.** The sources V27
  missed are not hard for local search.
* **V27's misses came from where the step sat.** V27 ran WalkSAT *after*
  F114's route, which on these sources uses most or all of the 10 s budget
  before declining.
* **Order matters more than the variant.** Like V38's CDCL, local search
  belongs at the front of the dispatch, with a small fixed slice (well
  under a second suffices here), not in the leftover budget.
* **No variant is needed beyond V27's WalkSAT (noise 0.5).**
