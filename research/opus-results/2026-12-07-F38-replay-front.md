# F38: exact-front and router UNSAT verdicts, replayed independently

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F34.

* **Base revision:** `af6803eb` lineage (started on `af6803eb`).
* **Command (381 s wall, mostly input generation):** `python3 -m experiments.claude_f38_replay_front`
* **Code:** [`experiments/claude_f38_replay_front.py`](../../experiments/claude_f38_replay_front.py).
* **Output:** [`experiments/results/claude-f38-replay-front/run.json`](../../experiments/results/claude-f38-replay-front/run.json).

## Inputs

Every F29 UNSAT verdict decided by C3 (16), R6 (1) or the cycle-repair
router (4): 21 in all.

## Results

| step | inputs | route's own certificate | weak-lane replay | independent DPLL on the original source |
|---|---:|---|---|---|
| C3 | 16 | 16 / 16 implication-cycle certificates re-checked | — | **16 / 16 refuted** |
| R6 parity | 1 | 1 / 1 re-checked | — | **1 / 1 refuted** |
| cycle-repair router | 4 | none saved | **no layer certificate** (0 layers) | **4 / 4 refuted** |

The DPLL takes at most 0.04 s per source.

* **C3 and R6.** Each route refutes a derived 2-SAT system and checks its
  own implication-cycle certificate (`check_contradiction`). The replay
  re-runs the route and finds the certificate present and checked. The
  original source is also refuted by the independent DPLL
  (`claude_b2_separator_decide.dpll_model`), which does not use the
  encoding.
* **The 4 router verdicts have no layer certificate.** The router never
  builds a layer on these sources. Its fallback chain ends at
  `selector_route(conflicts=True)` on the original CNF, which refutes
  through binary-subclause conflicts and saves no certificate. A rerun of
  the two negative controls shows 29–30 conflicts and no layer.
  * **Which inputs.** Two are the R2 random 3-CNF negative controls
    (canonical and 909), which also overlap the fallback portfolio. The
    other two are B4 holdout inputs.
  * **What backs them.** Only the independent DPLL on the source, and Z3.
  * **This corrects F34.** I wrote there that these are weak-kernel
    refutations; they are not.

## Certification coverage of F29's 165 UNSAT verdicts

| step | UNSAT | independent replay |
|---|---:|---|
| clash-certified split | 91 | certificates, 91 / 91 (F28, F35) |
| joint state + router | 26 | weak-lane rebuild + DPLL, 26 / 26 (F35) |
| R1 separator | 27 | refutation tables (R1) |
| C3 / R6 | 17 | own certificates re-checked + source DPLL, 17 / 17 |
| cycle-repair router | 4 | **source DPLL only**, 4 / 4 |

**161 of 165 UNSAT verdicts carry a replayable certificate.** The other 4
are confirmed by an independent complete solver but carry no certificate
of the route's reasoning.
