# W51: negative control for sequential candidate budgeting

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W51.

* **Code:** [`experiments/claude_w51_sequential_control.py`](../../experiments/claude_w51_sequential_control.py).
* **Output:** [`run.json`](../../experiments/results/w51-sequential-control/run.json).
* **Replay:** `python3 -m experiments.claude_w51_sequential_control` (about 1 min).

## Premise and construction

**Premise (W39 / W45).** The first candidate modulus is usually the right
one, so giving it all of the remaining time costs nothing.

**Construction.** A real UNSAT Count_5 (V109's generator, Sinz at-most-one,
n = 51) plus a **satisfiable decoy Count_3** on fresh variables:

* n′ elements, 2n′ random 3-blocks containing a planted partition, 3 | n′;
* n′ = 0 (control), 150, 300 and 600;
* each original and renamed.

Above n′ = 0, 3 is the most common occurrence count. The elimination mod 3
over the decoy's groups then runs long and fails.

**Arms.** W39's blind step with the closure pre-pass, under equal or
sequential budgeting, run alone inside the route's 4 s slice.

## Results (0 wrong)

The rows are the same for original and renamed.

| n′ | candidates | equal | sequential |
|---|---|---|---|
| 0 | [5, 6, 7, 2] | q = 5 in 0.23 s | q = 5 in 0.23 s |
| 150 | **[3, 5, 6, 4]** | q = 5 in 0.33 s | q = 5 in 0.34 s |
| 300 | [3, 5, 6, 7] | q = 5 in 1.0 s | q = 5 in 1.0 s |
| **600** | [3, 4, 5, 6] | **declined** in 2.9 s | **declined** in 4.0 s (the full slice) |

## Findings

**The premise fails once the decoy dominates, but sequential budgeting is
not worse than equal shares here.**

* At n′ ≤ 300 the wrong candidate fails fast, and both policies reach
  q = 5.
* At n′ = 600, q = 5 ranks **third**.
  * Sequential spends the whole slice on q = 3 and q = 4.
  * Equal shares give q = 5 only a third of the slice. Its elimination
    over the decoy's groups is also slow.
  * Both decline.
* The cost difference is the slice: sequential uses all 4 s, equal 2.9 s.
* A rule that ranks candidates by the cost of their elimination would not
  rescue this. The decoy enters every candidate's elimination, because all
  groups are included for every modulus.

## Remedy (untested)

Split the groups into variable-connected components first, and eliminate
per component. The decoy is a separate, satisfiable component, and the
real component's q = 5 elimination is small.
