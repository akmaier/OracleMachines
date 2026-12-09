# W53: per-component elimination in the blind eo_modq step

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W53.

* **Code:** [`experiments/claude_w53_component_elimination.py`](../../experiments/claude_w53_component_elimination.py).
* **Output:** [`run.json`](../../experiments/results/w53-component-elimination/run.json).
* **Replay:** `python3 -m experiments.claude_w53_component_elimination`.

## Change

In W51, a satisfiable decoy Count_3 beside a real Count_5 made 3 the top
candidate and slowed every elimination. Both budgeting policies declined at
a decoy size of n′ = 600.

W53 splits the groups (closure pre-pass, plain groups and units) into
**variable-connected components**. For each component, smallest first, it
eliminates with that component's own candidate moduli under sequential
budgeting.

**Sound.** A certificate over a subset of groups is checked like any other.

**Arms.** equal / sequential (W39) / component, each inside W8b's route with
a 4 s step slice, 10 CPU s per arm.

## Results (0 wrong, 0 SAT certified)

Each cell gives inputs decided, then total CPU.

| set | n | equal | sequential | **component** |
|---|---|---|---|---|
| **W51 decoys** (n′ = 0 … 1,200, original + renamed) | 10 | 8 · 21 s | 6 · 21 s | **10** · **6.5 s** |
| W35 fresh | 120 | 32 | 42 | **44** |
| V104 | 60 | 36 | 36 | 36 |
| V109 | 96 | 48 | 48 | 48 |
| W8b fresh | 80 | 40 | 40 | 40 |
| controls | 300 | 22 · 439 s, 20 > 5 s | 24 · 438 s, 20 > 5 s | 23 · 465 s, 31 > 5 s |

## Findings

* **Per-component elimination removes W51's failure mode.**
  * All 10 decoy inputs are decided, including n′ = 600 and 1,200.
  * Total CPU is 6.5 s, against 21 s for the budgeting policies.
* **It also adds 2 on W35's fresh panel** (42 → 44) and changes nothing on
  the structured families.
* **Controls:** −1 against sequential (g6_33 and f3d_g8_29 lost, 1
  gained), with +6 % CPU and 11 more inputs over 5 s.
  * The likely cause is the extra component scan on inputs with many small
    components. It was not profiled.
* **Inside the route, equal shares beat sequential on the decoys, 8 vs 6.**
  * With the decoy, sequential spends the whole slice on the wrong first
    modulus.
  * Per-component elimination makes the order irrelevant, because the decoy
    is its own component.

## Recommendation

Use per-component elimination, with sequential budgeting within each
component, in the blind eo_modq step after W34. It was not in W34's freeze.
Its control cost should be checked, along with whether a component-count
cap removes it.
