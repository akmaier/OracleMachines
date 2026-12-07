# F26: more budget does not reach the router-bound unknowns

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F24.

* **Base revision:** `6a60c288`.
* **Command (704 s wall):** `python3 -m experiments.claude_f26_router_budget`
* **Code:** [`experiments/claude_f26_router_budget.py`](../../experiments/claude_f26_router_budget.py).
* **Output:** [`experiments/results/claude-f26-router-budget/run.json`](../../experiments/results/claude-f26-router-budget/run.json).

## Setup

F24's 21 inputs that stop at the 10 s budget inside the cycle-repair
router: 17 from the B4 holdout and 4 historical. I ran F23's frozen
dispatcher on them with the CPU limit raised to 60 s. There is no route
change.

## Result: 0 / 21 decided

| panel | inputs (SAT / UNSAT) | decided | declined within 60 s | CPU to decline |
|---|---|---:|---:|---|
| historical (random_*) | 2 / 2 | 0 | 4 | 12.9–24.4 s |
| B4 holdout (pert_*, rand_*) | 13 / 4 | 0 | 17 | 11.8–21.0 s |

* **No input hits the 60 s limit.** Every one finishes and declines
  between 11.8 and 24.4 s. The 10 s budget was cutting off a decline, not
  a decision.
* **Together with F24, all 105 remaining union unknowns are structural
  declines.** No existing step decides them at any budget up to 60 s.
  Progress on them needs a new recognizer. F27 profiles what they share.
