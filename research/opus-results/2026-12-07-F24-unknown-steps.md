# F24: where the remaining union unknowns stop

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F22.

* **Base revision:** `f08ab594`.
* **Command (19 CPU min):** `python3 -m experiments.claude_f24_unknown_steps`
* **Code:** [`experiments/claude_f24_unknown_steps.py`](../../experiments/claude_f24_unknown_steps.py).
* **Output:** [`experiments/results/claude-f24-unknown-steps/run.json`](../../experiments/results/claude-f24-unknown-steps/run.json).

## Method

I reran F22's frozen dispatcher, with no route change, on its 132 unknown
inputs. Those are the inputs that neither the new route nor the fallback
decides. Each top-level step was timed:

* C3 → R6 → F3;
* R1 separator;
* the group step;
* the cycle-repair router.

Nested calls are charged to the outermost step. The stopping step is the
step that was running when the 10 s budget expired, or `all_declined` when
every step returned within budget. All 132 verdicts match F22's.

## Stopping step by panel

| panel | inputs | all declined | budget in R1 | budget in router |
|---|---:|---:|---:|---:|
| many groups | 27 | 0 | **27** | 0 |
| historical | 61 | **57** | 0 | 4 |
| B4 holdout | 44 | **27** | 0 | 17 |
| all | 132 | 84 | 27 | 21 |

## Per-step CPU (median / max seconds)

| panel | C3 front | R1 | group step | router |
|---|---|---|---|---|
| many groups | 0.06 / 0.07 | 9.66 / 9.84 | not reached | not reached |
| historical | 0.00 / 0.00 | 0.11 / 1.22 | 0.00 / 0.002 | 1.66 / 9.04 |
| B4 holdout | 0.00 / 0.00 | 0.57 / 1.40 | 0.00 / 0.002 | 6.73 / 9.48 |

## Findings

* **The 27 multi-group unknowns were all R1's component solve.** F23's
  reordering removes exactly these: the panel goes to 180/180.
* **For the other 105 (F23's unknowns), budget is mostly not the issue.**
  * 84 decline within budget, so a larger budget would not change them.
  * 57 of the 61 historical inputs decline with a median router time of
    1.64 s. B4's 27 declines have a median of 4.26 s.
  * The group step finds no group on any of them, returning in at most
    2 ms.
  * R1 declines in at most 1.4 s.
* **Only 21 inputs are budget-bound, all in the router:** 17 from B4 (13
  SAT) and 4 historical (2 SAT). These are the only ones a bigger budget,
  or a cheaper router, could reach.

## Worth bounding or reordering

* **R1 large components:** done in F23.
* **The router:** it uses 442 of the 741 CPU s spent on these inputs. It
  is the only step that could gain under more budget, and only for the 21
  budget-bound inputs.
* **The 84 in-budget declines need a new recognizer, not more budget.**
  None of the existing steps finds a structure on them: there is no group,
  and the separator split is undecisive.
