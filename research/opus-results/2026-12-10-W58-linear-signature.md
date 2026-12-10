# W58: linear-time two-hop signature

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W58.

* **Code:** [`experiments/claude_w58_linear_signature.py`](../../experiments/claude_w58_linear_signature.py)
  (base `df573e15`).
* **Command:** `python3 -m experiments.claude_w58_linear_signature`
* **Output:**
  * [`run.json`](../../experiments/results/w58-linear-signature/run.json)
  * [`paired_losses.json`](../../experiments/results/w58-linear-signature/paired_losses.json)
    (paired rerun of the loss rows)
* **Inputs:** W37b's 1,083.
* **Comparators:** W37b's recorded W26 and W37 arms.

## Change

W37's signature scans every local clause once per hole position. W58
computes each clause's auxiliary part once and appends it to the hole
positions the clause contains, which is linear in the local clause count.
**The refinement decision equals W37's on all 1,083 inputs.**

## Guard cost alone

| guard | total CPU | median vs W26 |
|---|---|---|
| W26 | 281 s | 1 |
| W37 | 641 s | — |
| **W58** | **312 s** | 1.23 |

On W37b's loss inputs, W58's guard takes 0.5–1.9 s, against W37's
1.2–5.1 s. 0 leaks; 0 wrong.

## Decisions: the W37b explanation was wrong

| | W26 (recorded in W37b) | W37 (recorded in W37b) | **W58 (this run)** |
|---|---|---|---|
| decided | 992 | 966 | **967** |
| CPU | 2,489 s | 2,653 s | 2,654 s |

W58 has W37's decisions at less than half its guard cost, yet decides as
few inputs as W37. **So W37's losses were not caused by the guard's
cost**, contrary to W37b's conclusion.

### Paired rerun of the 28 rows W58 lost against W26

* W26 and W58 were run **interleaved in one process**, twice each.
* **Result:** W26 decides 5 rows, then 2. W58 decides 2, then 1. Total
  CPU is the same, 283.5–285.4 s.
* **All 28 rows sit at the 10 s budget.** The same arm on the same input
  flips between passes.

The row-by-row gap between W58 and the recorded W26 arm is therefore
**load and timing noise at the budget edge**, not the guard. W58 ran with
about 10 other jobs on the machine; W37b's recorded arms ran under less
load. W74 measures this noise floor directly.

## Conclusion

* The two-hop guard is now cheap: 1.1 times W26's guard over the panel,
  1.23 times at the median.
* It still gains nothing over W26 except on W36's alternating
  construction, where it saves 1.8 s over 6 inputs. W41 showed it gives
  false positives whenever holes differ beyond two hops.
* **Not recommended for a freeze.** W61's lazy refinement makes the guard
  question moot.
* **Correction to W37b:** its statement that W37's 26 losses are "the
  guard's own cost" is not supported. They are budget-edge rows that flip
  under load and timing noise. The W37b doc now carries a note.
