# X59: the combined one-clock policy on all of W6: 3,455 / 3,500

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X59 (after X47 / X48 / X56 / X57).

## Policy (frozen at `1900246c`, `experiments/results/x59-combined-policy/manifest.json`)

* **Clock:** one cold process per source, RLIMIT_CPU = 10 s for everything.
* **Routes, in order:**
  1. **sat-shape → pair-first** (X57 / X53): seed `pair` 5.5 s, then `any` 1.0 s; the model is checked by `verify_model`.
  2. **P0 → pre-filter** (X56 / X47).
  3. **construct** (X47: X46 recovery with X41's families, 5.0 s), as oracle-cert-4 checked by v4.
  4. **shape** (X48 generator-free single-proof construct, 3.0 s), only after the pre-filter passed and construct did not certify; oracle-cert-4 checked by v4.
  5. **X1 w6order** (w8 1.5 s → v67 4.5 s → CDCL) on the rest of the clock.
* **Paired design.** Paired and interleaved with X1 w6order (the arm order alternates by source), 3 jobs, on W6's 3,500.
* **Command:** `python3 -m experiments.claude_x59_combined_policy run W6DIR`

## Result

| | X1 w6order (paired) | **X59** |
|---|---|---|
| certified | 3,415 | **3,455** |
| only this arm | 1 | **41** |
| wrong / errors | 0 / 0 | 0 / 0 |

* **Net +40 under equal load. The exact sign test (41 : 1) gives p ≈ 2·10⁻¹¹.**
* **X59 is the highest one-clock total so far** on W6. For comparison:
  * X1 w6order: 3,415 (unpaired) / 3,386 (X47's paired run);
  * X47: 3,418;
  * X44: 3,369.
* **Gains by route:**
  * construct 31 (weak-PHP UNSAT);
  * pair-first 7 (SAT siblings);
  * shape 3 (UNSAT sources outside X41's families).
  * 34 of the gains are UNSAT and 7 SAT.
* **All certificates by route:** v67 2,551, w8 397, CDCL 272, **pair-first 115** (pair 107, any 8), **construct 87**, **shape 33**.
* **The 1 loss** is `sched_adder_4_400` (SAT; X1 at 3.6 s via v67).
  * It passes sat-shape, so pair-first spends its 6.5 s and finds nothing (it is a scheduling instance, not a PHP sibling).
  * v67 then lacks the clock.
  * A cheap guard (require sat-shape's class to cover all variables, as pigeon clauses of a PHP sibling do) would remove it. Not done here.
* **Still open in both arms:** 44.

## Consequence

* **The routes found this week combine without interference.** These are construct (X41 / X43 / X46 / X47), the P0 guard (X56), pair-first (X49 / X53 / X57) and shape (X48).
* Together they add 41 certified sources to X1 at the cost of 1.
* The remaining 44 open sources are the target for the next round.

## Files

* Code: `experiments/claude_x59_combined_policy.py`
* Manifest: `experiments/results/x59-combined-policy/manifest.json`
* Results: `experiments/results/x59-combined-policy/run.jsonl`, `run.json`
