# F64: where joint-state SAT time goes at g = 8 and g = 9

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F61.

* **Base revision:** `876e19eb`.
* **Replay command (~5 min):** `python3 -m experiments.claude_f64_sat_profile`
* **Code:** [`experiments/claude_f64_sat_profile.py`](../../experiments/claude_f64_sat_profile.py).
* **Output:** [`run.json`](../../experiments/results/claude-f64-sat-profile/run.json).

## Setup

* **Inputs and routes.**
  * F55's 28 g = 8 SAT inputs through F59's route.
  * F62's 30 g = 9 SAT inputs through F59's route with cap 512.
* **Profiling.** One cProfile per input. The cumulative times are
  aggregated and taken as shares of the profiled total.
* **Profiler overhead.** It roughly doubles absolute times. Unprofiled,
  g = 8 SAT averages 1.76 s (max 1.92 s, F59) and g = 9 SAT averages 1.58 s
  (max 2.04 s, F62). The shares are what count here.
* **Correction during the task.** The first run attributed
  `physical_normalize` and `selector_route` to the router module, which
  only imports them. `selector_route` was then mapped to
  `cnf_selector_projection.py`. `physical_normalize` comes from a third
  module and is not timed separately; its time is inside `layer_route`.

## Shares of the profiled CPU (SAT, decided by the joint state)

| phase | g = 8 | g = 9 |
|---|---:|---:|
| dispatcher front (c3, parity, mixed, R1 order logic before the group step) | 41.0 % | 39.3 % |
| group step (total) | 59.0 % | 60.7 % |
| · group capture (`capture_all`) | 7.2 % | 6.8 % |
| · joint-state enumeration checks (`kept_ok`) | 1.3 % | 4.3 % |
| · forced-state `layer_route` (discover, replay, selector, lift) | 35.7 % | 34.0 % |
| ·· of which `selector_route` | 0.2 % | 0.2 % |
| ·· of which `lift` | 0.5 % | 0.5 % |
| · rest (normalization of the source, structure, covers, state lists) | ~15 % | ~15 % |

## Reading

* **SAT is not the bottleneck.** At 1.6–2.0 s unprofiled, it is far inside
  the budget at g = 8 and g = 9.
* **The front is about 40 % of the time.** Those are the steps the
  dispatcher tries before the group step. On the ordering heuristic, see
  F23: when R1's largest component is at most 128 variables, R1 runs first.
* **The forced-state `layer_route` is about 35 %.** It is a single forced
  layer, not a split, so it does not grow with 2^g.
* **The one term that grows fastest with g is the joint-state
  enumeration.**
  * `product(*states)` runs over up to 4 states per group until one
    satisfies every cross table.
  * `kept_ok` goes from 1.3 % to 4.3 % between g = 8 and g = 9. The search
    stops at the first valid combination, so SAT inputs stay cheap. The
    worst case, no state found before falling through to the split, costs
    4^g checks.
  * This is a possible lever for UNSAT inputs at large g, where every
    combination is tried before the split. It is negligible at g ≤ 9
    today.
