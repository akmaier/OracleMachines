# W74: load sensitivity of budget-edge decisions (negative control)

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W74.

## Setup

* **Inputs** (seed 74074, from W34's frozen run):
  * 60 rows that W34 decided with recorded CPU in [7, 10] s (**edge**);
  * 60 rows decided in under 2 s (**fast**).
* **Route:** W34's frozen route (manifest hashes checked), under trial() at 10 CPU s, in-process.
* **Repeats and load:** 3 repeats per input at each of three load levels. A level means 1, 6 or 12 concurrent jobs: the measured process plus 0, 5 or 11 CPU-burning processes.
* **Machine:** 10 physical / 20 logical cores, with outside load from other sessions. The 1-minute load average at each level was 3.0, 5.5 and 9.6.
* **Scale:** 1,080 trials, 0 wrong, 0 races.
* **Command:** `python3 -m experiments.claude_w74_load_sensitivity`

## Result

| group, jobs | runs | decided | inputs flipping between repeats | inputs never decided | CPU vs W34's recorded CPU (median ratio) |
|---|---|---|---|---|---|
| edge, 1 | 180 | **180** | 0 | 0 | 0.58 |
| edge, 6 | 180 | 178 | 1 | 0 | 0.64 |
| edge, 12 | 180 | **161** | 2 | **5** | 0.78 |
| fast, 1 | 180 | 180 | 0 | 0 | 1.00 |
| fast, 6 | 180 | 180 | 0 | 0 | 1.05 |
| fast, 12 | 180 | 180 | 0 | 0 | **1.40** |

* Across all 9 runs per input, **7 of the 60 edge inputs flip at least once**. **0 of the 60 fast inputs** do.
* Wall time / CPU stays at about 1.00. So the slowdown is in the process's own **CPU time**, not in scheduling delay. Contention for cores, caches and memory bandwidth (and SMT siblings) inflates the CPU charged per unit of work.

## Findings

* **CPU time under trial() is load-dependent.**
  * From 1 to 12 concurrent jobs, the same work costs **1.40×** the CPU (fast group).
  * An input that needs 7–10 s at low load needs 10–14 s at high load, and is lost.
  * At 12 jobs, 19 of 180 edge runs are lost, and 5 edge inputs are never decided in any of the three repeats.
* **W34's own recorded CPU was itself taken under load.** At 1 job, the edge rows now need only 0.58× their recorded CPU, which explains why W67's rerun of W34 decided 32 more rows (86 flips).
* **Rule for comparisons across runs.**
  1. Decisions whose recorded CPU is below about 10 s / 1.4 ≈ **7 s** should be load-stable on this machine up to 12 jobs. This is measured only for rows below 2 s (0 flips in 540 runs). For rows between 2 and 7 s it is inferred from the 1.4× inflation, not measured.
  2. Decisions at 7–10 s are **load-sensitive**. A comparison involving them is valid only when the arms are **paired and interleaved in the same process** (as in W67 / X17), or rerun under the same recorded load.
  3. Cross-run totals (W37b vs W58, W34 vs W67's w34 arm, X1's ledger against W6's) should report the number of edge decisions. They should treat differences smaller than that number as noise.
* **Earlier comparisons that need paired reruns.** Any reported cross-run gain or loss that is not larger than the edge population:
  * W37b → W58's −25 (as W58 suspected);
  * W67's −6 unique sources, compared with W34's own run (already reported as noise);
  * X1 / X18 / X22 differences of 11–22 sources between separate cold runs, where the policies ran in separate processes at different times. These should be read with ± the number of edge sources (X33 proposes a rule).

## Files

* Code: `experiments/claude_w74_load_sensitivity.py`
* Results: `experiments/results/w74-load-sensitivity/run.jsonl` (per trial: level, repeat, decided, CPU, wall, load average) and `run.json` (summary)
