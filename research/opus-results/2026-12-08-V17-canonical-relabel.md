# V17: presentation invariance by canonical relabelling

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V17.

* **Base revision:** `f08ae481`.
* **Replay command (~90 min):** `python3 -m experiments.claude_v17_canonical_relabel`
* **Code:** [`experiments/claude_v17_canonical_relabel.py`](../../experiments/claude_v17_canonical_relabel.py).
* **Output:**
  * [`run.json`](../../experiments/results/claude-v17-canonical-relabel/run.json);
  * [`v3_rows.json`](../../experiments/results/claude-v17-canonical-relabel/v3_rows.json);
  * [`v13_rows.json`](../../experiments/results/claude-v17-canonical-relabel/v13_rows.json);
  * [`f114_rows.jsonl`](../../experiments/results/claude-v17-canonical-relabel/f114_rows.jsonl).

## Change

The cycle-repair router follows variable labels in many layers. Instead of
patching each order, the source is **canonically relabelled before
routing**:

* **Colour refinement** runs on the literal/clause incidence graph for up
  to 6 rounds. Each literal is linked to its clauses and to its
  complement.
* **Polarity.** Per variable, the polarity with the smaller colour becomes
  positive.
* **Numbering.** Variables are numbered by their colour pair.
* **Residual ties.** Equal colours fall back to the original sign or label,
  and are counted.
* **Routing.** The relabelled source goes to F114's frozen route. Any model
  is mapped back and checked on the original clauses by `trial()`.

The relabelling CPU is charged inside the 10 s budget.

## Results

| panel | presentations | gained | lost | sources decided in one presentation only, before → after | sources with residual ties |
|---|---:|---:|---:|---|---:|
| V3 | 232 | 4 | 7 | **7 → 0** | 2 |
| V13 | 248 | 17 | 6 | **13 → 0** | 0 |
| F114 | 1,489 | 12 | 12 | – | 1,261 inputs |

* **F114 details.**
  * 0 step changes among the inputs decided both ways. 23 budget stops,
    against F114's 24.
  * All 24 changes are cycle-repair-router decisions on random-like
    sources: 7 + 7 historical archive inputs and 5 + 5 B4 holdout inputs.
  * The relabelling ran on every input.
* **Residual ties.** 1,261 of F114's inputs have residual ties, up to
  4,018 tied variables in one input. They are the structured families
  (selector, many-group, family 2 / 3), whose symmetric constructions
  colour refinement cannot separate. Their decisions are unchanged.

## Reading

* **Presentation sensitivity is gone where it was measured.** On V3 and
  V13 every one of the 20 previously split sources now gets the same
  answer in both presentations.
  * Sometimes that answer is "decided" in both, and sometimes "declined" in
    both.
  * The routes no longer get lucky with a favourable labelling, and no
    longer get unlucky with an unfavourable one.
* **The net count is neutral to slightly positive.**
  * V3: −3 (+4 / −7).
  * V13: +11 (+17 / −6).
  * F114: 0 (+12 / −12).
  * The losses are exactly the cases where the original labelling happened
    to suit the router's search.
* **What remains.**
  * Invariance is guaranteed only up to residual ties. The tied variables
    in the structured families are mostly automorphic (interchangeable by
    construction), so label order among them should not change the
    outcome. That is not proved.
  * Adopting the front-end is a policy choice: invariance at a cost of
    about zero decisions on F114.
