# W48: closure with a capped full-pre-pass fallback

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W48.

* **Code:** [`experiments/claude_w48_capped_fallback.py`](../../experiments/claude_w48_capped_fallback.py).
* **Output:** [`run.json`](../../experiments/results/w48-capped-fallback/run.json).
* **Replay:** `python3 -m experiments.claude_w48_capped_fallback`.

## Arm

**capped:** closure first. If no certificate passes, the full pre-pass and
the candidates run again inside a **1 s** slice.

It is compared with W40's recorded full, closure and fallback arms on the
same 756 inputs. The CPU numbers come from runs at different times, under
somewhat different machine load.

## Results (0 wrong, 0 SAT certified)

Each cell gives inputs decided, then total CPU.

| set | n | full | closure | fallback | **capped** |
|---|---|---|---|---|---|
| W38 split exclusions | 8 | 4 | 0 | 4 | **4** · 1.6 s |
| V104 | 60 | 38 | 37 | 38 | **38** · 55 s |
| V109 | 96 | 46 | 48 | 48 | **48** · 47 s |
| W8b fresh | 80 | 38 | 40 | 40 | **40** · 47 s |
| held-out | 20 | 18 | 18 | 18 | 18 |
| **controls** | 300 | 22 · 629 s, 85 > 5 s | 23 · 396 s, 3 > 5 s | **30** · 622 s, 91 > 5 s | 24 · **498 s**, **36 > 5 s** |
| W35 / W21 | 72 | 36 | 36 | 36 | 36 |
| W35 fresh | 120 | 32 | 32 | 32 | 32 · 232 s |

## Findings

**The capped fallback keeps every decision except 6 of the uncapped
fallback's control decisions.**

* It recovers W38's construction (4 / 4).
* It keeps closure's V109 and fresh gains and full's V104.
* On the controls it decides 24, against fallback 30, closure 23 and
  full 22.

**Its cost sits in between.** Control CPU is 498 s (closure 396 s, full
629 s), with 36 inputs over 5 s.

**So there are three operating points:**

| arm | controls decided | control CPU | inputs over 5 s |
|---|---|---|---|
| closure | 23 | 396 s | 3 |
| capped | 24 | 498 s | 36 |
| fallback | 30 | 622 s | 91 |

Every structured family is identical across these three.

**Recommendation:**

* **capped**, if W38-type split exclusions matter;
* **closure**, if control cost matters most.

The extra control decisions of the uncapped fallback cost about 125 s per
300 inputs.
