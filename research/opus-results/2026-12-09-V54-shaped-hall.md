# V54: shape-checked Hall candidates under growing noise

Written by Opus (Claude Opus 5.5), 2026-12-09, for todo.md task V54.

* **Freeze:** [`manifest.json`](../../experiments/results/claude-v54-shaped-hall/manifest.json)
  (80 instances, seed 20261254), committed in `e2d15de8` before the run.
* **Replay (~1 min):** `python3 -m experiments.claude_v54_shaped_hall`
* **Code:** [`experiments/claude_v54_shaped_hall.py`](../../experiments/claude_v54_shaped_hall.py).
  **Output:** [`run.json`](../../experiments/results/claude-v54-shaped-hall/run.json),
  [`run.jsonl`](../../experiments/results/claude-v54-shaped-hall/run.jsonl).

## Method

V53's filter admits all-positive noise clauses. In a matching CNF every edge
variable occurs positively in exactly one at-least-one clause, and V46's
checker requires the pigeons to be variable-disjoint anyway. V54 therefore
makes the candidate pigeon clauses variable-disjoint before the search:
repeatedly drop the candidate overlapping the most others (ties: the later
clause), then run `V46.find` on exclusions + survivors. A noise clause
overlaps three row clauses; a row clause rarely overlaps more than one noise
clause, so noise is dropped first. The certificate is checked by `V46.check`
against the **full** source, so a wrong drop can only cost a miss.

## Panel (truth by construction)

| family | construction | truth |
|---|---|---|
| noisy[a, r] | V52's planted deficient matching CNF + r·a random 3-clauses over the edge variables | UNSAT (adding clauses keeps UNSAT) |
| sat[a, r] | planted perfect matching + 2 random edges per left vertex + r·a random 3-clauses, each resampled until the planted matching satisfies it | SAT |

a = 50, 100, 200, 400; r = 0.25, 0.5, 1, 2, 4; 2 seeds → 40 + 40.

## Results (10 CPU s per route, `trial()`; 0 wrong, 0 certificates on SAT)

Decided noisy instances (of 2 per cell):

| a \ r | 0.25 | 0.5 | 1 | 2 | 4 |
|---|---|---|---|---|---|
| 50 | V46 1 · V53 2 · **V54 2** | 0 · 2 · **2** | 0 · 2 · **2** | 0 · 1 · **2** | 0 · 0 · **2** |
| 100 | 0 · 2 · **2** | 0 · 2 · **2** | 0 · 1 · **2** | 0 · 0 · **2** | 0 · 0 · **2** |
| 200 | 0 · 2 · **2** | 0 · 2 · **2** | 0 · 1 · **2** | 0 · 0 · **2** | 0 · 0 · **2** |
| 400 | 0 · 2 · **2** | 0 · 2 · **2** | 0 · 1 · **2** | 0 · 0 · **2** | 0 · 0 · **2** |

Totals: **V54 40 / 40**, V53 28 / 40 (fails from r ≈ 1), V46 1 / 40.
No first miss within the panel: V54 holds at four noise clauses per left
vertex. Max V54 CPU 0.14 s (a = 400). SAT controls: 0 / 40 certified by any
route.

## Limits

* The noise is random. Adversarial noise (clauses built only from the
  variables of one row, or copies of row clauses with one literal changed)
  can tie with row clauses in the overlap count and was not tested.
* V38's controls were not re-run here: V54's `find` is V46's, so the
  quadratic cost found by V53 / V55 applies unchanged. V54 should enter a
  dispatch only with V55's faster cover.
