# W40: closure pre-pass with full-pre-pass fallback

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W40.

* **Code:** [`experiments/claude_w40_closure_fallback.py`](../../experiments/claude_w40_closure_fallback.py).
* **Output:** [`run.json`](../../experiments/results/w40-closure-fallback/run.json).
* **Replay:** `python3 -m experiments.claude_w40_closure_fallback`.

## Arms

Each arm is W8b's frozen route with only the blind eo_modq step's group
computation changed. Candidate shares are equal, as in W8b, and each arm
gets 10 CPU s.

| arm | group computation |
|---|---|
| full | W8b's full RUP pre-pass |
| closure | W19's closure pre-pass |
| fallback | closure first; if no candidate's certificate passes, the full pre-pass and the candidates again, within the remaining step slice |

## Results (0 wrong, 0 SAT certified)

Each cell gives inputs decided, then total CPU.

| set | n | full | closure | **fallback** |
|---|---|---|---|---|
| W38 split exclusions | 8 | 4 · 1.1 s | 0 · 1.2 s | **4** · 1.3 s |
| V104 | 60 | 38 · 47 s | 37 · 50 s | **38** · 56 s |
| V109 | 96 | 46 · 47 s | 48 · 34 s | **48** · 58 s |
| W8b fresh | 80 | 38 · 56 s | 40 · 33 s | **40** · 56 s |
| W8b held-out | 20 | 18 | 18 | 18 |
| **controls** | 300 | 22 · 629 s, **85 > 5 s** | 23 · **396 s**, **3 > 5 s** | **30** · 622 s, **91 > 5 s** |
| W35 / W21 | 72 | 36 | 36 | 36 |
| W35 fresh | 120 | 32 · 211 s | 32 · 178 s | 32 · 258 s, 6 > 5 s |

## Findings

**The fallback decides at least the maximum of both arms on every set.**

* It recovers W38's construction (4 / 4), which closure alone misses.
* It keeps closure's V109 and fresh gains.
* On the controls it decides **30**, against 22 and 23.
  * The likely reason is that the two group sets complement each other:
    closure decides some inputs that full does not, and the reverse.
  * That was not examined per input.

**But the cost returns.** Control CPU goes back to the full pre-pass level,
622 s, and inputs over 5 s rise from 3 to 91. On every input closure
declines, the fallback pays for both pre-passes.

**This is the decision-versus-cost choice W19 / W38 framed.**

* closure: the cheapest, missing about 7 controls and W38-type
  exclusions.
* fallback: the most decisions, at full-pre-pass cost.

## Recommendation for a freeze

Keep closure in the blind step, as W19 / W35 / W39 recommend. Keep the
full pre-pass where it already sits, in V85's 1 s eo_xor_rup slice: that
bounds its cost. The fallback is worth it only if the route's budget allows
a separate, capped full-pre-pass slice, about 1 s, after closure. That
variant was not run here.
