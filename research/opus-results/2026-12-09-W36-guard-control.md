# W36: negative control for W26's refinement guard

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W36.

* **Code:** [`experiments/claude_w36_guard_control.py`](../../experiments/claude_w36_guard_control.py).
* **Output:** [`run.json`](../../experiments/results/w36-guard-control/run.json).
* **Replay:** `python3 -m experiments.claude_w36_guard_control` (about 3 min).

## Premise and construction

**Premise (W26).** When first-occurrence keys outnumber cheap profiles,
clause order has split isomorphic components, so refinement pays off.

**Construction.** Weak PHP UNSAT in which hole j's at-most-k encoder is Sinz
over the pigeons in order for even j, and in **reversed order** for odd j.

* Both encoders are correct and have identical clause-length profiles.
* The two kinds of component are isomorphic only by permuting hole
  variables. V74's classes fix hole variables by position, so they never
  merge, however the clauses are ordered.
* The guard therefore fires, and refinement cannot help: **pure cost by
  design**.

**Control.** All-forward Sinz.

**Sizes and arms.** k = 2, 3 and n = 8, 16, 32, in original order and one
shuffle. The arms are V81's capacity step with no refinement (V81), with
refinement always (W13), and with the guard (W26), at 10 CPU s each.

## Results (0 wrong)

| construction | guard refines | V81 | W13 | W26 | CPU V81 / W13 / W26 |
|---|---|---|---|---|---|
| forward, original | 0 / 6 | 6 | 6 | 6 | 0.5 / 1.4 / 0.7 s |
| forward, shuffled | 6 / 6 | 6 | 6 | 6 | 10.0 / 1.4 / 1.7 s |
| **alternating, original** | **6 / 6** | 6 | 6 | 6 | **2.8 / 4.6 / 4.8 s** |
| alternating, shuffled | 6 / 6 | 5 | 6 | 6 | 22.1 / 4.6 / 4.9 s |

## Findings

**The premise is false in general.** On the alternating originals the guard
fires on all 6. By construction, the refinement cannot reduce the classes;
the run's hole counter counts holes, not classes, so this was not measured
directly. The overhead
is about 1.7× V81's CPU, 2.8 → 4.8 s, the same order as W13's
unconditional cost.

**No decision is lost at these sizes.** Near the limit, a false-positive
refinement would cost decisions as in W13 / W27.

**The guard is still right where it matters.**

* On forward originals it does not fire.
* On shuffles it fires and pays off: V81 10.0 s → 1.7 s, and 22.1 s → 4.9 s
  with one extra decision.

**Possible tightening (not tested).** Fire only if some pair of components
with equal profiles also has equal hole-literal occurrence signatures after
sorting. The hypothesis is that reversed-order Sinz differs in where the register
chain starts.
