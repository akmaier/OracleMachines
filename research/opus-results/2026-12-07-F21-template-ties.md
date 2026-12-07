# F21 — Breaking template ties lets discovery reach every group

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F20.

* **Base revision:** `dd9eb1e7`.
* **Command (749 s wall):** `python3 -m experiments.claude_f21_template_ties`
* **Code:** [`experiments/claude_f21_template_ties.py`](../../experiments/claude_f21_template_ties.py).
* **Output:** [`experiments/results/claude-f21-template-ties/run.json`](../../experiments/results/claude-f21-template-ties/run.json).

## Change

`preferred_template` returns None when two demand/complement pairs are
equally frequent. Discovery then aborts at that group and never sees the
later ones. This is the cause F20 identified.

The variant breaks the tie deterministically, choosing the smallest witness
port label.

* **Soundness.** The template is only a heuristic choice. Certificate replay
  re-verifies admissions, exclusions and bounds for whatever template is
  chosen.
* **Scope of the change.** The variant is active only inside the group step:
  for capture, forced repair and the router.

## Results (F18's 180 inputs, identical generator and order)

| g | SAT decided: F16 → F21 | UNSAT decided: F16 → F21 |
|---:|---|---|
| 3 | 46 → **47** / 47 | 13 → 13 / 13 |
| 4 | 45 → 45 / 45 | 15 → 15 / 15 |
| 5 | 40 → **41** / 41 | 19 → 19 / 19 |

* **180/180 inputs are decided, with 0 wrong.** Both SAT inputs that F18
  declined are gained, at 0.21 s (g = 3) and 0.36 s (g = 5), with models
  checked by `trial()`. No input is lost.
* **Ties were broken on exactly those 2 inputs, once each.** Every other
  input runs exactly as under F16.
* **F20's diagnosis is confirmed.** In F18, a tied template stopped discovery
  before all groups were captured.

## Next step

Fold the tie-break into the dispatcher. That means a fifth freeze over F16's
729 inputs plus F18's panel, checking 0 lost on identical hashes. The ties
are broken only inside the group step, which F16's dispatcher reaches only
after the earlier steps decline, so no earlier decision can change.
