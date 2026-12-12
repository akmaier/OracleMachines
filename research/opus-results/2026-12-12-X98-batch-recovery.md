# X98: batch leftover placement removes W116's numbering-dependent `no home` declines

Written by Opus (Claude Opus 5.5) on 2026-12-12 for todo.md task X98 (measured alternative, after X92).

## Cause and change (`experiments/claude_x98_batch_recovery.py`; W116 itself unchanged)

* **The failure.** X92 found 4 / 90 transformed totalizer_4_24 sources declining with `no home` in one hole each. The decline repeated under 20 further clause shuffles of that hole, so it follows the variable numbering.
* **The cause.** W116's `place_own` places leftover variables one at a time in index order. Each placement changes `fits()` for the next variable, so the index order decides which homes stay consistent.
* **The change.** `place_own` now decides every leftover variable's home on the same state and then applies the whole batch, repeating while it places any. `place_rest` already worked this way.
  * The rest of `recover` is W116's verbatim.
  * Order, lemmas, classes and the certificate are W116's; the new `recover` is patched into the frozen W116 worker at run time.

## Recovery sweep (no clock)

* Both recoveries ran on every hole of X92's 240 transformed sources: 9,960 holes.

| outcome | holes |
|---|---|
| both recover | 9,950 |
| W116 declines `no home`, X98 recovers | 10 |
| X98 declines | 0 |

* The 10 holes are in:
  * totalizer_4_24 (seeds 92093 and 92096, both presentations);
  * totalizer_4_48 (seeds 92094 and 92096). These were hidden in X92 by timeouts.

## Cold run: X92's 288 inputs, 10 s, 2 jobs

* **Run.**
  * **Command:** `python3 -m experiments.claude_x98_batch_recovery W114DIR W24DIR X92WORKDIR`
  * **Base:** `614fc7f5`.
  * **Cost:** about 12 min.
  * **Results files:**
    * `run.jsonl` sha256 `12eedfe8…4d0a`;
    * `run.json` sha256 `a7b565df…3a32`.

| | X98 | X92 (W116) |
|---|---|---|
| certified | **218** | 184 |
| timeout | 70 | 100 |
| declined `no home` | **0** | 4 |
| rejected / wrong | 0 / 0 | 0 / 0 |

* **All 4 `no home` declines now certify** (totalizer_4_24, seeds 92093 and 92096, original and renamed).
* **No losses.** On the 184 sources both certify, the proof lines are identical in every case. On those holes the batch placement reproduces W116's recovery exactly.
* **Most of the other 30 gains are not from the change.**
  * The 30 are mto_3_2_32, mto_3_3_32 ×10 each, totalizer_3_48 ×10 and totalizer_4_24 ×2 beyond the four. They certify at 6.7–9.7 s, just under the clock.
  * This run had load about 5, against about 20 in X92. On the shared sources X98 takes a median 0.70× of X92's time, with the same lines.
  * So these are clock-margin effects of machine load. They are listed separately and not counted as an effect of X98.

## Consequence

* **The numbering dependence in W116's recovery is removed.** Every transformed hole recovers, with no change to any proof that W116 already produced. The change is a strict improvement for W116, v4 and v5.
* **The remaining limit under full renamings is the per-hole class split** (X92), which X87's canonical order addresses at a cost not yet inside the clock for n ≥ 48.

## Files

* Code: `experiments/claude_x98_batch_recovery.py`
* Results: `experiments/results/x98-batch-recovery/run.jsonl`, `run.json`
