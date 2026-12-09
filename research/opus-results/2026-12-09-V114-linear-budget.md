# V114: a CPU budget for the linear step

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V114.

* **Code:** [`experiments/claude_v114_linear_budget.py`](../../experiments/claude_v114_linear_budget.py).
* **Output:** [`run.json`](../../experiments/results/claude-v114-linear-budget/run.json).
* **Replay (about 3 min):** `python3 -m experiments.claude_v114_linear_budget`.

**Problem.** [V113](2026-12-09-V113-3lin-scaling.md) showed that declining
a satisfiable 3-LIN input costs the full elimination, up to the whole 10 s
budget.

**Change.** `linear_modq` now runs inside V93's nested-timer slice
(`run_slice`) with a budget B. UNSAT instances still exit as soon as the
elimination meets 0 = nonzero. The inputs are V113's: q = 3 with
n = 200, 400, 1,000 and q = 5 with n = 100, 200, 400, at m / n = 1.5,
with one UNSAT and one planted SAT instance per size.

| budget B | UNSAT decided (of 6) | worst cost declining SAT |
|---|---|---|
| none (V113) | 6 | 10 s (the trial budget) |
| 1 s | 3 | 1.0 s |
| **2 s** | **4** | **2.0 s** |
| 4 s | 4 | 4.0 s |

* With **2 s**, the step decides every UNSAT instance up to n = 400 for
  q = 3 and n = 200 for q = 5. Those are exactly the sizes where CDCL
  starts to fail (V113). It never spends more than 2 s on an input it
  cannot decide.
* The two largest UNSAT instances need 4.4–7.3 s and are lost at 2 s and
  at 4 s alike. They would need the linear step to run before other steps
  with a larger share of the budget, a design choice for V85.
* **Recommendation for V85:** the linear step with B = 2 s, placed after
  the cheap structural steps and before CDCL.
