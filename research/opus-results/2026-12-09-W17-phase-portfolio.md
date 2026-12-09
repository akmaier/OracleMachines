# W17: phase portfolio

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W17.

* **Code:** [`experiments/claude_w17_phase_portfolio.py`](../../experiments/claude_w17_phase_portfolio.py).
* **Output:** [`run.json`](../../experiments/results/w17-phase-portfolio/run.json).
* **Replay:** `python3 -m experiments.claude_w17_phase_portfolio`.

## Setup

**Arms**, each in one 10 CPU s `trial()`:

* **default:** V89 with phase false;
* **majority:** W9's majority-polarity phases;
* **portfolio:** the default for 5 s (`run_slice`), then majority for the
  rest.

**Inputs:** W9's 76 and W14's 116 frozen inputs.

## Results (0 wrong)

| set | n | default | majority | portfolio |
|---|---|---|---|---|
| W9 SAT, original | 38 | 26 | 26 | 25 |
| W9 SAT, renamed | 38 | 19 | **25** | 22 |
| W14 SAT, original (held-out) | 47 | 44 | 44 | 42 |
| W14 SAT, renamed (held-out) | 47 | 43 | 42 | **44** |
| W14 UNSAT | 22 | 2 | 2 | 2 |
| **total** | 192 | 134 | **139** | 135 |

## Findings

* **No arm dominates.**
  * Majority's +5 over the default comes entirely from W9's renamed set,
    the set that motivated it.
  * On the held-out W14 set, majority is −1 and the portfolio +1.
* **The portfolio does not combine the strengths.**
  * Splitting the budget costs the inputs that need more than 5 s in
    either phase: originals lose 1–2 in both sets.
  * It recovers only 3 of majority's 6 renamed W9 gains.
* **Conclusion:** keep V89's default in V85, as W14 concluded. The phase
  question does not change the frontier: the differences are at most 5
  inputs out of 192.
