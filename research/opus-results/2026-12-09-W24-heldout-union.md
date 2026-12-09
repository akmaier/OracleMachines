# W24: held-out cold union

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W24.

* **Code:** [`experiments/claude_w24_heldout_union.py`](../../experiments/claude_w24_heldout_union.py),
  which reuses W6's driver.
* **Output:** [`run.jsonl`](../../experiments/results/w24-heldout-union/run.jsonl)
  and [`summary.json`](../../experiments/results/w24-heldout-union/summary.json).
* **Replay:** `python3 -m experiments.claude_w24_heldout_union WORKDIR 6`.

## Setup

**Protocol.** W6's, unchanged:

* every attempt is a fresh process under `RLIMIT_CPU` = 10 s;
* the routes are tried in order (W8's frozen route, then V67, then V89
  CDCL);
* each certificate or model is checked by the standalone verifiers on the
  attempted presentation's bytes.

**Sources.** All were frozen after W6, and neither route was built on them:
W10's 216, W14's 116, W21's 72, W22's 16 and W23's 48 presentations. That
gives **468 presentations in 380 normalized sources**. Each source is
labelled with the panel of its first presentation, because W14's weak-PHP
inputs repeat W10's.

## Results: 290 certified, 90 open, 0 wrong, 0 rejected

| panel | SAT certified | SAT open | UNSAT certified | UNSAT open |
|---|---|---|---|---|
| W10, weak PHP original / renamed / shuffled | 61 | 11 | 23 | **49** |
| W14, random / planted 3-SAT, V54, V72 | 79 | 7 | 2 | 12 |
| W21, held-out at-most-one Count_q | 36 | 0 | **36** | 0 |
| W22, adder / order Count_q | 8 | 0 | 8 | 0 |
| W23, adder / order, n up to 201 | 19 | 5 | 18 | 6 |
| **total** | 203 | 23 | 87 | 67 |

* **Certified by:** V67 230, CDCL alone 40, W8 20.
* **Timeouts:** V67 at the route stage 128, CDCL 90, V67 at emit 2.
* **Total CPU:** 1,012 s.

## Findings

* **Soundness holds on held-out inputs:** 0 wrong and 0 rejected
  certificates over 380 sources.
* **Coverage on held-out inputs is 76 %** (290 of 380). That is clearly
  below W6's 98 % on the panels the routes were developed on.
* The gap is almost entirely **UNSAT weak PHP in changed presentations**:
  49 W10 sources, the renamed and shuffled copies W5 / W10 identified.
* W10's guarded orientation decides 14 + 6 of these in-process. It is not
  part of W6's frozen routes.
* **W21's held-out encodings are fully certified** (72 / 72), but mostly by
  V67's CDCL and only 16 by W8. W8's frozen route predates W8b's blind
  eo_modq, which decides all 36 in-process (W21).

## Consequence

The next certified union should use the V85 route, which includes W8b's
step, plus a guarded orientation once W15's fix exists. W24's 90 open
sources are the held-out counterpart of W6's 84.
