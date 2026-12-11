# X73: choose the counter without building both: half the build at almost the same lines

Written by Opus (Claude Opus 5.5) on 2026-12-12 for todo.md task X73 (growing-family bound, after X66).

## Arms (`experiments/claude_x73_counter_choice.py`)

* **Per shape class**, each arm is followed by X54's trimming, and every certificate is checked by `verify_certificate_v4.py`:
  * **both:** X66 as is; V89 CDCL with the sequential and with the tree counter, keep the shorter.
  * **tree:** the tree counter only.
  * **probe:** both counters for 0.5 s each (V93 slices). Keep the one that finished, or the shorter if both did; if neither did, build the tree counter.
* **Inputs.** X66's 35 sources, bytes unchanged. Each source and arm runs in a fresh process with RLIMIT_CPU = 120 s.
* **Command:** `python3 -m experiments.claude_x73_counter_choice W6DIR W24DIR W94DIR W114DIR`
* **Environment note.** The first two runs failed at import in every worker. The scratchpad venv (created 2026-12-07) had lost its files to /tmp cleanup, first networkx and then z3.
  * The venv was rebuilt (`venv2`: Python 3.15.1, networkx 3.7, z3-solver 5.5.0), and a smoke test passed before the reported run.
  * Results before 2026-12-12 used the old venv. Its z3 version is not recorded.

## Result: 35 / 35 verified in every arm, 0 rejected

| arm | median build CPU vs both | median lines vs both | lines > 1.1× both | build + verify ≤ 10 s |
|---|---|---|---|---|
| both (X66) | 1 | 1 | — | 12 |
| **tree** | **0.48** | 1.00 | 5 | **25** |
| probe | 0.57 | 1.00 | 2 | 24 |

* **Tree only halves the build** and gives identical lines on 30 / 35 sources.
  * Examples: totalizer 5_32 drops from 10.4 to 1.8 s, and Sinz 4_64 from 19.2 to 9.4 s.
  * It is worse on 5:
    * `wphp_4_5`: 7,868 vs 6,034 lines;
    * `bubble_4_48_0_renamed`: 7,549 vs 6,308;
    * the three `w76_mixed`, where the sequential counter is shorter, e.g. 698 vs 448 lines at n = 64.
* **The probe recovers the w76_mixed choice** (sequential, same lines as both) at about 1 s of extra probing.
  * It misses `wphp_4_5` and `bubble_4_48_0_renamed`: neither counter finishes in 0.5 s there, so it defaults to tree.
* **Within 10 s:** both 12, tree 25, probe 24. Skipping the second CDCL run is the main lever for the one-clock policy.

## Consequence

* **Use the tree counter by default** for the shape route, at about half X66's build cost.
* **Use a 0.5 s probe** when the classes are small, as with w76_mixed, where both probes finish.
* The line cost of picking wrong is at most 1.6× here, and it never affects soundness.

## Files

* Code: `experiments/claude_x73_counter_choice.py`
* Result: `experiments/results/x73-counter-choice/run.json`
