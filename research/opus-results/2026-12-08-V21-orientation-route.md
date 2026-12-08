# V21: orientation leaves as a proof-producing UNSAT step

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V21.

* **Base revision:** `4002ea0c`.
* **Replay command (~70 min):** `python3 -m experiments.claude_v21_orientation_route`
* **Code:** [`experiments/claude_v21_orientation_route.py`](../../experiments/claude_v21_orientation_route.py).
* **Output:** [`run.json`](../../experiments/results/claude-v21-orientation-route/run.json),
  [`run.jsonl`](../../experiments/results/claude-v21-orientation-route/run.jsonl).

## Step

`orientation_step` does the following, in order:

1. **Recover the groups.** It recovers F17's clash groups under F42's rule.
   If there are none, it declines.
2. **Build the proof.** It builds V15's orientation-split RUP proof with
   V18's fast engine. Leaves that UP does not refute are closed by one
   group's cover split. If a leaf cannot be closed, it declines.
3. **Check the proof.** It checks the proof with V18's watched-literal
   checker on the source clauses. If the check accepts, the answer is
   **UNSAT with a proof**.

**Composite.** This step runs first; F114's frozen route then runs in the
rest of the same 10 CPU s `trial()` budget.

## Results (0 wrong)

| panel | inputs | gained | lost | step changes | decided by V21 | max CPU of a V21 decision | V21 CPU on declines |
|---|---:|---:|---:|---:|---:|---:|---:|
| F114 | 1,489 | **3** | **0** | 222 | **225** | 6.15 s | 517 s total (median ≈ 0, max 2.86 s) |
| V13 | 248 | 0 | 0 | 0 | 0 | – | 0.5 s total |

**F114 coverage after the step.** SAT decided: 1,089, unchanged. UNSAT
decided: **295**, against 292.

**The three gains are F114's three structured unknowns**, now decided with
a checked original-clause proof:

| input | CPU | proof lines |
|---|---:|---:|
| f2_g8_19 | 3.39 s | 4,162 |
| f2_g8_20 | 3.87 s | 4,225 |
| f3d_g8_13 | 3.28 s | 4,080 |

F114's split needed at least 8.4 s for these at cap 4,096 (F110 / F112),
and could not decide them at the frozen cap.

**Step changes.** All 222 move to V21: **all 218 split refutations**, 3 c3
decisions and 1 r6 decision. Every one of the 225 V21 decisions carries a
checked RUP proof.

**Declines.** 679 inputs have no clash groups. 833 have a leaf that does
not close; these include every SAT multi-group input and every V13 source.

## Reading

* **The orientation step replaces the split as the UNSAT decider on every
  multi-group input in the panel.** It is faster on the hardest inputs. It
  closes the last three structured unknowns. It also emits a proof from the
  original clauses checked inside the deadline, which the split could not
  do (V2, V12).
* **After this step, F114's UNSAT unknowns are exactly the 31 random 3-CNF
  sources** (F65's residue, V8, V10).
* **Cost.** Declining costs little: median about 0 s, total 517 s over
  1,264 declines. The step is safe to put first.
* **V24 is now ready:** a freeze with this step, and V19's changes if V19
  holds.
