# F61: load sensitivity of the ten-second CPU budget

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F55.

* **Base revision:** `b904e1c9`.
* **Replay command (~10 min wall):** `python3 -m experiments.claude_f61_load_sensitivity`
* **Code:** [`experiments/claude_f61_load_sensitivity.py`](../../experiments/claude_f61_load_sensitivity.py).
* **Output:** [`run.json`](../../experiments/results/claude-f61-load-sensitivity/run.json).

## Setup

* **Inputs and route.** F55's 12 g = 8 split refutations, run through F59's
  frozen route via `trial()` at the production 10 s budget.
* **Load levels.** Alone, with 4 busy-loop processes, and with 12.
  * Each busy loop is a `python3 -c "while True: pass"` subprocess.
  * A loaded level waits 20 s after starting the loops before it begins
    timing.
* **Repetitions.** 3 per level, so 36 runs per level.
* **What `process_time` measures.** It counts only this process's CPU.
  Any change therefore comes from shared hardware (SMT siblings, caches,
  clock frequency), not from waiting.
* **Machine.** 20 logical cores, with other users' jobs adding a baseline
  load of about 6.

## Results (CPU s per g = 8 refutation through the full route)

| busy loops | load (1 min, before → after) | runs | decided | min | median | max | > 10 s |
|---:|---|---:|---:|---:|---:|---:|---:|
| 0 | 7.0 → 6.1 | 36 | 36 | 4.03 | 4.33 | 4.95 | 0 |
| 4 | 6.0 → 7.7 | 36 | 36 | 3.80 | 4.27 | 4.84 | 0 |
| 12 | 9.1 → 14.8 | 36 | 36 | 4.85 | 5.44 | 5.98 | 0 |

## Reading

* **With 4 busy loops, no effect.** Total load stays below the 10
  physical-core range.
* **With 12 busy loops, about +25 %** (median 4.33 → 5.44 s). Total load of
  about 15–18 forces SMT sharing. Even then the worst run is **5.98 s, a
  margin of 4 s** to the budget.
* **Spread across repetitions** at a fixed load is about ±10 %.
* **Earlier long runs were slower.** In those runs the same refutations
  took longer:
  * F59: 5.03–6.11 s;
  * F55, without F58: 8.07–8.75 s, against 6.6 s standalone.
* **Probable cause of that gap.** The load at those times came from other
  users and was higher at peaks than the levels measured here. That is
  consistent with the +25 % at 12 busy loops plus peaks, but I did not
  control or record per-input load in those runs, so this is not
  established.
* **Practical conclusion.** g = 8 holds a margin of at least 4 s at the
  loads measured here. Freeze timings should record the load average (F59
  does, at start and end).
