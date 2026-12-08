# V27: checked local search for the SAT residue

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V27.

* **Base revision:** `3947dc1a`.
* **Replay command (~3 h):** `python3 -m experiments.claude_v27_local_search`
* **Code:** [`experiments/claude_v27_local_search.py`](../../experiments/claude_v27_local_search.py).
* **Output:** [`run.json`](../../experiments/results/claude-v27-local-search/run.json),
  [`run.jsonl`](../../experiments/results/claude-v27-local-search/run.jsonl).

## Step

**WalkSAT** runs after F114's route declines, inside the same 10 s
`trial()` budget.
* It updates true-literal counts per clause incrementally, keeps the list
  of unsatisfied clauses, and uses noise 0.5 with a break-count greedy
  move.
* It restarts every 10n flips and is seeded.
* It decides SAT only. The model is completed with false and checked on
  every original clause. UNSAT is never claimed.

**Coverage of the comparison.** Inputs F114 decides return before the
step, so the step can only gain.

**Seeds.** Each input runs with seeds 0, 1 and 2.

## Results (0 wrong; every model checked)

| panel | SAT inputs F114 does not decide | gained on all 3 seeds | gained on some seed | UNSAT inputs reaching the step | completed declines turned into budget stops |
|---|---:|---:|---:|---:|---:|
| F114 (historical, B4 holdout) | 74 | **59** | 59 | 34 | 25 |
| V3 | 19 | **19** | 19 | 22 | 22 |
| V13 | 55 | **20** | 21 | 58 | 12 |
| V10's random SAT complement | 55 | **55** | 55 | 0 | 0 |

**Gain CPU** (min / median / max): 0.08 / 1.76 / 9.98 s. A few gains
come at the edge of the budget.

**V4's four backdoor gains** (archive 978, 1447, 1410, pert_202_48_2_0)
are all decided here on every seed.

## Reading

* **Local search closes most of the SAT residue.**
  * F114's SAT unknowns drop from 74 to **15**.
  * Every missed V3 SAT presentation and all 55 of V10's sampled SAT
    complement members are decided.
  * The gains are stable across seeds: only 1 V13 source depends on the
    seed.
  * This is far more than V4's depth-2 backdoor (+2 to 4), at comparable
    cost.
* **The cost lands on UNSAT inputs.** Every UNSAT input that reaches the
  step now runs to the budget: 59 completed declines across F114, V3 and
  V13 become budget stops. As in V4, a definite "not mine" becomes a
  timeout.
* **For a freeze**, WalkSAT should come after the proof-carrying UNSAT
  steps (V30), with its budget share bounded. That keeps the 10 s margin
  for inputs it does not decide. V13's near-threshold perturbed SAT
  sources remain the hard part (20 / 55).
