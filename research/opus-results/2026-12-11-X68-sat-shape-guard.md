# X68: a stronger sat-shape guard: zero net gain, rejected

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X68 (after X59).

## Guard (`experiments/claude_x68_sat_shape_guard.py`)

* **Rule.** Take X57's candidate pigeon class: the longest clause length L occurring at least L + 1 times.
  * If its clauses are variable-disjoint, they must cover **≥ 5 %** of all variables.
  * Non-disjoint classes keep X57's behaviour, since 21 of X59's pair-first certificates come from such sources.
* **Origin.** The threshold was chosen after looking at W6. `sched_adder_4_400`, X59's single loss, has a class covering 1.9 %, while every pair-first success with a disjoint class covers ≥ 9.3 %. So the guard is tuned on W6 and **must be judged on the other panels**.
* **Step 1:** scan every prepared panel for sat-shaped sources that the guard would decline.
* **Step 2:** a paired comparison on each declined source.
  * Arms: X59's frozen worker against the same worker with `X57.sat_shape` wrapped by the guard (in-process; frozen files unchanged, hashes checked).
  * Interleaved, 5 repeats.

## Result

| panel | sat-shaped | declined by the guard |
|---|---|---|
| W6 (tuning) | 246 | `sched_adder_4_400` |
| W24 | 82 | — |
| W94 | 0 | — |
| X26 | 36 | `net_sorting_3_32_original`, `net_sorting_3_32_renamed` |
| W114 | 0 | — |

| declined source | X59 certified (of 5) | guarded (of 5) |
|---|---|---|
| sched_adder_4_400 (W6) | 0 | **5** (v67, as X1) |
| net_sorting_3_32_original (X26) | 5 | 5 (X1's CDCL finishes at about 7.9 s) |
| net_sorting_3_32_renamed (X26) | 5 | **0** (pair-first at 2.6 s is the only route that solves it) |

* **The guard fixes the W6 source it was tuned on, and loses one held-out X26 source.**
  * The sorting-network encoding has a variable-disjoint candidate class covering under 5 %, but pair-first solves it.
* **Net 0, with 0 wrong.**
* **The clause-length / coverage signal does not separate "PHP-like enough for pair-first" from "not".** Pair-first's success depends on whether the hole oracles have feasible placements, not on the share of pigeon variables.

## Consequence

* **The guard is rejected,** and X59's sat-shape stays as it is.
* **X59's one-source loss is better addressed by ordering than by filtering.** A cheaper alternative is to cap pair-first by the instance's clause count, or to give v67 a protected share of the clock for sources whose candidate class is a small fraction. Either needs its own paired run.

## Files

* Code: `experiments/claude_x68_sat_shape_guard.py`
* Result: `experiments/results/x68-sat-shape-guard/run.json`
