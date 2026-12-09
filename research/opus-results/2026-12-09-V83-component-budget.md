# V83: per-component budget with greedy start (instead of V67's gate)

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V83.

* **Code:** [`experiments/claude_v83_component_budget.py`](../../experiments/claude_v83_component_budget.py).
* **Output:** [`run.json`](../../experiments/results/claude-v83-component-budget/run.json).
* **Replay:** `python3 -m experiments.claude_v83_component_budget`, about
  6 h.
* **Process notes:**
  * the first run lacked V81's retry for loose greedy capacities and was
    restarted;
  * a second restart added a guard for `trial()`'s cleanup-time timer race.

## Question

[V80](2026-12-09-V80-gate-control.md) showed that cheap noise defeats
V67's fraction gate, and [V82](2026-12-09-V82-structural-gate.md) that a
gate based on the encoding's form cannot separate F114's group sources.
The alternative tested here has **no gate**. Each component's capacity
search uses V81's greedy start, with a retry, under its own CPU budget of
0.1, 0.2 or 0.5 s. The whole step keeps the 2 s cap.

## Results (10 CPU s each; 0 wrong; 0 SAT certificates in every variant)

| UNSAT panel | budget 0.1 s | 0.2 s | 0.5 s | V67's gated step |
|---|---|---|---|---|
| V62 (59) | 49 | 54 | 55 | 51 |
| V72 (64) | 46 | 52 | **58** | 55 |
| V69 (36) | 30 | 35 | 36 | 36 |
| V70 fresh (36) | 31 | 32 | 36 | 36 |
| V74 (36) | 27 | 27 | 27 | 27 |
| **V80, adversarial noise (30)** | **30** | **30** | **30** | **15** |

| V38's 2,218 controls | budget 0.1 s | 0.2 s | 0.5 s | V67's gate (measured in V67) |
|---|---|---|---|---|
| decided | 0 | 0 | 0 | 0 |
| inputs over 1 s | **974** | 1,178 | 1,176 | **14** |
| max CPU | 10.0 s | 10.0 s | 10.8 s | 2.4 s |
| total CPU | 4,710 s | 5,073 s | 5,338 s | 69 s |

## Verdict: the gate stays

* **Without the gate, F114 costs about 1 s per input or more, whatever the
  budget.** Median control CPU is 0.81 s even at a 0.1 s per-component
  budget. The per-component budget only bounds the proof attempts, while
  component building and the greedy pass (V81) run outside it and are
  expensive on F114's large, counter-like components (V82).
* **The ungated step is more robust.** It decides V80's adversarial noise
  (30 / 30 against the gate's 15) and gains on V72 with 0.5 s. But it
  would tax every F114 input by 1–10 s, which V48 showed starves CDCL.
* **For V85:** keep V67's fraction gate with the 2 s step budget, and add
  V81's greedy start. V80's noise weakness remains documented. A cheap
  gate that is also robust against noise is an open problem.
