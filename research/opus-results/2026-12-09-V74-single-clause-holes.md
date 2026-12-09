# V74: one-clause subset families vs noise

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V74.

* **Freeze:** [`manifest.json`](../../experiments/results/claude-v74-single-clause-holes/manifest.json)
  (72 instances, seed 20261274), committed in `ff40d639` before the run.
* **Replay (about 1 h):** `python3 -m experiments.claude_v74_single_clause_holes`.
* **Code:** [`experiments/claude_v74_single_clause_holes.py`](../../experiments/claude_v74_single_clause_holes.py).
* **Output:** [`run.json`](../../experiments/results/claude-v74-single-clause-holes/run.json).

## Method

V70 treats an all-negative clause over pigeon variables as noise when one of
its variable pairs occurs only once. That rule also discards a capacity
hole encoded by a single (k+1)-clause, as with a machine of degree k + 1.

V74 runs V70's pass first. If that yields no certificate, a second pass also
accepts single-occurrence all-negative clauses whose variables all lie
outside the holes found in the first pass. `local` remains a subset of the
source, so V68's certificate and checker are unchanged.

## New panel (truth by construction)

Scheduling instances with subset-encoded machines:

* machine degrees are drawn from {k+1, k+2, k+3}, so many machines are
  one-clause families;
* noise adds 0, 1 or 2 random 3-clauses per job;
* UNSAT instances plant an over-subscribed set of jobs;
* SAT instances plant an assignment, and every noise clause is satisfied by
  it.

The panel crosses a = 100, 200, 400, k = 2, 3 and 2 seeds, for 36 UNSAT and
36 SAT instances.

## Results (10 CPU s each; 0 wrong; **0 certificates on SAT inputs**)

| new panel (UNSAT) | V74 | V70 | V48 dispatch |
|---|---|---|---|
| noise 0 (12) | **12** | 11 | 12 |
| noise 1 (12) | **9** | 8 | 12 |
| noise 2 (12) | **6** | 4 | 12 |
| **total (36)** | **27** | 23 | 36 |

| regression (UNSAT) | V74 | V70 (its own run) |
|---|---|---|
| V62's panel (59) | **56** | 55, now including `sched_subset_2_400` |
| V69's panel (36) | 36 | 36 |
| V70's fresh panel (36) | 36 | 36 |

* **The edge case is fixed:** V70's one loss on V62's panel is decided,
  restoring V68's 56. No other panel regresses.
* **This new family is mostly a noise test, not a reach test.** The
  instances are small enough that V48's CDCL decides all 36. V74 still
  misses 9 noisy instances, at a = 100–400 with noise 1–2. With
  subset-only encodings there are no auxiliary variables to anchor the
  components. A noise clause that happens to repeat a pair, or a
  one-clause family that overlaps a covered hole, still confuses the hole
  builder.
* The worst case is 10.05 s, a budget stop on a miss.

**Note on the run's own summary.** The `regression` block in `run.json`
prints V70 as 0 on V69 and the fresh panel. That is a bookkeeping bug: in
V70's rows a SAT and an UNSAT instance share each name, so the SAT row
overwrote the UNSAT one in the lookup. The V70 column above comes from
[V70's own summary](2026-12-09-V70-robust-holes.md) (36 / 36 on both).

## Verdict

V74 supersedes V70 as the capacity step: it is equal or better on every
panel. The remaining weakness is noise on encodings without auxiliary
variables, at sizes where CDCL already succeeds, so it does not limit the
dispatch.
