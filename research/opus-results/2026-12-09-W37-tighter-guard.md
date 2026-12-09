# W37: tighter refinement guard (partial: state leak in the run)

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W37.

* **Code:** [`experiments/claude_w37_tighter_guard.py`](../../experiments/claude_w37_tighter_guard.py).
* **Output:** [`run.jsonl`](../../experiments/results/w37-tighter-guard/run.jsonl).
  **Only rows 0–76 are valid**; see below.

## Guard

W26's guard refines when first-occurrence keys outnumber profiles. W37
extends the profile with a **positional two-hop hole signature**: per hole
position, the sorted (sign, occurrence counts) of the auxiliary literals in
that literal's clauses.

A one-hop signature, the hole literal's own occurrence counts, was tried
first. It cannot work: forward and reversed Sinz give identical counts.

## Valid results: rows 0–76

| inputs | n | W26 refines | **W37 refines** | W26 decided | W37 decided | CPU W26 / W37 |
|---|---|---|---|---|---|---|
| **W36 alternating + forward, originals** | 12 | 6 | **0** | 12 | 12 | 6.6 / **5.1** s |
| W36, shuffled | 12 | 12 | 12 | 12 | 12 | 8.0 / 8.9 s |
| W12 originals | 5 | 0 | 0 | 4 | 4 | 14.5 / 14.8 s |
| W12 shuffles | 48 | 48 | 48 | 41 | 40 | 132 / 137 s |

**The tighter guard fixes W36's false positive.** On the alternating-order
originals it refines 0 of 6, against W26's 6 of 6, and saves 23 % CPU
there. It still refines every shuffle.

## The invalid part: a global-state leak

From row 77 on, **both** guards return False on shuffles they refined
earlier. In a fresh process they return True on all 20 of those inputs.
So process state leaked.

* The run passed through a long stretch of 10 s timeouts on
  `wphp_subset_3_8` shuffles.
* The likely mechanism is the timer signal arriving inside
  `W13.installed().__exit__` before `V74.find_pass` was restored.
  * The patched function's source cannot be read back by
    `inspect.getsource`.
  * So W26's dry pass silently recorded nothing.
* The leak did not reproduce when the same rows were replayed from row 70,
  nor in a 400-run stress test with random 2–300 ms slices. It is rare and
  timing-dependent, and the mechanism is not confirmed.

**Rows 77 onward are discarded.** That includes the summary's W12 and W27
totals.

## Fix (commit `b6584b86`)

* **`experiments/claude_safe_patch.py`:** sets and restores a patched
  attribute with SIGPROF blocked, so a pending timer signal is delivered
  after the restore.
* **W13:** builds its patch once from V74's original source, captured at
  import.
* **W26's guard:** reads that original source and asserts the patch point.
* **W34:** uses the helper for all its patches. Its first freeze was
  superseded before it reached any capacity input; W34 was refrozen.

## Next

W37b reruns W37 under the fix on W36, W12 and W27.
