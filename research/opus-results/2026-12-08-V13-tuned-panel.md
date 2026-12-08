# V13: a held-out, threshold-tuned separator panel

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V13.

* **Base revision:** `afae9f9e`.
* **Freeze commit:** `135642ef`, holding
  [`manifest.json`](../../experiments/results/claude-v13-tuned-panel/manifest.json)
  (seed 20261210). It was committed before any answer was computed.
* **Replay command (~30 min):** `python3 -m experiments.claude_v13_tuned_panel`
* **Code:** [`experiments/claude_v13_tuned_panel.py`](../../experiments/claude_v13_tuned_panel.py).
* **Output:** [`run.json`](../../experiments/results/claude-v13-tuned-panel/run.json).
* **Pilot:** [`pilot.py`](../../experiments/results/claude-v13-tuned-panel/pilot.py)
  and [`pilot.json`](../../experiments/results/claude-v13-tuned-panel/pilot.json),
  run with the separate seed 777.
* **Load average:** 5.0–6.7.

## Design

* **Generators.** V3's sepchain (separator width 2) and portstar
  (2 ports per group).
* **Ratios.** Each family size got the ratio that put it near 50 % SAT in
  the pilot (12 sources per cell, Z3):
  * sepchain k = 4, 8, 16, 32: 3.6, 3.2, 3.2, 2.9;
  * portstar g = 4, 8, 12: 3.9, 3.7, 3.4.
* **Bases.** 8 per family size, each also perturbed with V3's cross-block
  clauses.
* **Controls.** Random 3-CNF at 3.5 and 5.0, planted 4.26, PHP.
* **Presentations.** Every source is given canonically and in one signed
  shuffle.
* **Exclusions.** 2 bases (PHP(5,4) and PHP(6,5), shared with V3) were
  excluded, which leaves 124 bases and 248 presentations.
* **Route and truth.** F114's frozen route with route-file hashes asserted,
  10 CPU s per input, truth by Z3.

## Results (unique sources: decided in both presentations / one / none)

| family | vars (max) | SAT | UNSAT | budget stops (of 16) | deciding step |
|---|---:|---|---|---:|---|
| sepchain_k4 | 46 | 6 / 0 / 0 | 2 / 0 / 0 | 0 | r1_separator (max 0.22 s) |
| sepchain_k8 | 94 | 5 / 0 / 0 | 3 / 0 / 0 | 0 | r1_separator (max 2.2 s) |
| **sepchain_k16** | 190 | **0 / 0 / 3** | **0 / 2 / 3** | **14** | cycle router (2 presentations) |
| **sepchain_k32** | 382 | **0 / 0 / 2** | **0 / 0 / 6** | **16** | – |
| portstar_g4 | 32 | 3 / 0 / 0 | 5 / 0 / 0 | 0 | r1_separator |
| portstar_g8 | 64 | 4 / 0 / 0 | 4 / 0 / 0 | 0 | r1_separator |
| portstar_g12 | 96 | 4 / 0 / 0 | 3 / 1 / 0 | 1 | r1_separator |
| sepchain_k4_perturbed | | 1 / 3 / 2 | 2 / 0 / 0 | 0 | cycle router |
| sepchain_k8_perturbed | | 0 / 0 / 4 | 2 / 0 / 2 | 12 | cycle router |
| sepchain_k16_perturbed | | 0 / 0 / 3 | 1 / 1 / 3 | 13 | cycle router |
| sepchain_k32_perturbed | | 0 / 0 / 2 | 0 / 0 / 6 | 16 | – |
| portstar_g4_perturbed | | 0 / 2 / 1 | 4 / 0 / 1 | 0 | cycle router |
| portstar_g8_perturbed | | 1 / 0 / 2 | 4 / 0 / 1 | 1 | cycle router, R1 |
| portstar_g12_perturbed | | 0 / 0 / 3 | 4 / 0 / 1 | 8 | R1, cycle router |
| control random 3.5 | | 2 / 1 / 1 | – | 0 | cycle router |
| control random 5.0 | | – | 0 / 0 / 4 | 0 | – |
| control planted | | 1 / 3 / 0 | – | 0 | cycle router |
| **all (124)** | | **27 / 9 / 23** | **34 / 4 / 27** | 81 of 248 | |

**Outcomes.** 135 presentations were decided, 81 stopped on the budget and
32 were declined. 0 were wrong.

## Reading

* **The tuning worked.** Unperturbed SAT/UNSAT splits run from 6/2 to 2/6,
  against V3's 3/45. The held-out test is therefore informative on both
  truths.
* **The separator rule transfers up to 8 blocks or groups, in both
  presentations and on both truths.** Unperturbed sepchain k ≤ 8 and
  portstar g ≤ 12 are decided in both presentations in 39 of 40 sources, all by `r1_separator`. The exception is one portstar_g12 UNSAT source, decided in one presentation only.
* **It breaks at 16 blocks.** Near the threshold, sepchain_k16 (190
  variables) is decided in only 2 of 16 presentations, and k = 32 (382
  variables) in none. Almost all of these stop on the budget, not by
  decline.
  * R1 splits once and runs DPLL on a component of about 95 or 190
    variables near the threshold.
  * V8's chains reached k = 64 only because ratio 4.4 makes every block
    UNSAT and easy.
  * This is the held-out evidence for V16 (recursive decomposition), which
    would keep each component at one block.
* **Perturbation.** With the separator invariant destroyed, the cycle
  router keeps most UNSAT decided at small sizes. **SAT is decided in both
  presentations for only 2 of 24 perturbed SAT sources.**
* **Presentation sensitivity persists** (9 SAT and 4 UNSAT sources decided
  in one presentation only), mostly in the cycle router, as in V3.
