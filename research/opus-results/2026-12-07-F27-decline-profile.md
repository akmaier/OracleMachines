# F27: the 84 in-budget declines share no structure the steps can use

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F24.

* **Base revision:** `defc37cf`.
* **Command (629 s wall):** `python3 -m experiments.claude_f27_decline_profile`
* **Code:** [`experiments/claude_f27_decline_profile.py`](../../experiments/claude_f27_decline_profile.py).
* **Output:** [`experiments/results/claude-f27-decline-profile/run.json`](../../experiments/results/claude-f27-decline-profile/run.json).

## Setup

These are F24's 84 inputs that every step declines within budget: 57
historical archive inputs and 27 from the B4 holdout (11 perturbed, 16
random). I ran F23's frozen dispatcher on them with no route change,
recording:

* the full work counter;
* statistics of the normalized CNF.

All 84 decline again, at the same median CPU as in F24.

## Structure

| panel | inputs (SAT) | variables | clause widths | clauses / variables | min degree | articulation points | pure literals |
|---|---|---|---|---|---|---|---|
| historical | 57 (43) | 32–48 | **all 3** | 4.19–4.25 | 4–13 | 0 | 15 literals in 11 inputs |
| B4 holdout | 27 (16) | 47–80 | **all 3** | 3.90–4.60 | 7–13 | 0 | 4 inputs |

* **Every input is a uniform 3-CNF with no unit or binary clause.** It is
  connected, has no articulation point, and sits at a clause/variable
  ratio near 4.26, the random 3-SAT threshold. The historical inputs sit
  at 4.25 almost exactly.

## Decline reasons

* **All 84 inputs run the same router counters.** The C3 front, R1 and
  the group step decline quickly (F24).
* **The counters that vary are only searches that found nothing:**
  * multi-block discovery: `multi_no_block` 45–205 per input;
  * the affine extractor (3–27 equations, never a certificate that
    decides);
  * bounded variable elimination: 1–4 discoveries, then growth
    rejections and pair-budget skips on 79 of 84.
* **No input touches the template counters**
  (`template_no_full_demand`, `template_ties`). No group discovery gets
  as far as a template.

## Verdict on a candidate recognizer

**There is no shared exploitable structure.** Every step in the
dispatcher keys on binary demand rows, a separator, a group or a parity
block, and these inputs have none of them. They are random-like 3-CNF at
the phase transition, where polynomial structural recognizers are not
expected to apply.

I recommend recording them as the dispatcher's out-of-scope controls
rather than as a recognizer target.

The one cheap, sound check still untried is pure-literal elimination.
19 pure literals occur, in 15 of the 84 inputs. Added as F31; I expect
few or no gains, because a pure literal removes only its own clauses.
