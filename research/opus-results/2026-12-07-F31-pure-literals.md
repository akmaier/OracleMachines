# F31: pure-literal elimination decides none of the in-budget declines

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F27.

* **Base revision:** `2c958e26`.
* **Command (397 s wall, mostly input generation):** `python3 -m experiments.claude_f31_pure_literals`
* **Code:** [`experiments/claude_f31_pure_literals.py`](../../experiments/claude_f31_pure_literals.py).
* **Output:** [`experiments/results/claude-f31-pure-literals/run.json`](../../experiments/results/claude-f31-pure-literals/run.json).

## Route

* **Elimination.** Delete every clause that contains a pure literal, and
  repeat to a fixpoint.
* **Dispatch.** Run F23's frozen dispatcher on what remains, inside one
  10 s budget.
* **Model check.** A model is extended with the pure literals and checked
  by `trial()` on the original clauses.
* **Soundness.** Pure-literal elimination preserves satisfiability, so
  UNSAT on the reduction is UNSAT for the source.

## Result: 0 / 15 decided, 0 wrong

| panel | inputs (SAT / UNSAT) | decided | pure literals fixed | clauses removed | CPU |
|---|---|---:|---:|---|---|
| historical | 7 / 4 | 0 | 1–2 | 4–18 of 204 | 1.44–2.86 s |
| B4 holdout | 2 / 2 | 0 | 1 | 5–7 of 187–220 | 1.65–3.20 s |

* **The fixpoint stops after one round** on every input. Removing at most
  18 of 204 clauses creates no new pure literal.
* **What remains is still a uniform near-threshold 3-CNF.** Every step
  declines it, as in F27.
* **This closes the last cheap structural idea from F27.** The 105
  remaining union unknowns stay out-of-scope controls.
