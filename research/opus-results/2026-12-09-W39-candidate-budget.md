# W39: candidate-moduli budget in the blind eo_modq step

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W39.

* **Code:** [`experiments/claude_w39_candidate_budget.py`](../../experiments/claude_w39_candidate_budget.py).
* **Output:** [`run.json`](../../experiments/results/w39-candidate-budget/run.json).
* **Replay:** `python3 -m experiments.claude_w39_candidate_budget`.

## Diagnosis (from W35's misses)

On fresh encoded Count_q at n = 101 / 201:

* the true q is among the occurrence-count candidates, usually first;
* the elimination with it succeeds. On `q7_sinz_101_0` it takes 0.9 s and
  passes the in-run check.

But W8b's step gives each of up to 4 candidates an **equal share** of its
4 s slice, so the first candidate's 1 s runs out.

## Policies

All three use the closure pre-pass (W19) inside W8b's frozen route, with
10 CPU s per arm.

| policy | budget for candidate i |
|---|---|
| equal | remaining / candidates left (W8b) |
| **sequential** | all of the remaining time |
| first75 | 75 % for the first candidate, then equal shares |

**Process note.** The first run crashed on a timer race in nested
`run_slice`. An inner slice expired during an outer slice's cleanup, which
the sequential policy makes likely. Such a race now counts as a decline,
and the run resumed. This can only understate the sequential policy.

## Results (0 wrong, 0 SAT certified)

| set | UNSAT | equal | **sequential** | first75 |
|---|---|---|---|---|
| W35 fresh (n = 101 / 201) | 60 | 32 | **44** | 40 |
| W8b V104 | 38 | 38 | 38 | 37 |
| W8b V109 | 48 | 48 | 48 | 48 |
| W8b fresh | 40 | 40 | 40 | 40 |
| controls | 94 | 23 | **24** | 23 |

* **Controls CPU:** equal 382 s, sequential 380 s, first75 383 s. Inputs
  over 5 s: 1, **0** and 1.
* **W35 fresh CPU:** equal 175 s, sequential 201 s.

### Sequential on W35 fresh, by q and n

| | n = 101 | n = 201 |
|---|---|---|
| q = 3 | 10 / 10 | 4 / 10 |
| q = 5 | 10 / 10 | 10 / 10 |
| q = 7 | 10 / 10 | 0 / 10 |

## Findings

* **Sequential budgeting recovers 12 of W35's 28 misses** and loses
  nothing: 0 inputs decided by equal and not by sequential. It also does
  not raise control cost.
* **The remaining misses are q = 7 and q = 3 at n = 201.** These are
  probably elimination cost beyond the 4 s step slice itself. That was not
  examined.

## Recommendation

For the next freeze's blind eo_modq step: sequential budgeting with the
closure pre-pass. W40's fallback question is separate.
