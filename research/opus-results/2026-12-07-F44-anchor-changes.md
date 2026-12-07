# F44: the both-sides rule changes the anchor on exactly the hit groups

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F42.

* **Base revision:** `d9818864`.
* **Command (a few minutes):** `python3 -m experiments.claude_f44_anchor_changes`
* **Code:** [`experiments/claude_f44_anchor_changes.py`](../../experiments/claude_f44_anchor_changes.py).
* **Output:** [`experiments/results/claude-f44-anchor-changes/run.json`](../../experiments/results/claude-f44-anchor-changes/run.json).

## Setup

* **Panel.** F18's 180 and F25's 60 inputs, using F30's generator: 1,080
  groups.
* **Two captures per input.** One under F21's tie-break, which is the
  production rule. One under F42's both-sides rule: rank pairs by observed
  classes, then by members, then by the smallest witness.
* **Matching.** Groups are matched by generator index.

## Result

| | anchor unchanged | anchor changed |
|---|---:|---:|
| not hit | **1,073** | 0 |
| hit (F30) | 0 | **7** |

* **The anchor changes on exactly F30's 7 hit groups, and nowhere else.**
* **Every group keeps identical observed classes** (1,080 / 1,080). The
  rule changes only the template choice.
* **Under the both-sides rule, all 1,080 groups have 2 minimal covers.**

**Consequence.** On groups without a hit, the both-sides rule makes
exactly the production choice. A union freeze with it (F43) can only
change verdicts on inputs that contain a hit group. That holds in this
family; inputs outside the group generators are not covered by this test.
F43 checks the whole union.
