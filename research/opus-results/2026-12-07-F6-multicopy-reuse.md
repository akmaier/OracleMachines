# F6: when separator reuse pays

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after R5.

* **Base revision:** `6082c15c`.
* **Command (about 3 CPU min):** `python3 -m experiments.claude_f6_multicopy_reuse`.
* **Code:** [`experiments/claude_f6_multicopy_reuse.py`](../../experiments/claude_f6_multicopy_reuse.py).
  It uses R5's `messages` (boundary-fixing discovery) and `direct`.
* **Output:** [`experiments/results/claude-f6-multicopy-reuse/run.jsonl`](../../experiments/results/claude-f6-multicopy-reuse/run.jsonl).

## Setup

* **Instances.** One random 3-CNF side on `side` private variables, at ratio
  4.2 near the threshold. A quarter of its clauses carry one literal on
  S = {1, 2}. The side is copied c times with fresh private variables, and
  each input gets a fresh signed shuffle numbered 7,000,000 + k.
* **Separator.** Both arms use the planted S, mapped through the shuffle.
  Recognition is therefore identical and excluded from the comparison, which
  covers messages only.
* **Arms.**
  * **Direct:** one DPLL message per component and boundary assignment.
  * **Reuse:** discover a signed bijection fixing S (WL hash, VF2, clause
    check), compute one DPLL message per class, and transport and check each
    model.
* **Checks.** Z3 confirms every verdict. False matches are counted against
  the direct table.

## Results (42 inputs, 0 false matches, every map accepted)

Each cell is the CPU in seconds summed over seeds: direct / reuse.

| side | c = 2 (4 seeds) | c = 4 (4 seeds) | c = 8 (4 seeds) |
|---:|---|---|---|
| 20 | 0.011 / 0.072 | 0.022 / 0.193 | 0.040 / 0.487 |
| 40 | 0.062 / 0.264 | 0.100 / 0.666 | 0.150 / 1.577 |
| 60 | 0.139 / 0.547 | 0.301 / 1.531 | 0.531 / 3.671 |

Crossover search with c = 4 and 2 seeds, per input (direct / reuse):

| side | seed 0 | seed 1 | verdict |
|---:|---|---|---|
| 100 | 0.50 / 1.15 | 0.20 / 1.11 | SAT |
| 150 | 1.21 / 3.19 | 1.13 / 2.90 | UNSAT |
| **200** | **10.15 / 8.12** | **18.91 / 9.88** | UNSAT |

* **For side ≤ 150 reuse never pays, at any c up to 8.** It saves 75% of the
  DPLL calls at c = 4 (16 → 4), but WL plus VF2 discovery costs more than a
  near-threshold message for components of up to 150 variables.
* **The ratio worsens with c at small sides.** Each extra copy needs its own
  isomorphism test, while a direct message stays cheap.
* **The crossover is at side ≈ 200 (c = 4).** Reuse wins on both seeds:
  1.25× and 1.91×. DPLL message cost grows exponentially with component
  size, while discovery grows polynomially. The smallest c at which reuse pays
  therefore depends on component hardness, not on c: c = 4 suffices once a
  message costs more than about one isomorphism test.
* **Soundness held throughout.** Every reused message equals the direct one,
  and every transported model satisfies its component under its boundary.

## Limits

* Only one isomorphism class is repeated per input. A mix of near-copies would
  add rejected VF2 calls.
* At side 200 direct messages cost 10.2 s and 18.9 s, which exceeds the
  ten-second budget. Reuse just fits, at 8.1 s and 9.9 s. Reuse is therefore
  the only arm inside the budget there, but only barely.
