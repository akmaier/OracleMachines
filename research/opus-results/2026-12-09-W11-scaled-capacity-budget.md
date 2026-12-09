# W11: hole-size-scaled capacity budget

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W11.
Base commit: `d314ec44`.

* **Code:** [`experiments/claude_w11_scaled_capacity_budget.py`](../../experiments/claude_w11_scaled_capacity_budget.py).
* **Output:** [`run.json`](../../experiments/results/w11-scaled-capacity-budget/run.json).
* **Replay:** `python3 -m experiments.claude_w11_scaled_capacity_budget`.

## Setup

Both arms use V67's order and gate; only the capacity step's budget
differs.

* **fixed:** 2 s, as in V67.
* **scaled:** min(8, 0.5 + 0.004 · H) s, where H is the number of hole
  variables.

The inputs are every gated V67 input that V67 decided by capacity or CDCL,
or left undecided: 687 unique sources, 10 CPU s each.

## Results (0 wrong)

| truth | n | fixed | scaled | gained | lost | CPU on inputs both decide |
|---|---|---|---|---|---|---|
| SAT | 411 | 354 | 354 | 0 | 0 | 523.8 s → 507.2 s |
| UNSAT | 276 | 233 | **227** | **0** | **6** | 318.4 s → 332.3 s |

## The test did not measure what it was designed to

**H was computed wrongly.** It used W5's recorder, which counts variables
only in holes whose capacity V74 actually computes, that is, one
representative per isomorphism class (W12).

* On the 42 undecided UNSAT inputs, H is 0 for most and at most 324.
* So the scaled budget was 0.5–1.8 s, *below* the fixed 2 s, almost
  everywhere.
* The 6 losses are exactly such inputs:
  * `wphp_subset_4_4`, H = 17;
  * `wphp_2_16`, H = 33;
  * `wphp_bubble_4_16`, H = 65;
  * `wphp_sinz_3_32`, H = 97;
  * two V69 timetabling inputs, H ≈ 240.

  Each was decided at 2.2–7.1 s by the fixed arm.
* With H counted over all recognized hole components, the budgets would
  have been larger; how much was not measured. The idea itself was not
  tested.

**W5's comparison was also not like for like.** Its "capacity alone"
decides 32 of 47 UNSAT misses, but that arm was V81: greedy start plus
fallback. V67's capacity step uses V68's upward search. A larger budget
for V67's step is therefore not what W5 measured.

## Conclusion

* No gain from this budget formula as implemented.
* The supported change is the one V93 already identified: use `V81.route`,
  with its fallback, as the capacity step.
* If a scaled budget is still wanted, count H over all components, and
  test it on that step rather than V67's.
