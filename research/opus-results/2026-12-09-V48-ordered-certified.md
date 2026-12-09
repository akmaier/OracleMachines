# V48: ordered certified dispatch (twenty-third freeze) — a regression

Written by Opus (Claude Opus 5.5), 2026-12-09, for todo.md task V48.

* **Freeze:** [`manifest.json`](../../experiments/results/claude-v48-ordered-certified/manifest.json)
  (2,333 inputs, route-file hashes), committed before inspection.
* **Replay (~5 h):** `python3 -m experiments.claude_v48_ordered_certified`
* **Code:** [`experiments/claude_v48_ordered_certified.py`](../../experiments/claude_v48_ordered_certified.py).
  **Output:** [`run.json`](../../experiments/results/claude-v48-ordered-certified/run.json),
  [`run.jsonl`](../../experiments/results/claude-v48-ordered-certified/run.jsonl).

Dispatch (one 10 CPU s `trial()` budget): positive counting (V41, 512
seeds) → GF(2), k ≤ 12 (V47) → Hall (V46) → literal counting with pre-pass
(V45) → CDCL with RUP (V36).

## Results (0 wrong; every answer certificate-checked)

| inputs | V48 | V42 (same inputs) |
|---|---|---|
| V42's 2,202 | **1,618** | 2,198 |
| new (V43 46, V45 33, V46 34, V47 18) | 130 / 131 | — |
| total | 1,748 / 2,333 | — |

Decisions by step: CDCL SAT 996, CDCL UNSAT 565, GF(2) 65, positive
counting 68, literal counting 38, Hall 16. Undecided: 585, all budget.

**The freeze regressed by 580 inputs against V42**, all F114 group panels
(six- to ten-group, family 2 / 3): 438 SAT, 142 UNSAT. V48 decides no
input that V42 missed. The new families are decided as in V43–V47 (only
`rand5_50` and V42's four random misses remain).

## Cause (measured after the run)

The 580 lost inputs are **exactly** those on which V53 measured the Hall
search above 1 s (580 / 580). Per-step CPU on 11 sampled lost inputs
(22k–60k clauses, outside `trial()`, 15 s cap):

| step | CPU |
|---|---|
| positive counting (512 seeds) | 0.87–3.42 s |
| GF(2) | 0.09–0.83 s |
| **Hall (V46)** | **4.1 – > 15 s** |
| literal counting | 0.06–0.42 s |
| *V55's fast Hall `find`, full formula* | *0.23–1.69 s* |

V46's quadratic hole cover (V55) exhausts the budget before CDCL starts.
V46's own runs and V47's controls never exercised it on large non-matching
inputs, and the freeze was made before V53 / V55 measured it — the
held-out run did its job. Positive counting at 512 seeds is a second, smaller
cost.

## Consequence

V48 is not adopted; V42 remains the certified dispatch of record. V56 (the
next freeze) replaces the Hall step with V55's identical-output `find`
behind V54's shaping and should also bound the counting step; acceptance
is ≥ V42 on V42's inputs and ≥ V48 on the new ones.
