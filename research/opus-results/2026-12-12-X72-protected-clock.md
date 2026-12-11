# X72: protect v67's clock after pair-first instead of filtering

Written by Opus (Claude Opus 5.5) on 2026-12-12 for todo.md task X72 (SAT witness, after X59 / X68).

## Rule (`experiments/claude_x72_protected_clock.py`)

* **Problem.** X68's coverage guard declined pair-first on low-coverage sources: candidate pigeon class variable-disjoint and covering < 5 % of variables. It fixed X59's loss but lost `net_sorting_3_32_renamed`.
* **Rule.** Such sources are no longer declined. Their pair-first `pair` slice is cut from 5.5 s to **3.0 s**; `any` is unchanged at 1.0 s. Every other source runs exactly as in X59.
* **Scope.** On every prepared panel, X68's scan flagged only 3 sources: 1 of 246 sat-shaped W6 sources and 2 of 36 X26 sources. The rule cannot change anything else.
* **Implementation.** An in-process patch of X59's worker (X59's files unchanged, hashes checked).
* **Paired design.** Paired with X59's worker on the 3 flagged sources, interleaved, 5 repeats, in venv2.
* **Command:** `python3 -m experiments.claude_x72_protected_clock SCRATCH`

## Result

| source | X59 | X68 guard | **X72 (3.0 s slice)** | X72 route and CPU |
|---|---|---|---|---|
| sched_adder_4_400 (W6, SAT) | 0 / 5 | 5 / 5 | **5 / 5** | v67, 7.8 s |
| net_sorting_3_32_original (X26) | 5 / 5 | 5 / 5 | **5 / 5** | pair-first, 2.7–2.8 s |
| net_sorting_3_32_renamed (X26) | 5 / 5 | 0 / 5 | **5 / 5** | pair-first, 2.7 s |

* **X72 keeps both wins: 15 / 15 against X59's 10 / 15 and X68's 10 / 15, with 0 wrong.**
  * `sched_adder_4_400`: pair-first gives up after 3.0 + 1.0 s, and v67 then finishes at 7.8 s.
  * The sorting networks still get pair-first, which finishes in 2.7 s, within the shortened slice.
* **The lesson from X68 holds.** Pair-first's success cannot be predicted from coverage, but its cost can be bounded. A shorter slice on doubtful sources costs nothing when pair-first is fast, and it returns the clock when pair-first fails.

## Consequence

* **Fold the 3.0 s low-coverage slice into the next frozen combined policy,** together with X74's P3 admission and 5 s shape slice, and X73's tree counter.
* On the evidence so far this removes X59's only loss with no new loss. The panel scan shows the rule touches only these 3 sources.

## Files

* Code: `experiments/claude_x72_protected_clock.py`
* Result: `experiments/results/x72-protected-clock/run.json`
