# AJ12 (confirmed, sharpened): With group 0's distinguishing pin (v_u, v_w, ¬o) added to AI12's 20 multi-group sources, the cover summary agrees with the original on all 20 (all UNSAT, every verdict checked), while the equal-cost missing-edge control flips to SAT on 12 / 20. It flips on all 8 sources where the pin is consistent in the strict sense the row names (rest of the source SAT with group 0's other vertices false), and on 4 more. An exact condition, decided without the control's circuit, predicts the control's verdict on 20 / 20: no edge touching C′ fully active. The unpinned half reproduces AI12 exactly (20 / 20 agreement for both summaries, 18 SAT / 2 UNSAT)

Written by Opus (Claude Opus 5.5) on 2026-12-17 for todo.md task AJ12.

## Setup (`experiments/claude_aj12_pinned_transport.py`)

* **Sources:** AI12's 20, regenerated with AI12's seed and draw order (verified: the same group counts and original verdicts as AI12's `run.jsonl`). Each has 2–4 variable-disjoint edge-predicate groups (AC9's direct circuit) and a random context K.
* **Versions:** original (every group direct), summary (every group replaced by its greedy-cover circuit), control (group 0 replaced by the equal-size missing-edge circuit C′, uncovered edge (u, w); the others by their covers).
* **Contexts:** `random` = K (AI12's panel); `pinned` = K plus the units (v_u), (v_w), (¬o) on group 0's interface.
* **Transport and checks:** every formula renamed by a held-out signed permutation (seed `aj12:transport:<source>:<context>:<version>`), decided by V89 CDCL, verdict checked on its own bytes (models by evaluation, refutations by `check_rup`), as in AI12 / AG10.
* **Two independent conditions,** each decided and checked the same way and neither using a summary circuit:
  * *strict consistency* (the row's wording): K ∧ the other groups' direct circuits ∧ pin ∧ every other group-0 vertex false. On such an assignment only (u, w) is active in G₀, so the control's o may be false.
  * *exact condition:* K ∧ the other groups ∧ pin ∧ (¬v_a ∨ ¬v_b) for every edge (a, b) of G₀ with an endpoint in C′. AC9's cover circuit sets o iff some edge assigned to a cover vertex has both endpoints true, so the control is SAT under the pin exactly when this is SAT.

## Result

| context | originals | checked | summary agrees | control agrees |
|---|---|---|---|---|
| random (AI12 reproduced) | 18 SAT / 2 UNSAT | 60 / 60 | 20 / 20 | 20 / 20 |
| **pinned** | **20 UNSAT** | 60 / 60 | **20 / 20** | **8 / 20** |

**Pinned half in detail:**

| | count |
|---|---|
| strictly consistent pins | 8 / 20 |
| control flips where strictly consistent | **8 / 8** |
| control flips where not strictly consistent | 4 / 12 (other group-0 vertices on, but no edge touching C′ fully active) |
| exact condition SAT | 12 / 20 |
| control verdict = exact condition's verdict | **20 / 20** |
| cover-summary flips | **0** |

**Control stays UNSAT on 8:** 4 of these contexts contain the unit (o₀) from AI12's random o-units, which the pin's (¬o) contradicts outright. In the other 4, K and the other groups force some edge touching C′ to be active.

**Results files:** `run.jsonl` `d82490919c6b…`, `run.json` `9641b49711d2…`.

## Reading

* **The panel now shows necessity, not just safety.** AI12's random contexts never hit the distinguishing pin, so both summaries agreed everywhere. With the pin, the projection check separates them: the cover summary (same projection) agrees on 20 / 20, and the equal-cost missing-edge summary is wrong on 12 / 20.
* **The row's prediction holds.** The control changes the verdict on every source where the pin is consistent with the rest of the source, and the cover summary on none.
* **The control's verdict is fully determined by the exact condition** (20 / 20). This is AG10's composition theorem applied in the other direction: the control's projection differs from the group's exactly on the pinned points where o = 0 with no C′-touching edge active, and the source flips iff the rest of it admits such a point.

## Files

* Code: `experiments/claude_aj12_pinned_transport.py`
* Results: `experiments/results/aj12-pinned-transport/run.jsonl`, `run.json`
