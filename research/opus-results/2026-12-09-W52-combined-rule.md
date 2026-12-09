# W52: combined pigeon-candidate rule

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W52.

* **Code:** [`experiments/claude_w52_combined_rule.py`](../../experiments/claude_w52_combined_rule.py).
* **Output:** [`run.json`](../../experiments/results/w52-combined-rule/run.json).
* **Replay:** `python3 -m experiments.claude_w52_combined_rule`.

## Rule

Use candidates of length ≥ 3 when any clause qualifies at that length.
Otherwise use length ≥ 2, which is V94's rule.

This targets W47's failure, where len3 judges length-2 pigeon families
canonical, while keeping W25's fixes.

## Results (0 wrong)

The combined arm was run here. The other arms are W25's and W47's recorded
runs on the same inputs.

| inputs | n | V67 | V94 | len3 | **combined** | canonical under combined |
|---|---|---|---|---|---|---|
| W15 constructions | 144 | 112 | 118 | 129 | **129** | 96 |
| V62, original + renamed | 200 | 132 | 154 | 156 | **156** | 93 |
| V72, original + renamed | 196 | 121 | 119 | 141 | **142** | 144 |
| W47, n = 2 holes | 120 | 120 | 120 | 120 | 120 | **30** |
| **total** | 660 | 485 | 511 | 546 | **547** | |

## Findings

**The combined rule keeps len3's decisions,** with one more, on V72.

**It fixes W47's verdict error.**

* Only 30 of W47's 120 inputs are judged canonical: the originals, as under
  V94's rule.
* len3 had judged all 120 canonical, including the 80 that need
  orientation.

**On W15 and the V62 / V72 panels, its canonical verdicts follow len3,**
because length ≥ 3 candidates exist there.

## Recommendation

Use the combined rule, not len3, in the guarded orientation step of the
next freeze (W34).
