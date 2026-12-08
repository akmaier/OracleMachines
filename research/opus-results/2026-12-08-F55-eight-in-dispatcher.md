# F55: eight groups inside the dispatcher

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F52.

* **Base revision:** `973b21d9` (with the F52 fix in `f7c38193`).
* **Replay command (~55 CPU min):** `python3 -m experiments.claude_f55_eight_in_dispatcher`
* **Code:** [`experiments/claude_f55_eight_in_dispatcher.py`](../../experiments/claude_f55_eight_in_dispatcher.py).
* **Output:** [`run.jsonl`](../../experiments/results/claude-f55-eight-in-dispatcher/run.jsonl),
  [`run.json`](../../experiments/results/claude-f55-eight-in-dispatcher/run.json).

## Setup

* **Dispatch.** F50's dispatch with F52's memo active for the whole route.
  The memo covers F47 + F48 scan reuse plus per-group discovery and replay
  memoization. The split cap is 256 and the budget 10 CPU s.
* **Correctness check.** `trial()` asserts every verdict and checks every
  model, so a completed run means **0 wrong.**
* **Inputs.**
  * 40 new g = 8 inputs from F18's base and F30's cross-table generator,
    seed 20261216.
  * F54's 1,089, with hashes asserted against F50's rows.
* **Fallback.** F50's recorded status. The 40 g = 8 inputs got fresh
  fallback runs.
* **F52 fix needed to run this.** Inside the full dispatcher, F52's memo
  met `FORCE['ports'] = None` outside the split. It now treats that as
  empty (`f7c38193`). F52's own measurements never hit that path.

## Results

| panel | inputs | decided | UNSAT decided | max decided CPU |
|---|---:|---:|---:|---:|
| eight_groups (new) | 40 | **40** | **12 / 12** (split, 256 kernels each) | 8.75 s |
| seven_groups | 40 | 40 | 11 / 11 | 4.37 s (F50: 6.78 s) |
| six-group panels | 140 | 140 | 41 / 41 | 2.26 s (F50: 3.26 s) |
| all | 1,129 | 1,024 | 217 | 8.75 s |

* **g = 8 is decided inside the dispatcher.**
  * SAT 28 / 28 by the joint state.
  * UNSAT 12 / 12 by the split, at 256 kernels each.
  * The previous portfolio decides none of the 40.
* **Against F50 on 1,089 identical hashes: 0 gained, 0 lost, 0 step
  changes.** The memo in the full route changes no step anywhere. There
  are 21 budget stops, as before.
* **CPU on commonly decided inputs:** 600 → 533 s. Most of the
  dispatcher's time is outside the split.

### The g = 8 timing needs a caveat

* **In the run, the 12 g = 8 refutations took 8.07–8.75 CPU s.** The run
  shared the machine with F54, F56 and other users' jobs (load average
  6–10 on 20 logical cores). On this machine that contention inflates
  process time.
* **Timed alone afterwards**, at similar load and in fresh processes, two
  of the same inputs took **6.55 and 6.60 s** (g8_6, g8_7).
* So g = 8 fits the 10 s budget, but with only 1.3–3.4 s to spare.
* The F52 projection (5.3 s for the split plus about 1.2 s of front steps,
  6.5 s total) matches the standalone timing.
* **F58** (hoisting replay's cover-independent prefix) measured 1.54× on
  g7_0 in its smoke test. It is the margin for g = 8 and the
  precondition for g = 9.

## Union (1,129 inputs)

| | direct-only (SAT + UNSAT) | overlap | fallback-only | unknown |
|---|---:|---:|---:|---:|
| F54 (1,089) | 356 + 168 | 423 + 37 | 0 | 74 + 31 |
| **F55 (1,129)** | **384 + 180** | 423 + 37 | 0 | 74 + 31 |

* **Follow-ups.**
  * F57 certifies the 12 g = 8 split refutations.
  * F58 measures the prefix hoist on g = 7 and g = 8.
