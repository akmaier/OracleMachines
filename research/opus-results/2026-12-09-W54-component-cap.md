# W54: cap for per-component elimination

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W54.

* **Code:** [`experiments/claude_w54_component_cap.py`](../../experiments/claude_w54_component_cap.py).
* **Output:** [`run.json`](../../experiments/results/w54-component-cap/run.json).
* **Replay:** `python3 -m experiments.claude_w54_component_cap`.

## Setup

**Variants of W53's step.** Components without a candidate modulus are
skipped. Within a component, budgeting is sequential.

| variant | components tried |
|---|---|
| cap2s | at most 2, smallest first |
| cap4s | at most 4, smallest first |
| cap2l | at most 2, largest first |

**Inputs:** W53's 676, run inside W8b's route.

**Comparators:** W53's recorded sequential and uncapped component arms.
These were run at a different time, so CPU comparisons across the two runs
carry some machine-load noise.

## Results (0 wrong, 0 SAT certified)

Each cell gives inputs decided, then total CPU.

| set | n | sequential | component | cap2s | **cap4s** | cap2l |
|---|---|---|---|---|---|---|
| W51 decoys | 10 | 6 | 10 | 10 | **10** | 6 |
| W35 fresh | 120 | 42 | 44 | 43 | **43** | 44 |
| V104 | 60 | 36 | 36 | 38 | **38** | 38 |
| V109 | 96 | 48 | 48 | 48 | **48** | 48 |
| W8b fresh | 80 | 40 | 40 | 40 | **40** | 40 |
| **controls** | 300 | 24 · 438 s, 20 > 5 s | 23 · 465 s, 31 > 5 s | **17** · 392 s, 0 > 5 s | **22** · 405 s, **3** > 5 s | 24 · 394 s, 1 > 5 s |

## Findings

**cap4s is the best trade.**

* It keeps every structured gain of the uncapped component step: all 10
  decoys and V109 48 / 48.
* It adds 2 on V104.
* It cuts controls over 5 s from 31 to 3, and CPU from 465 s to 405 s.
* It costs 1 control decision against the uncapped arm (23 → 22).

**The other caps fail one way or the other.**

* **cap2s** loses 6 controls. Presumably those decisions need a third or
  fourth component; this was not checked per input.
* **cap2l**, largest first, loses W51's decoys again, because the decoy is
  the largest component.

## Recommendation

Use **cap4s**: per-component elimination with at most 4 components,
smallest first, and sequential budgeting within each. This goes in the
blind eo_modq step after W34.
