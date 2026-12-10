# W64: W13's patch binds V74's original capacity

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W64.

* **Fix module:** [`experiments/claude_w64_capacity_binding.py`](../../experiments/claude_w64_capacity_binding.py)
* **Paired run:** [`experiments/claude_w64_paired.py`](../../experiments/claude_w64_paired.py)
  → [`run.json`](../../experiments/results/w64-paired/run.json)

## The defect

W13 builds its patched `find_pass` by running V74's source in a **copy**
of V74's namespace. That copy is taken once, outside V81.route.

* So the patched function's global `capacity` is always V74's original
  upward search.
* It is never V81's `fast_capacity`, which V81.route installs as
  `V74.capacity` at call time.
* The fix is a late lookup, `V74.capacity` at call time, in a new module.
  No frozen file is edited.

**Affected:** every refined arm since W13. That covers W26's refined
branch, W27, W30's classes arm, W34's capacity step, W36, W37 / W37b and
W58.

## Does it matter?

This is a paired, in-process run. The arms are interleaved per input as
old, fixed, old, fixed. W26's guard decides when to refine. The inputs
are the presentations where W26 refines: W36's 24, 225 of W12's shuffles
(the first 3 of 10 per instance) and W27's 195 shuffles. The budget is
10 CPU s per arm.

| set | n | old (pass 1 / pass 2) | fixed (pass 1 / pass 2) | old wins both, fixed neither | fixed wins both, old neither | flips within an arm | CPU old / fixed |
|---|---|---|---|---|---|---|---|
| W36 | 24 | 24 / 24 | 24 / 24 | 0 | 0 | 0 | 20.9 / 18.3 s |
| W12 shuffles | 225 | 198 / 197 | **200 / 203** | 6 | 7 | 6 | 601 / 592 s |
| W27 shuffles | 195 | **155 / 154** | 151 / 148 | 5 | 0 | 4 | 758 / 788 s |

0 wrong.

* **The binding changes results, but not consistently in one direction.**
  * On W12 the fix gains slightly: +2 to +6.
  * On W27 the old binding wins 5 inputs in both passes, which the fixed
    binding loses in both. The fixed binding also costs 4 % more CPU
    there.
  * The within-arm flips (4–6) are as large as the differences.
* **V81's fast capacity is not always faster.** Its greedy capacity may
  fail and fall back to V68's upward search. A refined hole class can make
  this fallback more frequent. This is a reading, not a measurement.
* **Recommendation:** keep W34's frozen behaviour. W67 can use either
  binding. The defect is real, but its effect is about ±1–3 % of decisions
  on refinement-heavy panels, in opposite directions on two panels.
