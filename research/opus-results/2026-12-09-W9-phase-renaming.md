# W9: CDCL phase sensitivity under signed renaming

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W9.

* **Code:** [`experiments/claude_w9_phase_renaming.py`](../../experiments/claude_w9_phase_renaming.py).
* **Output:** [`run.json`](../../experiments/results/w9-phase-renaming/run.json).
* **Replay (about 25 min):** `python3 -m experiments.claude_w9_phase_renaming`.

## Question

V89's CDCL starts every variable at phase false. Under a signed renaming,
that default means a different literal. W5's pilot found SAT weak PHP
(n = 64) decided in 0.4 s in its original presentation, and **not within
10 s** after renaming.

## Policies

Each policy is implemented as a signed renaming, so that V89's "false"
start becomes the chosen phase. Models are mapped back and checked on the
original clauses by `trial()`.

| policy | initial phase |
|---|---|
| default | V89 unchanged |
| **majority** | false for the literal that occurs more often negatively. This is the sign-invariant version of what the original presentations happen to provide. |
| minority | the opposite of majority (control) |
| random | uniform, seed 9 |

**Inputs:** SAT weak PHP (Sinz, totalizer, bubble; k = 2, 3;
n = 16, 32, 64), and V54's large SAT matching controls (a ≥ 200). Each
appears original and signed-renamed. Every arm gets 10 CPU s per input.

## Results (0 wrong; every model checked)

| inputs | default | **majority** | minority | random |
|---|---|---|---|---|
| weak PHP, original (18) | 18 | 18 | 11 | 14 |
| weak PHP, **renamed** (18) | 12 | **16** | 14 | 13 |
| V54 SAT, original (20) | 8 | **9** | 8 | 11 |
| V54 SAT, **renamed** (20) | 7 | **9** | 8 | 8 |
| **total (76)** | 45 | **52** | 41 | 46 |
| total CPU | 374.8 s | **310.9 s** | 442.0 s | 413.7 s |

By encoding, on the renamed weak PHP:

| encoding | default | majority |
|---|---|---|
| Sinz | 4 | 4 |
| totalizer | 4 | **6** |
| bubble | 4 | **6** |

* **Majority-polarity phases recover most of what renaming costs.** On
  renamed inputs they decide 25, against 19 for the default, with no loss
  on originals. Total CPU falls 17 %.
* **The original presentations' advantage was the default phase.** The
  minority control makes originals worse (11 of 18 weak PHP), as expected.
* **Sinz under renaming stays at 4 of 6.** Its registers' polarity counts
  are nearly balanced, so majority gives no signal there.
* **Random phases** help V54's originals (11 against 8) but are worse
  overall.

## Use

Majority-polarity initial phases cost one counting pass. They are a
sign-invariant drop-in for V89's default and should be used in the CDCL
step of the next freeze. This does not change the hard frontier.

## Addendum after W14

The held-out test, W14, does not confirm the gain. Majority phases decide 86
of 94 SAT inputs, against 87 for the default. They lose on renamed random
3-SAT. The recommendation above to use them in the next freeze is
withdrawn.
