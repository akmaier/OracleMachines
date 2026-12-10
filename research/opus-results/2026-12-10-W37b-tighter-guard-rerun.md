# W37b: tighter refinement guard, rerun under timer-safe patching

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W37b.

* **Code:** [`experiments/claude_w37_tighter_guard.py`](../../experiments/claude_w37_tighter_guard.py)
  (module commit `9951f8f9`; base `48b95a5f`).
* **Command:** `python3 -m experiments.claude_w37_tighter_guard --b`
* **Output:** [`run.json`](../../experiments/results/w37b-tighter-guard/run.json),
  [`run.jsonl`](../../experiments/results/w37b-tighter-guard/run.jsonl).
* **Arms:** V81's capacity step alone, 10 CPU s per arm per input, `trial()`.
  * `w26` is W26's guard.
  * `w37` is the two-hop positional guard (see the
    [W37 doc](2026-12-09-W37-tighter-guard.md)).
* **Inputs:** W36's 24 constructions, W12's 75 originals and 750 shuffles,
  and W27's 234 held-out presentations, 1,083 rows in all.

## The leak is gone

Before each trial, the run checked whether `V74.find_pass` was still the
original function.

* **Leak rows: 0 of 1,083.** W37 broke at row 77; this run went through
  the same stretch of 10 s timeouts without a leak.
* **Rows 0–76 match W37's valid rows exactly**, guard decision for guard
  decision (77 of 77).

This supports `claude_safe_patch` as the fix. It does not prove the
mechanism, because the original leak never reproduced on demand.

## Results

| inputs | n | W26 refines | W37 refines | W26 decided | W37 decided | CPU W26 / W37 |
|---|---|---|---|---|---|---|
| W36 originals | 12 | 6 | **0** | 12 | 12 | 6.5 / **4.9** s |
| W36 shuffles | 12 | 12 | 12 | 12 | 12 | 7.7 / 8.4 s |
| W12 originals | 75 | 0 | 0 | 73 | 73 | 81.3 / 90.6 s |
| W12 shuffles | 750 | 750 | 750 | **703** | 683 | 1,572 / 1,681 s |
| W27 originals | 39 | 1 | 0 | **37** | 36 | 82.6 / 98.3 s |
| W27 shuffles | 195 | 195 | 195 | **155** | 150 | 739 / 770 s |
| **all** | 1,083 | | | **992** | 966 | **2,489** / 2,653 s |

0 wrong in either arm.

### Where the guards disagree

They disagree on **7 inputs**, all originals:

* The 6 W36 alternating-order Sinz originals. This is W36's false positive,
  which W37 fixes, as in the valid part of W37.
* W27's `tt_150` original. W26 refines it and W37 does not. Both decide it,
  in 0.17 s and 0.12 s.

There is no input where W37 refines and W26 does not.

### Why W37 loses 26 decisions

* All 26 losses are inputs W26 decides **near the budget**, in 8.7–9.9 s.
  W37 then times out at 10.0–10.5 s.
* The instances are `wphp_subset_3_8`, `wphp_sinz_5_32`, `wphp_order_4_32`
  and `order_3_48` shuffles, plus the `commander_4_48` original.
* **On the 966 inputs both arms decide, W37 costs a median 1.08 times W26's
  CPU.**
* The guard's refinement decisions are identical on every one of these
  rows. So the loss is the guard's own cost, not a different refinement.
* That cost has a likely source. The signature scans all local clauses of
  a hole once per hole position, which is quadratic in hole size. This
  reading is unverified: the run did not time the guard alone.

## Conclusion

* **The tighter guard is correct but too expensive as written.** It removes
  W36's false positive, saving 1.6 s on 6 inputs. In exchange it loses 26
  decisions and adds 164 s over the panel.
* **Do not adopt it into a freeze.** Keep W26's guard, as in W34.
* A signature built from a per-variable clause index would be linear in
  the local clause count. Whether that removes the overhead is now W58.
* **W41** (negative control for the two-hop premise) is unblocked.

## Correction (2026-12-10, after W58)

**The explanation of W37's 26 losses above is not supported.**

* W58 has W37's refinement decisions at half the guard cost, yet decides
  the same number of inputs: 967 against W37's 966.
* A paired, interleaved rerun of the loss rows gives W26 itself only 5,
  then 2, wins in two passes.
* These rows sit at the 10 s budget and flip with machine load and timing.
* What stands from this doc: the guards differ on the 7 inputs listed,
  W37's guard costs more, and there are 0 leaks.
* See the [W58 doc](2026-12-10-W58-linear-signature.md).
