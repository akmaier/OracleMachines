# F70: filter and backtrack instead of the full joint-state product

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F69.

* **Base revision:** `0e566373`.
* **Replay command (~15 min):** `python3 -m experiments.claude_f70_state_search`
* **Code:** [`experiments/claude_f70_state_search.py`](../../experiments/claude_f70_state_search.py).
* **Output:** [`run.json`](../../experiments/results/claude-f70-state-search/run.json).
* **Load.** F66's run was going at the same time; both arms of the
  production comparison ran back to back per input.

## Change

`search()` returns the first combination, in `product(*states)` order, that
keeps every cross table, or `None`.

* **Why "kept" is easy to test.** `kept_ok` is False for a group none of
  whose ports lie in the table, so a table is kept iff some group touching
  it keeps it.
* **Step 1: pairwise filter.** Over cross tables that touch exactly two
  groups, a state is dropped only if it is in no consistent pair. Such a
  state is in no solution, so the first solution is unchanged.
* **Step 2: depth-first search.** Groups go in index order and states in
  list order. A partial assignment is rejected as soon as some cross table
  whose groups are all assigned is kept by none of them. A lexicographic
  DFS returns the product's first solution.
* **Where it plugs in.** `state_groups_step` is F66's pruned group step
  with only the product loop replaced. It is built from F66's source;
  F66's file is not changed.

## Results

**Chosen joint state: identical on all 506 inputs with at least 2 captured
groups.** These are F59's 1,129 inputs plus F62's 40 g = 9. A state was
found in 343 of them and correctly none in 163. The other 663 inputs have
fewer than 2 groups and were skipped.

**Enumeration CPU on F69's UNSAT inputs (no joint state exists):**

| set | inputs | product total / max | search total / max |
|---|---:|---:|---:|
| g = 7 | 11 | 0.61 s / 0.074 s | 0.002 s / 0.0002 s |
| g = 8 | 12 | 2.62 s / 0.306 s | 0.003 s / 0.0003 s |
| g = 9 | 10 | 11.18 s / 1.377 s | 0.006 s / 0.0028 s |

This covers g9_17, g9_24 and g9_37, where the pairwise filter removes
nothing. Backtracking settles them in at most 3 ms.

**F62's 40 g = 9 inputs through the production route (cap 512, 10 s, verdicts
checked by `trial()`):**

| | F66 pruning | F66 + F70 |
|---|---|---|
| SAT | 30 / 30, max 2.26 s | 30 / 30, max 1.70 s |
| UNSAT decided | 9 / 10, 3.32–6.37 s | 9 / 10, **2.04–5.40 s** |
| budget stop | g9_39 | g9_39 |

* **F70 saves 0.9–1.3 s per g = 9 UNSAT input**, exactly the enumeration
  cost F69 measured. Without either change (F62), these took 8.1–9.5 s.
* **g9_39 still stops on the budget.** F66 prunes none of its 512 covers:
  none of its kernels contains the empty clause. Its group step alone
  takes about 9.4 s, so it needs a per-kernel lever, not pruning.
  F63's distinct-kernel count suggests the next one: incremental kernel
  construction or a cheaper refutation of the non-trivial kernels.

## Reading

* F70 removes the 4^(g−1) term entirely, at no cost in behaviour (the same
  state is chosen everywhere).
* Together with F66, 9 of 10 g = 9 UNSAT inputs now finish with at least
  4.6 s to spare. g9_39 marks the remaining hard case: a split with no
  prunable covers.
