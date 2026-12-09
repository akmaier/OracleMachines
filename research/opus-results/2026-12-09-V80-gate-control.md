# V80: negative control for V67's capacity gate

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V80.

* **Freeze:** [`manifest.json`](../../experiments/results/claude-v80-gate-control/manifest.json)
  (30 instances, seed 20261280), committed in `8c2808ac` before the run.
* **Replay (about 15 min):** `python3 -m experiments.claude_v80_gate_control`.
* **Code:** [`experiments/claude_v80_gate_control.py`](../../experiments/claude_v80_gate_control.py).
* **Output:** [`run.json`](../../experiments/results/claude-v80-gate-control/run.json).

## Premise tested

V67 skips the capacity step when more than 80 % of pigeon variables occur
positively in another clause made only of pigeon variables. This gate is
what keeps the step's cost on F114 low: 100 % there, against at most 64 %
on the capacity panels.

**Attack.** Start from capacity instances that are UNSAT by construction:

* weak PHP with Sinz or totalizer encodings, k = 2, n = 8 and 16;
* V69-style timetabling with no noise, a = 60 and 120.

Then add mixed-sign clauses (x_a ∨ ¬x_b ∨ ¬x_c) over pigeon variables until
the gate's fraction reaches 0.5, 0.7, 0.8, 0.9 or 1.0. Adding clauses keeps
every instance UNSAT.

## Results (10 CPU s each; 0 wrong)

| target fraction | gated step | ungated step (2 s budget) | V67 dispatch |
|---|---|---|---|
| 0.5 (6) | 6 | 6 | 6 |
| 0.7 (6) | 6 | 6 | 6 |
| 0.8 (6) | 3 | 6 | 4 |
| 0.9 (6) | **0** | 6 | 2 |
| 1.0 (6) | **0** | 6 | 2 |

* **The premise fails as expected.** Once the fraction exceeds 0.8, the
  gate drops every instance, although the ungated capacity step decides all
  30, in at most 2.9 s. At exactly 0.8 the rounding of the fraction decides
  which side an instance falls on (0.799 passes, 0.801 does not).
* **V67's dispatch recovers only the timetabling instances**, through CDCL
  in about 2.8 s.
  * All 8 weak-PHP instances at fractions 0.9 and 1.0 are lost, because
    weak PHP is hard for resolution.
  * At 0.8, the two instances with fraction 0.801 (weak PHP, n = 8) are
    lost the same way.
* The noise needed is cheap: about one clause per pigeon variable.

## Consequence

The gate is a statistic of the *noise*, not of the capacity structure, so
an adversary controls it. A replacement should recognize the structure
directly. For example:

* gate on the component level, testing whether a component's
  non-pigeon clauses contain auxiliary variables or complete subset
  families;
* or bound cost by proof attempts per component rather than by a global
  statistic.

F114's components have neither auxiliary variables nor subset families,
which is why the ungated step wasted its time there. This becomes **V82**.
