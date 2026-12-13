# X129: neither restart-to-best nor CDCL phased on the near-miss closes q-hidden one-clause near-misses

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X129 (SAT near-miss, after X120).

## Arms, fixed before running (`experiments/claude_x129_nearmiss_close.py`)

Each arm runs in one cold process with RLIMIT_CPU = 10 s, and every model is checked by `verify_model`.

* **base:** X120's probSAT (X109 parameters, exact minimum tracking).
* **restart:** the same walk, reset to the best assignment seen so far (fewest unsatisfied clauses) every 200,000 flips.
* **phase:** the base walk for 6 s keeping its best assignment, then V89 CDCL for the rest of the clock with that assignment as initial phases.
  * V89's saved phases all start False, so the hint is applied by flipping the sign of every variable the assignment sets true. V89 is unchanged.
  * The model is mapped back before checking.
* **Inputs:**
  * X120's four q-hidden misses, regenerated with hashes equal to X120's;
  * fresh q-hidden (X120's generator, w = (0, 1, 0.6, 0.4), ratio 4.2) at n = 400, 800, 1600, five each, seeds `x129q:<n>:<i>`.
* **Run:**
  * **command:** `python3 -m experiments.claude_x129_nearmiss_close WORKDIR`;
  * **base:** `6bbf026d`;
  * load about 20, 3 jobs.
* **Results files:**
  * `run.jsonl` sha256 `dbece6c2…9d00`;
  * `run.json` sha256 `4f21c595…2afb`.

## Result: 0 rejected models; CDCL never claims UNSAT

| set | n | base models | restart models | phase models | minimum unsatisfied when missed (base / restart / phase) |
|---|---|---|---|---|---|
| X120's misses | 4 | 0 | **1** (`qhidden_400_4`, 5.8 s) | 0 | 1,1,1,1 / 1,1,2 / 1,1,1,1 |
| fresh n = 400 | 5 | 5 | 5 | 5 | — |
| fresh n = 800 | 5 | 4 | 4 | 4 | 1 / 1 / 1 |
| fresh n = 1600 | 5 | **3** | 1 | 2 | 3,3 / 1,1,1,2 / 1,3,3 |
| **all** | **19** | **12** | 11 | 11 | |

* **The phased CDCL solved nothing.** On all 7 inputs where the 6 s walk ended at 1 or 3 unsatisfied clauses, CDCL started from that assignment and ran out the clock. A one-clause near-miss is evidently not close to a model in the sense that matters to CDCL's propagation at these sizes.
* **Restart-to-best trades exploration for depth.** It closes one of X120's misses (n = 400), and at n = 1600 it reaches lower minima (1–2 instead of 3). But it finds models on fewer instances (1 vs 3), because resetting to the best assignment confines the walk.
* **The base walk's models at n = 1600 come late:** 2.5–9.8 s.
* **Planted q-hidden with these weights is hard for both arms from n = 800.** The near-misses (1–3 unsatisfied clauses) persist under all three arms at the same per-instance rates.

## Consequence

* **Neither cheap closing step pays.** On these instances the near-miss is a local-search phenomenon (a flat landscape near the hidden assignment), not a sign that a model is a few propagations away.
* **Not tested:** more flips per second, i.e. a compiled walk. It is what X120's flip counts (1.4–1.8 M in 10 s) point to, but it needs a non-Python solver, outside this repository's constraints.
* **probSAT stays the better SAT witness route for planted / random inputs (X120).** The near-miss count is a reportable measure of how far it got, never a certificate.

## Files

* Code: `experiments/claude_x129_nearmiss_close.py`
* Results: `experiments/results/x129-nearmiss-close/run.jsonl`, `run.json`
