# AC6: Keeping one checked partial matching across restarts does not measurably reduce X241's seed sensitivity. On 2ccd271d… it solves 8 / 10 seeds against 4 / 10, which is not significant at n = 10. On 20 fresh siblings it solves 165 / 200 against 160 / 200; it does better on 6 sources and worse on 5, and fully seed-robust sources fall from 13 to 11. On failures the kept matching covers only 169–288 of 345 vertices, needs 45–141 augmentations to complete, and the completion violates 34–60 noise clauses. All 338 returned models verify; there are 0 unsound claims

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AC6.

## Method (`experiments/claude_ac6_partial_matching.py`, base `b9554c93`)

**Arms** (same 10 s CPU cap per run, including parse and recognition; nodes reported):

| arm | definition |
|---|---|
| wdeg | X241.solve_wdeg unchanged |
| pm | X241.solve_wdeg plus one transfer rule, frozen before the siblings were drawn |

**The pm transfer rule:**
* Keep **one** partial matching: the singleton assignment of the deepest search state that passed full propagation. Passing means injective, Regin-feasible, and no falsified noise clause; this is the "checked" condition.
* Replace it only by a strictly deeper checked state.
* When branching on a vertex u whose kept value is still in its domain, try that value first; the other values keep X241's random order.
* Variable order, weights, Luby restarts and propagation are X241's.

**Failure record** (both arms): the kept matching is completed by augmenting paths over the root domains. Recorded are the kept depth, the augmentations needed, and the noise clauses the completed assignment falsifies.

**Sources:**

| group | definition | seeds |
|---|---|---|
| target | X253's shaped_hall__sat_345_2_2 (sha256 2ccd271d6c67…, checked) | 10 |
| fresh SAT siblings | 20 × V54.sat_instance(a = 345) + V54.noise(690, model), seed `ac6:sat` | 10 each |
| matched UNSAT controls | 10 × V52.planted(345, deficit 1) + V54.noise(690), seed `ac6:unsat`, as X253 builds them | 3 each |

X151's recognizer declines the UNSAT controls (they have unused right vertices), so the solver gets the generator's edge / noise structure for them.

**Model check:** every returned full assignment is written as a model and verified by verify_model on the original bytes.

**Results files:** `run.jsonl` `37003eee…`, `run.json` `f73fe9e0…`.

## Result

| | wdeg | pm |
|---|---|---|
| target 2ccd271d…, seeds solved | 4 / 10 (median 5.52 s, max 6.51) | **8 / 10** (median 4.90 s, max 8.67) |
| target, median nodes | 1,461 | 801 |
| fresh siblings, runs solved | 160 / 200 | 165 / 200 |
| fresh siblings, seeds solved per source (sorted) | 0, 0, 2, 4, 7, 8, 9, 10 × 13 | 1, 2, 5, 6, 8, 8, 8, 8, 9, 10 × 11 |
| sources solved on all 10 seeds | 13 | 11 |
| sources where this arm solves more seeds (of 21, target included) | 5 | 6 (10 ties) |
| all SAT runs: median / p90 CPU of solved runs | 1.55 / 6.06 s | 1.54 / 5.78 s |
| UNSAT controls | 30 / 30 refuted at the root (matching fails: Hall violation, ≤ 0.04 s) | 30 / 30, same |
| soundness: rejected models / UNSAT claims on SAT / models on UNSAT | 0 / 0 / 0 | 0 / 0 / 0 |

**Failures** (timeouts; kept matching completed by augmentation):

| | wdeg (6 target + 40 fresh) | pm (2 target + 35 fresh) |
|---|---|---|
| kept depth (of 345) | 183–288 | 169–264 |
| augmentations to complete | 45–131 | 49–141 |
| noise clauses violated after completion (of 690) | 34–60 | 35–59 |

## Reading

* **No measurable reduction in seed sensitivity.**
  * On the target, 8 / 10 vs 4 / 10 is suggestive, with half the median nodes, but not significant at n = 10 (Fisher one-sided p ≈ 0.09).
  * On the 20 fresh siblings the arms are indistinguishable: +5 runs, per-source wins 6 vs 5.
  * The number of seed-robust sources goes down (13 → 11): pm smooths the worst sources (no 0 / 10 left) but loses some 10 / 10s.
* **Why the transfer is weak:** a failed run's best checked partial matching is far from any model. It sets 50–85 % of the vertices, needs 45–141 augmenting paths to complete, and its completion violates 34–60 noise clauses. Reusing its values biases the search towards a region that, on these instances, is no closer to the planted matching than a random one.
* **The controls are trivial for both arms:** the planted Hall deficiency is caught by root propagation. They test soundness, not search.
* **Recommendation:** do not adopt the rule. The target's 2× improvement should be re-checked on more seeds before claiming a source-specific effect.

## Files

* Code: `experiments/claude_ac6_partial_matching.py`
* Results: `experiments/results/ac6-partial-matching/run.jsonl`, `run.json`
