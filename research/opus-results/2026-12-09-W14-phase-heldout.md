# W14: held-out test of majority-polarity phases

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W14.

* **Freeze:** commit `c63e2aa4`, made before any run.
  [`manifest.json`](../../experiments/results/w14-phase-heldout/manifest.json)
  holds truths and route-file hashes.
* **Code:** [`experiments/claude_w14_phase_heldout.py`](../../experiments/claude_w14_phase_heldout.py).
* **Output:** [`run.json`](../../experiments/results/w14-phase-heldout/run.json).
* **Replay:** `python3 -m experiments.claude_w14_phase_heldout`.

## Setup

**Policy under test:** W9's majority-polarity initial phases, against V89's
default phase (false), with 10 CPU s per arm per input.

**Held-out inputs:** 116 in all (58 sources, each original and
signed-renamed), none of them used in W9.

| family | sources | truth |
|---|---|---|
| random 3-SAT, n = 150–300, ratio 4.0 / 4.2 | 13 SAT, 3 UNSAT | reference CDCL run of 60 s; 2 left unsettled and dropped at the freeze |
| planted 3-SAT, n = 300 / 600 | 6 | SAT by construction |
| V54 matchings, a < 200 | 20 | SAT |
| V72 bubble / commander weak PHP, n = 12, 24 | 8 SAT, 8 UNSAT | by construction |

## Results (0 wrong)

| family | presentation | default | majority | CPU default | CPU majority |
|---|---|---|---|---|---|
| random 3-SAT, SAT | original | 13 / 13 | 13 | 24.0 s | 21.7 s |
| random 3-SAT, SAT | **renamed** | **12** | **10** | 15.3 s | 34.1 s |
| planted 3-SAT | original | 3 / 6 | 3 | 34.6 s | 35.1 s |
| planted 3-SAT | renamed | 3 | **4** | 31.5 s | 20.8 s |
| V54, a < 200 | original | 20 / 20 | 20 | 7.5 s | **2.7 s** |
| V54, a < 200 | renamed | 20 | 20 | 5.9 s | 5.1 s |
| weak PHP SAT | original | 8 / 8 | 8 | 0.9 s | 0.7 s |
| weak PHP SAT | renamed | 8 | 8 | 5.4 s | **0.8 s** |
| all SAT | | **87 / 94** | **86** | 125.1 s | 121.0 s |
| all UNSAT (controls) | | 2 / 22 | 2 | 207.3 s | 207.0 s |

## Findings

**W9's gain does not carry over to held-out families: 86 against 87
decided.**

* Majority phases help where W9 measured them: weak PHP renamed runs
  5.4 s against 0.8 s, and V54 originals run faster. But at these held-out
  sizes the default phase also decides those inputs, so no new decisions
  result.
* On renamed random 3-SAT, majority loses 2 of 13 and doubles the CPU.
  Random 3-SAT has no structural polarity, so the majority sign is noise.
* Planted 3-SAT renamed gains 1.

**The UNSAT controls show no regression.** They are unchanged, 2 of 22. The
weak PHP UNSAT inputs time out in both arms, as expected for CDCL.

**Consequence: the earlier advice is withdrawn.**

* W9 recommended majority phases as a drop-in for the next freeze. That
  is not supported.
* They are a speed-up on structured SAT, not a decision gain, and they
  cost on random inputs.
* The freeze should keep V89's default. A portfolio (the default first,
  then majority in a slice) is the only form these numbers would support,
  and it needs its own test.
